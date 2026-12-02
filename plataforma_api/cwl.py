"""Reservas declaradas de layouts CWL, isoladas da competição mensal."""
import hashlib
import json
import sqlite3
import threading
import time
from collections import deque
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field
from .conteudo import _linhas_planilha, _projetar_layouts


def edicao_atual():
    return datetime.now(ZoneInfo('America/Sao_Paulo')).strftime('%Y-%m')


def identidade_layout(link):
    url = urlparse(link)
    params = parse_qs(url.query)
    if (url.scheme != 'https' or url.netloc.lower() != 'link.clashofclans.com'
            or params.get('action', []) != ['OpenLayout']
            or len(params.get('id', [])) != 1 or not params['id'][0].strip()):
        raise ValueError('Layout sem link oficial e identificador válido.')
    return hashlib.sha256(params['id'][0].encode()).hexdigest()


def catalogo(ttl=60):
    rows = _linhas_planilha('Layouts', ttl=ttl)
    layouts = _projetar_layouts(rows, 'CWL', limite=len(rows))['layouts']
    result = {}
    for item in layouts:
        key = identidade_layout(item['link'])
        result.setdefault(key, {**item, 'id': key})
    return list(result.values())


_MEMBROS_LOCK = threading.Lock()
_MEMBROS_CACHE = (0, [], '')


def membros():
    global _MEMBROS_CACHE
    with _MEMBROS_LOCK:
        if time.monotonic() - _MEMBROS_CACHE[0] < 120:
            return _MEMBROS_CACHE[1], _MEMBROS_CACHE[2]
        from supercell import supercell_get
        clan = supercell_get('/clans/%23YVLGUJQY')
        if clan.get('tag') != '#YVLGUJQY' or not isinstance(clan.get('memberList'), list):
            raise ValueError('Lista do clã indisponível.')
        contas = sorted([
            {'tag': m['tag'], 'nome': m['name'], 'cv': m['townHallLevel']}
            for m in clan['memberList'] if m.get('townHallLevel') in (18, 19)
        ], key=lambda m: (-m['cv'], m['nome'].casefold()))
        stamp = datetime.now(timezone.utc).isoformat()
        _MEMBROS_CACHE = (time.monotonic(), contas, stamp)
        return contas, stamp


class Escolha(BaseModel):
    pedido_id: UUID
    edicao: str = Field(pattern=r'^\d{4}-\d{2}$')
    layout_id: str = Field(pattern=r'^[a-f0-9]{64}$')
    player_tag: str = Field(pattern=r'^#[0289PYLQGRJCUV]+$', max_length=20)
    reserva_anterior: UUID | None = None


class Liberacao(BaseModel):
    pedido_id: UUID
    edicao: str = Field(pattern=r'^\d{4}-\d{2}$')
    reserva_id: UUID
    motivo: str = Field(min_length=3, max_length=300)


