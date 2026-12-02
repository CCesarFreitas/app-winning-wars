import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from plataforma_api.cwl import Escolha, Liberacao, Reservas, identidade_layout, instalar_cwl, validar_escolha
from plataforma_api.operacoes_admin import preparar_layouts_lote


class CwlTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cwl-test-", dir=Path(__file__).resolve().parent)
        self.store = Reservas(Path(self.tmp.name) / 'cwl.sqlite3')
        self.edicao = '2026-12'
        self.a = identidade_layout('https://link.clashofclans.com/pt?action=OpenLayout&id=TH18-AAA')
        self.b = identidade_layout('https://link.clashofclans.com/en?id=TH19-BBB&action=OpenLayout')

    def tearDown(self):
        self.tmp.cleanup()

    def choice(self, layout=None, tag='#QCRUU9G0', previous=None):
        return Escolha(pedido_id=uuid4(), edicao=self.edicao, layout_id=layout or self.a, player_tag=tag, reserva_anterior=previous)

    def apply(self, choice):
        return self.store.escolher(choice, lambda _: {'nome': 'Vila ♤'}, self.edicao)

    def test_reserva_unicode_persistencia(self):
        self.apply(self.choice())
        rows = Reservas(self.store.path).listar(self.edicao)
        self.assertEqual(rows[0]['nome'], 'Vila ♤')
        self.assertEqual(len(rows), 1)

    def test_idempotencia_resposta_perdida(self):
        c = self.choice(); self.apply(c)
        self.assertTrue(self.apply(c)['repetido'])
        self.assertEqual(len(self.store.listar(self.edicao)), 1)

    def test_id_reutilizado_com_outro_conteudo(self):
        c = self.choice(); self.apply(c)
        with self.assertRaises(HTTPException):
            self.apply(c.model_copy(update={'layout_id': self.b}))

    def test_troca_atomica_auditada(self):
        c = self.choice(); self.apply(c)
        self.apply(self.choice(self.b, previous=c.pedido_id))
        self.assertEqual(self.store.listar(self.edicao)[0]['layout_id'], self.b)
        with self.store.transacao() as db:
            self.assertEqual([r[0] for r in db.execute('SELECT acao FROM eventos ORDER BY rowid')], ['ESCOLHA','TROCA'])

    def test_troca_sem_confirmar_anterior_bloqueada(self):
        self.apply(self.choice())
        with self.assertRaises(HTTPException): self.apply(self.choice(self.b))
        self.assertEqual(self.store.listar(self.edicao)[0]['layout_id'], self.a)

    def test_alvo_ocupado_preserva_reserva_anterior(self):
        c=self.choice(); self.apply(c); self.apply(self.choice(self.b, '#9YR2809R'))
        with self.assertRaises(HTTPException): self.apply(self.choice(self.b, previous=c.pedido_id))
        self.assertEqual(len(self.store.listar(self.edicao)), 2)

    def test_concorrencia_mesma_base(self):
        def run(tag):
            try: self.apply(self.choice(tag=tag)); return 200
            except HTTPException as e: return e.status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(run, ['#QCRUU9G0','#9YR2809R']))
        self.assertEqual(sorted(results), [200,409])
        self.assertEqual(len(self.store.listar(self.edicao)),1)

    def test_concorrencia_mesma_vila(self):
        def run(layout):
            try: self.apply(self.choice(layout)); return 200
            except HTTPException as e: return e.status_code
        with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(run,[self.a,self.b]))
        self.assertEqual(sorted(results), [200,409])

    def test_edicoes_isoladas(self):
        self.apply(self.choice())
        self.assertEqual(self.store.listar('2027-01'), [])
        c=self.choice().model_copy(update={'edicao':'2027-01'})
        self.store.escolher(c,lambda _: {'nome':'Nova'},'2027-01')
        self.assertEqual(len(self.store.listar('2026-12')),1)
        with self.assertRaises(HTTPException): self.apply(c)

    def test_admin_libera_sem_apagar_historico(self):
        c=self.choice(); self.apply(c)
        d=Liberacao(pedido_id=uuid4(),edicao=self.edicao,reserva_id=c.pedido_id,motivo='Vila incorreta')
        self.store.liberar(d,'Caio'); self.assertEqual(self.store.listar(self.edicao),[])
        self.assertTrue(self.store.liberar(d,'Caio')['repetido'])
        with self.store.transacao() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM eventos').fetchone()[0],2)

    def test_exclusao_reservada_bloqueada(self):
        self.apply(self.choice())
        with patch('plataforma_api.cwl.edicao_atual',return_value=self.edicao),self.assertRaises(ValueError):
            with self.store.permitir_exclusao('https://link.clashofclans.com/en?id=TH18-AAA&action=OpenLayout'): pass

    def test_identidade_independe_idioma_ordem_query(self):
        self.assertEqual(self.a,identidade_layout('https://link.clashofclans.com/en?id=TH18-AAA&action=OpenLayout'))
        for link in ['https://example.com/?action=OpenLayout&id=a','https://link.clashofclans.com/?action=OpenLayout']:
            with self.assertRaises(ValueError): identidade_layout(link)

    def test_publicacao_cwl_e_links_equivalentes(self):
        link='https://link.clashofclans.com/pt?action=OpenLayout&id=TH18-AAA'
        self.assertEqual(preparar_layouts_lote('Caio','CWL',18,[{'link':link}],'agora')[0]['Tipo'],'CWL')
        with self.assertRaises(ValueError): preparar_layouts_lote('Caio','CWL',17,[{'link':link}],'agora')
        with self.assertRaises(ValueError): preparar_layouts_lote('Caio','CWL',18,[{'link':link},{'link':link.replace('/pt?','/en?')}],'agora')

    def test_vila_fora_do_cla_ou_layout_removido(self):
        with patch('plataforma_api.cwl.catalogo',return_value=[{'id':self.a}]),patch('plataforma_api.cwl.membros',return_value=([],'')):
            with self.assertRaises(HTTPException): validar_escolha(self.choice())
        with patch('plataforma_api.cwl.catalogo',return_value=[]):
            with self.assertRaises(HTTPException): validar_escolha(self.choice())

    def test_liberacao_antiga_nao_apaga_nova_escolha(self):
        c=self.choice(); self.apply(c)
        d=Liberacao(pedido_id=uuid4(),edicao=self.edicao,reserva_id=c.pedido_id,motivo='Correção')
        self.store.liberar(d,'Admin')
        other=self.choice(tag='#9YR2809R'); self.apply(other)
        with self.assertRaises(HTTPException):
            self.store.liberar(d.model_copy(update={'pedido_id':uuid4()}),'Admin')
        self.assertEqual(self.store.listar(self.edicao)[0]['player_tag'],'#9YR2809R')

    def test_publicacao_rejeita_id_existente_com_outro_idioma(self):
        from test_api_layouts_admin import _Planilha
        from plataforma_api.operacoes_admin import publicar_layouts, LayoutDuplicadoError
        planilha=_Planilha()
        with patch('plataforma_api.operacoes_admin._planilha_escrita',return_value=planilha),patch('plataforma_api.operacoes_admin._backup',return_value='backup'),patch('plataforma_api.operacoes_admin.invalidar_conteudo'):
            publicar_layouts('Admin','CWL',18,[{'link':'https://link.clashofclans.com/pt?action=OpenLayout&id=TH18-AAA'}])
            with self.assertRaises(LayoutDuplicadoError):
                publicar_layouts('Admin','CWL',18,[{'link':'https://link.clashofclans.com/en?id=TH18-AAA&action=OpenLayout'}])

    def test_rotas_publicas_origem_e_admin(self):
        app=FastAPI()
        def auth(_): raise HTTPException(401,'login necessario')
        instalar_cwl(app,Path(self.tmp.name)/'historico.sqlite3',auth)
        origin={'Origin':'https://www.winningwars.com.br'}
        with TestClient(app) as client, patch('plataforma_api.cwl.edicao_atual',return_value=self.edicao),patch('plataforma_api.cwl.validar_escolha',return_value={'nome':'Vila'}):
            c=self.choice(); body=c.model_dump(mode='json')
            self.assertEqual(client.post('/v1/cwl/reserve',json=body).status_code,403)
            self.assertEqual(client.post('/v1/cwl/reserve',json=body,headers={'Origin':'https://example.com'}).status_code,403)
            self.assertEqual(client.post('/v1/cwl/reserve',json=body,headers=origin).status_code,200)
            self.assertEqual(client.post('/v1/cwl/reserve',json=body,headers=origin).status_code,200)
            d={'pedido_id':str(uuid4()),'edicao':self.edicao,'reserva_id':str(c.pedido_id),'motivo':'Teste'}
            self.assertEqual(client.post('/v1/admin/cwl/release',json=d,headers=origin).status_code,401)
            with patch('plataforma_api.cwl.membros',return_value=([],'')),patch('plataforma_api.cwl.catalogo',return_value=[]):
                r=client.get('/v1/cwl/layouts');self.assertEqual(r.status_code,200)
                self.assertEqual(r.headers['cache-control'],'no-store');self.assertEqual(len(r.json()['reservas']),1)


if __name__=='__main__': unittest.main()
