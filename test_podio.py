import unittest
from plataforma_api.podio import projetar_podios

class PodioTests(unittest.TestCase):
    def setUp(self):
        self.h = [['TemporadaID','JogadorID','Jogador','Total','Posicao'],
                  ['2026-11','1','Campeão ♤','100','1'],
                  ['2026-11','2','Segundo','90','2'],
                  ['2026-11','3','Terceiro','80','3'],
                  ['2026-11','4','Quarto','70','4']]
        self.t = [['TemporadaID','MesAno','Status','Primeiro','Segundo','Terceiro'],
                  ['2026-11','novembro/2026','Fechada','Campeão ♤','Segundo','Terceiro'],
                  ['2026-12','dezembro/2026','Aberta','','','']]
    def result(self): return projetar_podios(self.h,self.t)['temporadas']
    def test_archived_only_after_rollover(self):
        r=self.result(); self.assertEqual(len(r),1); self.assertFalse(r[0]['bloqueio'])
        self.assertEqual(r[0]['podio'][0]['nome'],'Campeão ♤')
    def test_tie_with_fourth(self):
        self.h[-1][3]='80'; self.assertIn('Empate',self.result()[0]['bloqueio'])
    def test_tie_first(self):
        self.h[2][3]='100'; self.assertIn('Empate',self.result()[0]['bloqueio'])
    def test_duplicate(self):
        self.h.append(self.h[1]); self.assertTrue(self.result()[0]['bloqueio'])
    def test_mismatched_winner(self):
        self.t[1][3]='Outro'; self.assertTrue(self.result()[0]['bloqueio'])
    def test_insufficient(self):
        self.h=self.h[:3]; self.assertTrue(self.result()[0]['bloqueio'])
    def test_score_order(self):
        self.h[2][3]='110'; self.assertTrue(self.result()[0]['bloqueio'])
    def test_lower_tie_allowed(self):
        self.h.append(['2026-11','5','Quinto','70','5']); self.assertFalse(self.result()[0]['bloqueio'])

if __name__=='__main__': unittest.main()
