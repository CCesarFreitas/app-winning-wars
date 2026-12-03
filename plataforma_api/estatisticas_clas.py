"""Indicadores de guerras comuns, consultados sem bloquear o planejamento."""
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote


def projetar_perfil(tag, dados):
    if dados.get('tag') != tag:
        raise ValueError('Clã divergente')
    def numero(chave):
        valor = dados.get(chave)
        return valor if type(valor) is int and valor >= 0 else None
    return {'tag': tag, 'sequencia': numero('warWinStreak'), 'vitorias': numero('warWins'),
            'consultado_em': datetime.now(timezone.utc).isoformat(), 'carregando': False}


def buscar_perfil(tag):
    from supercell import supercell_get
    return projetar_perfil(tag, supercell_get('/clans/' + quote(tag, safe='')))


def tags_planejamento(documento):
    tags = {c.get('tag') for c in (documento.get('grupo') or {}).get('dados', {}).get('clans', [])}
    comum = (documento.get('comum') or {}).get('dados', {})
    for lado in ('clan', 'opponent'):
        tags.add((comum.get(lado) or {}).get('tag'))
    return sorted(t for t in tags if isinstance(t, str) and re.fullmatch(r'#[0289PYLQGRJCUV]+', t))[:10]


class CachePerfis:
    def __init__(self, buscar=buscar_perfil, relogio=time.monotonic):
        self.buscar, self.relogio = buscar, relogio
        self.pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix='perfis-clas')
        self.lock = threading.Lock()
        self.cache, self.pendentes = {}, {}

    def consultar(self, tags):
        agora = self.relogio()
        saida = []
        with self.lock:
            for tag, future in list(self.pendentes.items()):
                if future.done():
                    try:
                        valor = future.result()
                        self.cache[tag] = (agora + 900, valor)
                    except Exception:
                        self.cache[tag] = (agora + 60, {'tag': tag, 'sequencia': None, 'vitorias': None, 'consultado_em': None, 'carregando': False})
                    del self.pendentes[tag]
            # Apenas os clãs do planejamento podem disparar consultas externas.
            for tag in list(self.cache):
                if tag not in tags and self.cache[tag][0] <= agora:
                    del self.cache[tag]
            for tag in tags:
                cached = self.cache.get(tag)
                if cached and cached[0] > agora:
                    saida.append(cached[1])
                    continue
                if tag not in self.pendentes:
                    self.pendentes[tag] = self.pool.submit(self.buscar, tag)
                saida.append({'tag': tag, 'sequencia': None, 'vitorias': None, 'consultado_em': None, 'carregando': True})
        return {'clas': saida}


perfis = CachePerfis()
