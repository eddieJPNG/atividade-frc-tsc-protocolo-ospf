import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from roteamento import gerar_tabela
from topologia import topologia_exemplo
from lsdb import LSDB


def tabela_de(rede, origem):
    """Roda LSA -> LSDB -> Dijkstra -> tabela para uma origem."""
    lsdb = LSDB(rede)
    lsdb.atualizar()
    return gerar_tabela(origem, lsdb.calcular_rotas(origem))


class TestGerarTabela(unittest.TestCase):
    def setUp(self):
        self.rotas = {
            "A": {"custo": 0, "proximo_salto": None, "caminho": ["A"]},
            "B": {"custo": 2, "proximo_salto": "B", "caminho": ["A", "B"]},
            "C": {"custo": 3, "proximo_salto": "B", "caminho": ["A", "B", "C"]},
            "D": {"custo": 5, "proximo_salto": "B", "caminho": ["A", "B", "C", "D"]},
        }

    def test_menor_custo_e_proximo_salto(self):
        tabela = gerar_tabela("A", self.rotas)
        self.assertIn(("D", "B", 5, "A -> B -> C -> D"), tabela)

    def test_origem_nao_aparece(self):
        tabela = gerar_tabela("A", self.rotas)
        self.assertNotIn("A", [linha[0] for linha in tabela])

    def test_ordenada_por_destino(self):
        tabela = gerar_tabela("A", self.rotas)
        destinos = [linha[0] for linha in tabela]
        self.assertEqual(destinos, sorted(destinos))

    def test_destino_inalcancavel_caminho_vazio(self):
        self.rotas["E"] = {"custo": float("inf"), "proximo_salto": None, "caminho": []}
        tabela = gerar_tabela("A", self.rotas)
        self.assertIn(("E", "Inalcançável", "∞", "-"), tabela)

    def test_destino_inalcancavel_custo_infinito(self):
        self.rotas["E"] = {"custo": float("inf"), "proximo_salto": None, "caminho": ["A", "E"]}
        tabela = gerar_tabela("A", self.rotas)
        self.assertIn(("E", "Inalcançável", "∞", "-"), tabela)


class TestTabelaComTopologiaReal(unittest.TestCase):
    def test_rede_inicial_menor_custo(self):
        # R1 -> R6: R1-R3-R5-R4-R6 custa 5 (4 enlaces);
        # R1-R2-R4-R6 tem menos saltos, mas custa 6.
        tabela = tabela_de(topologia_exemplo(), "R1")
        self.assertIn(("R6", "R3", 5, "R1 -> R3 -> R5 -> R4 -> R6"), tabela)

    def test_proximo_salto_e_primeiro_do_caminho(self):
        tabela = tabela_de(topologia_exemplo(), "R1")
        for destino, proximo, custo, caminho in tabela:
            self.assertEqual(proximo, caminho.split(" -> ")[1])

    def test_todos_os_destinos_sem_a_origem(self):
        tabela = tabela_de(topologia_exemplo(), "R1")
        destinos = [linha[0] for linha in tabela]
        self.assertEqual(destinos, ["R2", "R3", "R4", "R5", "R6"])

    def test_falha_de_enlace_muda_a_rota(self):
        # Sem R3-R5, R1 só chega a R4, R5 e R6 pelo lado de R2.
        rede = topologia_exemplo()
        rede.remover_enlace("R3", "R5")
        tabela = tabela_de(rede, "R1")
        self.assertIn(("R6", "R2", 6, "R1 -> R2 -> R4 -> R6"), tabela)
        self.assertIn(("R5", "R2", 5, "R1 -> R2 -> R4 -> R5"), tabela)

    def test_alteracao_de_custo_muda_a_rota(self):
        # Com R1-R3 custando 10, o caminho por R2 passa a ser o melhor.
        rede = topologia_exemplo()
        rede.alterar_custo("R1", "R3", 10)
        tabela = tabela_de(rede, "R1")
        self.assertIn(("R6", "R2", 6, "R1 -> R2 -> R4 -> R6"), tabela)

    def test_roteador_isolado_fica_inalcancavel(self):
        rede = topologia_exemplo()
        rede.remover_enlace("R4", "R6")
        rede.remover_enlace("R5", "R6")
        tabela = tabela_de(rede, "R1")
        self.assertIn(("R6", "Inalcançável", "∞", "-"), tabela)

    def test_enlace_desativado_se_comporta_como_falha(self):
        rede = topologia_exemplo()
        rede.desativar_enlace("R3", "R5")
        tabela = tabela_de(rede, "R1")
        self.assertIn(("R6", "R2", 6, "R1 -> R2 -> R4 -> R6"), tabela)


if __name__ == "__main__":
    unittest.main()