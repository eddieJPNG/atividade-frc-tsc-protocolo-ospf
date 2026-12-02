import unittest
import sys
from pathlib import Path


sys.path.append(str(Path(__file__).resolve().parent.parent))

from lsdb import LSDB, montar_lsdb
from topologia import topologia_exemplo, Rede
from lsa import LSA




class TesteLSDB(unittest.TestCase):
    def setUp(self):
        self.rede = topologia_exemplo()
        self.banco = LSDB(self.rede)
        self.banco.atualizar()

    def test_sincronizacao(self):
        self.assertTrue(self.banco.sincronizadas())
        for r in self.rede.roteadores:
            self.assertEqual(set(self.banco.bases[r]), set(self.rede.roteadores))
        self.assertIsNot(self.banco.bases['R1']['R1'], self.banco.bases['R2']['R1'])

    def test_grafo(self):
        esperado = {r: dict(self.rede.vizinhos(r)) for r in self.rede.roteadores}
        self.assertEqual(montar_lsdb(self.rede), esperado)

    def test_descartar_antigo(self):
        atual = self.banco.bases['R1']['R1']
        self.assertFalse(self.banco.instalar('R1', LSA('R1', atual.sequencia, 0, [])))
        self.assertEqual(self.banco.bases['R1']['R1'], atual)

    def test_atualizacao(self):
        self.rede.alterar_custo('R1', 'R2', 9)
        self.banco.atualizar()
        self.assertEqual(self.banco.grafo('R1')['R2']['R1'], 9)
        self.rede.desativar_enlace('R1', 'R2')
        self.banco.atualizar()
        self.assertNotIn('R2', self.banco.grafo('R1')['R1'])
        self.assertTrue(self.banco.sincronizadas())

    def test_particao(self):
        rede = Rede()
        for r in ('A', 'B'):
            rede.adicionar_roteador(r)
        rede.adicionar_enlace('A', 'B', 1)
        banco = LSDB(rede)
        banco.atualizar()
        rede.desativar_enlace('A', 'B')
        banco.atualizar()
        self.assertFalse(banco.sincronizadas())
        self.assertEqual(set(banco.bases['A']), {'A'})
        self.assertEqual(banco.grafo('A'), {'A': {}, 'B': {}})
        with self.assertRaises(ValueError):
            montar_lsdb(rede)
        rede.ativar_enlace('A', 'B')
        banco.atualizar()
        self.assertTrue(banco.sincronizadas())


if __name__ == '__main__':
    unittest.main()
