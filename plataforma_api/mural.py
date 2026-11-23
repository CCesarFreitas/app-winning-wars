"""Recados compartilhados, isolados do banco de pontuação e com exclusão auditada."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import UUID
from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator


class NovoRecado(BaseModel):
    id: UUID
    titulo: str = Field(min_length=1, max_length=85)
    mensagem: str = Field(min_length=1, max_length=1600)
    assunto: Literal['Clã', 'Liga', 'Guerras', 'Raides', 'Competição']
    cor: Literal['purple', 'blue', 'gold'] = 'purple'
    fixado: bool = False

    @field_validator('titulo', 'mensagem')
    @classmethod
    def limpar(cls, valor):
        valor = valor.strip()
        if not valor:
            raise ValueError('Texto obrigatório')
        return valor


def conectar(path):
    db = sqlite3.connect(str(path), timeout=10)
    db.row_factory = sqlite3.Row
    return db


def instalar_mural(app, historico, autenticar):
    path = Path(historico).with_name('mural.sqlite3')
    with closing(conectar(path)) as db, db:
        db.execute('''CREATE TABLE IF NOT EXISTS recados (
            id TEXT PRIMARY KEY, titulo TEXT NOT NULL, mensagem TEXT NOT NULL,
            assunto TEXT NOT NULL, cor TEXT NOT NULL, fixado INTEGER NOT NULL,
            publicado_em TEXT NOT NULL, autor TEXT NOT NULL,
            apagado_em TEXT, apagado_por TEXT)''')

    def autor(request):
        if request.headers.get('sec-fetch-site') == 'cross-site':
            raise HTTPException(403, 'origem_nao_permitida')
        origin = request.headers.get('origin')
        if origin and origin not in {'https://www.winningwars.com.br', 'https://winningwars.com.br'}:
            raise HTTPException(403, 'origem_nao_permitida')
        return autenticar(request)['usuario']

    @app.get('/v1/mural')
    def listar(response: Response):
        response.headers['Cache-Control'] = 'no-store'
        with closing(conectar(path)) as db:
            rows = db.execute('''SELECT id,titulo,mensagem,assunto,cor,fixado,publicado_em
                FROM recados WHERE apagado_em IS NULL
                ORDER BY fixado DESC,publicado_em DESC,id DESC LIMIT 100''').fetchall()
        return {'recados': [{**dict(r), 'fixado': bool(r['fixado'])} for r in rows]}

    @app.post('/v1/admin/mural')
    def publicar(dados: NovoRecado, request: Request):
        usuario = autor(request)
        key = str(dados.id)
        payload = (dados.titulo, dados.mensagem, dados.assunto, dados.cor, int(dados.fixado))
        with closing(conectar(path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM recados WHERE id=?', (key,)).fetchone()
            if old:
                previous = tuple(old[k] for k in ('titulo','mensagem','assunto','cor','fixado'))
                if previous != payload or old['autor'] != usuario or old['apagado_em']:
                    raise HTTPException(409, 'Este envio já foi usado. Atualize o mural.')
                return {'ok': True, 'id': key, 'repetido': True}
            if db.execute('SELECT count(*) FROM recados WHERE apagado_em IS NULL').fetchone()[0] >= 100:
                raise HTTPException(409, 'Limite de 100 recados ativos. Apague avisos antigos.')
            db.execute('INSERT INTO recados (id,titulo,mensagem,assunto,cor,fixado,publicado_em,autor) VALUES (?,?,?,?,?,?,?,?)',
                       (key, *payload, datetime.now(timezone.utc).isoformat(), usuario))
        return {'ok': True, 'id': key, 'repetido': False}

    @app.post('/v1/admin/mural/{recado_id}/apagar')
    def apagar(recado_id: UUID, request: Request):
        usuario = autor(request)
        with closing(conectar(path)) as db, db:
            row = db.execute('SELECT id FROM recados WHERE id=?', (str(recado_id),)).fetchone()
            if not row:
                raise HTTPException(404, 'Recado não encontrado.')
            db.execute('UPDATE recados SET apagado_em=?,apagado_por=? WHERE id=? AND apagado_em IS NULL',
                       (datetime.now(timezone.utc).isoformat(), usuario, str(recado_id)))
        return {'ok': True}