class Reservas:
    def __init__(self, path):
        self.path = Path(path)
        with closing(self.conectar()) as db, db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS reservas (
                  edicao TEXT NOT NULL, layout_id TEXT NOT NULL,
                  player_tag TEXT NOT NULL, nome TEXT NOT NULL,
                  reserva_id TEXT NOT NULL UNIQUE, criado_em TEXT NOT NULL,
                  PRIMARY KEY (edicao,layout_id), UNIQUE(edicao,player_tag));
                CREATE TABLE IF NOT EXISTS eventos (
                  pedido_id TEXT PRIMARY KEY, assinatura TEXT NOT NULL,
                  edicao TEXT NOT NULL, acao TEXT NOT NULL, autor TEXT NOT NULL,
                  registrado_em TEXT NOT NULL, detalhes TEXT NOT NULL);
            ''')

    def conectar(self):
        db = sqlite3.connect(str(self.path), timeout=30)
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def transacao(self):
        with closing(self.conectar()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            yield db

    def listar(self, edicao):
        with closing(self.conectar()) as db:
            return [dict(row) for row in db.execute('SELECT * FROM reservas WHERE edicao=?', (edicao,))]

    def _repetido(self, db, dados, autor):
        signature = hashlib.sha256((dados.model_dump_json() + autor).encode()).hexdigest()
        row = db.execute('SELECT assinatura FROM eventos WHERE pedido_id=?', (str(dados.pedido_id),)).fetchone()
        if row and row['assinatura'] != signature:
            raise HTTPException(409, 'Identificador de envio já utilizado. Atualize a lista.')
        return bool(row), signature

    def _evento(self, db, dados, signature, acao, autor, detalhes):
        db.execute('INSERT INTO eventos VALUES (?,?,?,?,?,?,?)', (
            str(dados.pedido_id), signature, dados.edicao, acao, autor,
            datetime.now(timezone.utc).isoformat(), json.dumps(detalhes, ensure_ascii=False)))

    def escolher(self, dados, validar, edicao):
        if dados.edicao != edicao:
            raise HTTPException(409, 'A edição da CWL mudou. Atualize a página.')
        with self.transacao() as db:
            repeated, signature = self._repetido(db, dados, 'declaracao_publica')
            if repeated:
                return {'ok': True, 'repetido': True}
            conta = validar(dados)
            ocupado = db.execute('SELECT * FROM reservas WHERE edicao=? AND layout_id=?', (edicao, dados.layout_id)).fetchone()
            if ocupado:
                raise HTTPException(409, 'Este layout já foi escolhido. Atualize a lista e escolha outro.')
            anterior = db.execute('SELECT * FROM reservas WHERE edicao=? AND player_tag=?', (edicao, dados.player_tag)).fetchone()
            expected = str(dados.reserva_anterior) if dados.reserva_anterior else None
            if (anterior['reserva_id'] if anterior else None) != expected:
                raise HTTPException(409, 'A escolha desta vila mudou. Atualize antes de confirmar uma troca.')
            if anterior:
                db.execute('DELETE FROM reservas WHERE reserva_id=?', (anterior['reserva_id'],))
            now = datetime.now(timezone.utc).isoformat()
            db.execute('INSERT INTO reservas VALUES (?,?,?,?,?,?)', (edicao, dados.layout_id, dados.player_tag, conta['nome'], str(dados.pedido_id), now))
            self._evento(db, dados, signature, 'TROCA' if anterior else 'ESCOLHA', 'declaracao_publica',
                         {'anterior': dict(anterior) if anterior else None, 'layout_id': dados.layout_id, 'player_tag': dados.player_tag, 'nome': conta['nome']})
        return {'ok': True, 'repetido': False}

    def liberar(self, dados, autor):
        with self.transacao() as db:
            repeated, signature = self._repetido(db, dados, autor)
            if repeated:
                return {'ok': True, 'repetido': True}
            row = db.execute('SELECT * FROM reservas WHERE edicao=? AND reserva_id=?', (dados.edicao, str(dados.reserva_id))).fetchone()
            if not row:
                raise HTTPException(409, 'Esta reserva já mudou ou foi liberada. Atualize a lista.')
            db.execute('DELETE FROM reservas WHERE reserva_id=?', (str(dados.reserva_id),))
            self._evento(db, dados, signature, 'LIBERACAO_ADMIN', autor, {'reserva': dict(row), 'motivo': dados.motivo})
        return {'ok': True, 'repetido': False}

    @contextmanager
    def permitir_exclusao(self, link):
        with self.transacao() as db:
            if db.execute('SELECT 1 FROM reservas WHERE edicao=? AND layout_id=?', (edicao_atual(), identidade_layout(link))).fetchone():
                raise ValueError('Libere a reserva CWL antes de excluir este layout.')
            yield


def validar_escolha(dados):
    layouts = catalogo(ttl=0)
    if not any(x['id'] == dados.layout_id for x in layouts):
        raise HTTPException(409, 'Layout CWL removido ou indisponível. Atualize a lista.')
    contas, _ = membros()
    conta = next((m for m in contas if m['tag'] == dados.player_tag), None)
    if not conta:
        raise HTTPException(409, 'A vila precisa estar no Winning Wars e ser CV 18 ou CV 19.')
    return conta


def instalar_cwl(app, historico, autenticar):
    store = Reservas(Path(historico).with_name('layouts_cwl.sqlite3'))
    tentativas, lock = {}, threading.Lock()

    def origem(request):
        if request.headers.get('origin') not in {'https://www.winningwars.com.br', 'https://winningwars.com.br'} or request.headers.get('sec-fetch-site') == 'cross-site':
            raise HTTPException(403, 'Origem não permitida.')

    def limite(request):
        # Apenas controle de frequência; não representa autenticação do membro.
        key = request.headers.get('x-real-ip') or (request.client.host if request.client else '-')
        now = time.monotonic()
        with lock:
            for ip in list(tentativas):
                if not tentativas[ip] or now - tentativas[ip][-1] > 60:
                    del tentativas[ip]
            queue = tentativas.setdefault(key, deque())
            while queue and now - queue[0] > 60:
                queue.popleft()
            if len(queue) >= 20 or len(tentativas) > 2048:
                raise HTTPException(429, 'Muitas escolhas seguidas. Aguarde um minuto.')
            queue.append(now)

    @app.get('/v1/cwl/layouts')
    def consultar(response: Response):
        response.headers['Cache-Control'] = 'no-store'
        try:
            edicao = edicao_atual()
            contas, stamp = membros()
            return {'edicao': edicao, 'membros': contas, 'membros_consultados_em': stamp,
                    'layouts': catalogo(), 'reservas': store.listar(edicao)}
        except Exception as erro:
            raise HTTPException(503, 'Não foi possível consultar os layouts CWL e membros. Tente novamente.') from erro

    @app.post('/v1/cwl/reserve')
    def reservar(dados: Escolha, request: Request):
        origem(request)
        limite(request)
        try:
            return store.escolher(dados, validar_escolha, edicao_atual())
        except HTTPException:
            raise
        except Exception as erro:
            raise HTTPException(503, 'Não foi possível confirmar a reserva. Atualize a lista antes de tentar novamente.') from erro

    @app.post('/v1/admin/cwl/release')
    def liberar(dados: Liberacao, request: Request):
        origem(request)
        autor = autenticar(request)['usuario']
        return store.liberar(dados, autor)

    return store
