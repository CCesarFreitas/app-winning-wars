import unittest
from plataforma_api.estatisticas_clas import CachePerfis, projetar_perfil, tags_planejamento


class EstatisticasClas(unittest.TestCase):
    def test_zero_e_ausente_sao_diferentes(self):
        result=projetar_perfil('#YVLGUJQY',{'tag':'#YVLGUJQY','warWinStreak':0})
        self.assertEqual(result['sequencia'],0);self.assertIsNone(result['vitorias'])

    def test_dados_invalidos_nao_viram_contagem(self):
        r=projetar_perfil('#YVLGUJQY',{'tag':'#YVLGUJQY','warWinStreak':True,'warWins':-1})
        self.assertIsNone(r['sequencia']);self.assertIsNone(r['vitorias'])
        with self.assertRaises(ValueError):projetar_perfil('#YVLGUJQY',{'tag':'#ABC'})

    def test_consulta_cache_e_renovacao(self):
        calls=[];clock=[0]
        def fetch(tag):calls.append(tag);return projetar_perfil(tag,{'tag':tag,'warWinStreak':82,'warWins':388})
        cache=CachePerfis(fetch,lambda:clock[0])
        try:
            self.assertTrue(cache.consultar(['#YVLGUJQY'])['clas'][0]['carregando'])
            cache.pendentes['#YVLGUJQY'].result(timeout=2)
            self.assertEqual(cache.consultar(['#YVLGUJQY'])['clas'][0]['sequencia'],82)
            cache.consultar(['#YVLGUJQY']);self.assertEqual(len(calls),1)
            clock[0]=901
            self.assertTrue(cache.consultar(['#YVLGUJQY'])['clas'][0]['carregando'])
            cache.pendentes['#YVLGUJQY'].result(timeout=2)
            self.assertEqual(cache.consultar(['#YVLGUJQY'])['clas'][0]['vitorias'],388)
            self.assertEqual(len(calls),2)
        finally:cache.pool.shutdown(wait=True)

    def test_falha_nao_inventa_zero_nem_expoe_erro(self):
        def fail(_):raise RuntimeError('erro externo sensivel')
        cache=CachePerfis(fail)
        try:
            cache.consultar(['#YVLGUJQY'])
            try:cache.pendentes['#YVLGUJQY'].result(timeout=2)
            except RuntimeError:pass
            r=cache.consultar(['#YVLGUJQY'])['clas'][0]
            self.assertIsNone(r['sequencia']);self.assertFalse(r['carregando'])
            self.assertNotIn('sensivel',str(r))
        finally:cache.pool.shutdown(wait=True)

    def test_so_clas_do_planejamento(self):
        d={'grupo':{'dados':{'clans':[{'tag':'#YVLGUJQY'},{'tag':'../../etc'}]}},'comum':{'dados':{'clan':{'tag':'#YVLGUJQY'},'opponent':{'tag':'#2QQYGPUU'}}}}
        self.assertEqual(tags_planejamento(d),['#2QQYGPUU','#YVLGUJQY'])

if __name__=='__main__':unittest.main()
