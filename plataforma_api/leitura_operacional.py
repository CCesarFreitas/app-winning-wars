"""Leitura compatível com estados atuais e o arquivo histórico anterior."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def ler_documento(caminho, tipo, chave):
    uri = f'file:{Path(caminho).resolve().as_posix()}?mode=ro'
    with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db:
        # O coletor mantém projeções atuais fora das versões históricas desde
        # a otimização de armazenamento. A mesma precedência é usada por Arquivo.
        tem_estados = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='estados_operacionais'").fetchone()
        linha = None
        if tem_estados:
            linha = db.execute('SELECT conteudo FROM estados_operacionais WHERE tipo=? AND chave=?', (tipo, chave)).fetchone()
        if linha is None:
            linha = db.execute('SELECT conteudo FROM versoes WHERE tipo=? AND chave=? ORDER BY sequencia DESC LIMIT 1', (tipo, chave)).fetchone()
    if linha is None:
        raise ValueError(f'Documento ausente: {tipo}/{chave}')
    documento = json.loads(linha[0])
    if not isinstance(documento, dict):
        raise ValueError(f'Documento inválido: {tipo}/{chave}')
    return documento
