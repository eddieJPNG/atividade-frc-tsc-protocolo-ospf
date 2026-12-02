import unittest
from projeto_osfp.topologia import topologia_exemplo
from projeto_osfp.lsa import LSA, Flooding


class TesteLSA(unittest.TestCase):
    def setUp(self):
        self.rede = topologia_exemplo()
        self.flooding = Flooding(self.rede)

    def test_geracao(self):
        lsa = self.flooding.gerar_lsa('R1')
        self.assertEqual(lsa.vizinhos, [('R2', 2), ('R3', 1)])
        self.assertEqual(lsa.idade, 0)
        self.assertEqual(self.flooding.gerar_lsa('R1').sequencia, 2)

    def test_divulgacao(self):
        lsa = self.flooding.gerar_lsa('R1')
        self.assertCountEqual(self.flooding.divulgar(lsa), self.rede.roteadores)
        self.assertEqual(self.flooding.divulgar(lsa), [])
        self.assertTrue(any('descartou' in linha for linha in self.flooding.log))

    def test_atualizacao(self):
        antigo = self.flooding.gerar_lsa('R1')
        self.flooding.divulgar(antigo)
        self.rede.desativar_enlace('R1', 'R2')
        novo = self.flooding.gerar_lsa('R1')
        self.assertEqual(novo.vizinhos, [('R3', 1)])
        self.assertCountEqual(self.flooding.divulgar(novo), self.rede.roteadores)
        self.assertEqual(self.flooding.divulgar(antigo), [])

    def test_integracao(self):
        instalados = []
        self.flooding.divulgar_todos(lambda destino, lsa: instalados.append((destino, lsa.roteador_id)))
        self.assertEqual(len(set(instalados)), 36)
        self.assertEqual(len(instalados), 36)


if __name__ == '__main__':
    unittest.main()
