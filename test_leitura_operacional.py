import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from plataforma_api.conteudo import obter_planejamento
from plataforma_api.leitura_operacional import ler_documento


class LeituraOperacional(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='leitura-test-', dir=Path(__file__).resolve().parent)
        self.path = Path(self.tmp.name) / 'historico.sqlite3'
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE versoes (sequencia INTEGER PRIMARY KEY,tipo TEXT,chave TEXT,conteudo TEXT)')

    def tearDown(self): self.tmp.cleanup()

    def inserir(self, operacional=False, documento=None):
        raw=json.dumps(documento if documento is not None else {'versao':1,'guerras_liga':[],'publicado_em':'atual'})
        with closing(sqlite3.connect(self.path)) as db, db:
            if operacional:
                db.execute('CREATE TABLE IF NOT EXISTS estados_operacionais (tipo TEXT,chave TEXT,conteudo TEXT,PRIMARY KEY(tipo,chave))')
                db.execute('INSERT INTO estados_operacionais VALUES (?,?,?)',('planejamento','atual',raw))
            else: db.execute('INSERT INTO versoes(tipo,chave,conteudo) VALUES (?,?,?)',('planejamento','atual',raw))

    def test_planejamento_somente_no_estado_atual(self):
        self.inserir(True); antes=self.path.read_bytes()
        self.assertEqual(obter_planejamento(self.path)['publicado_em'],'atual')
        self.assertEqual(self.path.read_bytes(),antes)

    def test_arquivo_antigo_sem_tabela_operacional(self):
        self.inserir(); self.assertEqual(obter_planejamento(self.path)['versao'],1)

    def test_estado_atual_prevalece_sobre_historico_antigo(self):
        self.inserir(documento={'versao':1,'guerras_liga':[],'publicado_em':'antigo'})
        self.inserir(True); self.assertEqual(obter_planejamento(self.path)['publicado_em'],'atual')

    def test_tabela_nova_vazia_usa_historico(self):
        self.inserir()
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('CREATE TABLE estados_operacionais (tipo TEXT,chave TEXT,conteudo TEXT)')
        self.assertEqual(obter_planejamento(self.path)['versao'],1)

    def test_ausente_permanece_erro(self):
        with self.assertRaisesRegex(ValueError,'ausente'): obter_planejamento(self.path)

    def test_estado_atual_invalido_nao_mascara_com_antigo(self):
        self.inserir(); self.inserir(True,{'versao':2,'guerras_liga':[]})
        with self.assertRaises(ValueError): obter_planejamento(self.path)

    def test_tipo_json_invalido_bloqueado(self):
        self.inserir(True,[])
        with self.assertRaises(ValueError): ler_documento(self.path,'planejamento','atual')


if __name__=='__main__': unittest.main()
