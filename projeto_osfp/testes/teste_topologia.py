
import sys
from pathlib import Path
import unittest

# Adiciona a pasta principal do projeto ao caminho de busca
sys.path.append(str(Path(__file__).resolve().parent.parent))

from topologia import Roteador, Enlace, Rede, topologia_exemplo


class TestRoteador(unittest.TestCase):

    def test_criar_roteador(self):
        roteador = Roteador("R1")
        self.assertEqual(roteador.id, "R1")

    def test_roteador_com_identificador_vazio(self):
        with self.assertRaises(ValueError):
            Roteador("")

    def test_roteador_com_identificador_invalido(self):
        with self.assertRaises(ValueError):
            Roteador("   ")


class TestEnlace(unittest.TestCase):

    def test_criar_enlace(self):
        enlace = Enlace("R1", "R2", 10)

        self.assertEqual(enlace.origem, "R1")
        self.assertEqual(enlace.destino, "R2")
        self.assertEqual(enlace.custo, 10)
        self.assertTrue(enlace.ativo)

    def test_custo_zero(self):
        with self.assertRaises(ValueError):
            Enlace("R1", "R2", 0)

    def test_custo_negativo(self):
        with self.assertRaises(ValueError):
            Enlace("R1", "R2", -5)

    def test_custo_decimal(self):
        with self.assertRaises(ValueError):
            Enlace("R1", "R2", 2.5)

    def test_enlace_com_origem_e_destino_iguais(self):
        with self.assertRaises(ValueError):
            Enlace("R1", "R1", 5)


class TestRede(unittest.TestCase):

    def setUp(self):
        """Executado antes de cada teste."""

        self.rede = Rede()

        self.rede.adicionar_roteador("R1")
        self.rede.adicionar_roteador("R2")
        self.rede.adicionar_roteador("R3")

    def test_adicionar_roteador(self):
        self.rede.adicionar_roteador("R4")

        self.assertIn("R4", self.rede.roteadores)
        self.assertIn("R4", self.rede.adjacencia)

    def test_impedir_roteador_duplicado(self):
        with self.assertRaises(ValueError):
            self.rede.adicionar_roteador("R1")

    def test_remover_roteador(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        self.rede.remover_roteador("R1")

        self.assertNotIn("R1", self.rede.roteadores)
        self.assertNotIn("R1", self.rede.adjacencia)
        self.assertNotIn("R1", self.rede.adjacencia["R2"])

    def test_adicionar_enlace(self):
        enlace = self.rede.adicionar_enlace("R1", "R2", 10)

        self.assertEqual(enlace.custo, 10)
        self.assertIn("R2", self.rede.adjacencia["R1"])
        self.assertIn("R1", self.rede.adjacencia["R2"])

    def test_enlace_compartilhado_nos_dois_sentidos(self):
        enlace = self.rede.adicionar_enlace("R1", "R2", 10)

        self.assertIs(
            self.rede.adjacencia["R1"]["R2"],
            self.rede.adjacencia["R2"]["R1"]
        )

        self.assertIs(
            self.rede.obter_enlace("R1", "R2"),
            enlace
        )

    def test_impedir_enlace_duplicado(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        with self.assertRaises(ValueError):
            self.rede.adicionar_enlace("R1", "R2", 10)

    def test_remover_enlace(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        self.rede.remover_enlace("R1", "R2")

        self.assertNotIn("R2", self.rede.adjacencia["R1"])
        self.assertNotIn("R1", self.rede.adjacencia["R2"])

    def test_alterar_custo(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        self.rede.alterar_custo("R1", "R2", 20)

        self.assertEqual(
            self.rede.obter_enlace("R1", "R2").custo,
            20
        )

    def test_impedir_custo_invalido(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        with self.assertRaises(ValueError):
            self.rede.alterar_custo("R1", "R2", -10)

    def test_desativar_enlace(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        self.rede.desativar_enlace("R1", "R2")

        self.assertFalse(
            self.rede.obter_enlace("R1", "R2").ativo
        )

    def test_ativar_enlace(self):
        self.rede.adicionar_enlace("R1", "R2", 5)

        self.rede.desativar_enlace("R1", "R2")
        self.rede.ativar_enlace("R1", "R2")

        self.assertTrue(
            self.rede.obter_enlace("R1", "R2").ativo
        )

    def test_vizinhos_consideram_apenas_enlaces_ativos(self):
        self.rede.adicionar_enlace("R1", "R2", 5)
        self.rede.adicionar_enlace("R1", "R3", 10)

        self.rede.desativar_enlace("R1", "R2")

        self.assertEqual(
            self.rede.vizinhos("R1"),
            [("R3", 10)]
        )

    def test_vizinhos_incluindo_enlaces_inativos(self):
        self.rede.adicionar_enlace("R1", "R2", 5)
        self.rede.desativar_enlace("R1", "R2")

        self.assertEqual(
            self.rede.vizinhos("R1", incluir_inativos=True),
            [("R2", 5)]
        )

    def test_impedir_operacao_com_roteador_inexistente(self):
        with self.assertRaises(ValueError):
            self.rede.adicionar_enlace("R1", "R9", 5)

    def test_listar_enlaces_ativos_sem_duplicidade(self):
        self.rede.adicionar_enlace("R1", "R2", 5)
        self.rede.adicionar_enlace("R2", "R3", 10)

        enlaces = self.rede.enlaces_ativos()

        self.assertEqual(len(enlaces), 2)


class TestTopologiaExemplo(unittest.TestCase):

    def test_quantidade_de_roteadores(self):
        rede = topologia_exemplo()

        self.assertEqual(len(rede.roteadores), 6)

    def test_quantidade_de_enlaces(self):
        rede = topologia_exemplo()

        self.assertEqual(len(rede.enlaces_ativos()), 7)

    def test_conectividade_da_topologia(self):
        rede = topologia_exemplo()

        self.assertIn(("R2", 2), rede.vizinhos("R1"))
        self.assertIn(("R3", 1), rede.vizinhos("R1"))

    def test_custo_do_caminho_de_exemplo(self):
        rede = topologia_exemplo()

        caminho_1 = (
            rede.obter_enlace("R1", "R2").custo
            + rede.obter_enlace("R2", "R4").custo
        )

        caminho_2 = (
            rede.obter_enlace("R1", "R3").custo
            + rede.obter_enlace("R3", "R5").custo
            + rede.obter_enlace("R5", "R4").custo
        )

        self.assertEqual(caminho_1, 4)
        self.assertEqual(caminho_2, 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
