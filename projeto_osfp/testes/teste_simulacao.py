import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from simulacao import Simulacao
from topologia import Rede


class TesteSimulacaoInicial(unittest.TestCase):
    def setUp(self):
        self.sim = Simulacao()

    def test_tabelas_para_todos_os_roteadores(self):
        self.assertEqual(
            list(self.sim.tabelas),
            ["R1", "R2", "R3", "R4", "R5", "R6"],
        )

    def test_tabela_inicial_menor_custo(self):
        # R1 -> R6: R1-R3-R5-R4-R6 custa 5; o caminho por R2 custa 6.
        self.assertIn(
            ("R6", "R3", 5, "R1 -> R3 -> R5 -> R4 -> R6"),
            self.sim.tabelas["R1"],
        )

    def test_linha_da_tabela(self):
        self.assertEqual(
            self.sim.linha_da_tabela("R1", "R6"),
            ("R6", "R3", 5, "R1 -> R3 -> R5 -> R4 -> R6"),
        )

    def test_linha_inexistente_retorna_none(self):
        # A própria origem não aparece na tabela.
        self.assertIsNone(self.sim.linha_da_tabela("R1", "R1"))

    def test_tabela_reflete_estado_inicial(self):
        self.assertTrue(
            self.sim.tabela_reflete(
                "R1", "R6", proximo_salto="R3", custo=5
            )
        )

    def test_recalculo_inicial_contabilizado(self):
        self.assertEqual(self.sim.recalculos, 1)


class TesteFalhaDeEnlace(unittest.TestCase):
    def setUp(self):
        self.sim = Simulacao()

    def test_falha_muda_a_rota(self):
        # Sem R3-R5, R1 só chega a R6 pelo lado de R2 (custo 6).
        self.sim.falhar_enlace("R3", "R5")

        self.assertTrue(
            self.sim.tabela_reflete(
                "R1",
                "R6",
                proximo_salto="R2",
                custo=6,
                caminho="R1 -> R2 -> R4 -> R6",
            )
        )

    def test_falha_aciona_recalculo(self):
        antes = self.sim.recalculos

        self.sim.falhar_enlace("R3", "R5")

        self.assertEqual(self.sim.recalculos, antes + 1)

    def test_falha_registrada_no_log(self):
        self.sim.falhar_enlace("R3", "R5")

        self.assertTrue(
            any("falha" in evento and "R3-R5" in evento
                for evento in self.sim.log)
        )

    def test_enlace_inativo_sai_da_tabela(self):
        self.sim.falhar_enlace("R3", "R5")

        tabela_r1 = [linha[0] for linha in self.sim.tabelas["R1"]]
        self.assertEqual(tabela_r1, ["R2", "R3", "R4", "R5", "R6"])

    def test_falha_repetida_e_idempotente(self):
        self.sim.falhar_enlace("R3", "R5")
        recalculos = self.sim.recalculos

        # Segunda falha no mesmo enlace: não recalcula de novo.
        self.sim.falhar_enlace("R3", "R5")

        self.assertEqual(self.sim.recalculos, recalculos)

    def test_recuperacao_restaura_a_rota_original(self):
        self.sim.falhar_enlace("R3", "R5")
        self.sim.recuperar_enlace("R3", "R5")

        self.assertTrue(
            self.sim.tabela_reflete(
                "R1",
                "R6",
                proximo_salto="R3",
                custo=5,
                caminho="R1 -> R3 -> R5 -> R4 -> R6",
            )
        )

    def test_enlace_inexistente_levanta_erro(self):
        with self.assertRaises(ValueError):
            self.sim.falhar_enlace("R1", "R9")

    def test_roteador_isolado_fica_inalcancavel(self):
        # Derrubando os dois enlaces de R6, ele fica isolado.
        self.sim.falhar_enlace("R4", "R6")
        self.sim.falhar_enlace("R5", "R6")

        self.assertEqual(
            self.sim.linha_da_tabela("R1", "R6"),
            ("R6", "Inalcançável", "∞", "-"),
        )


class TesteAlteracaoDeCusto(unittest.TestCase):
    def setUp(self):
        self.sim = Simulacao()

    def test_alteracao_muda_a_rota(self):
        # Com R1-R3 custando 10, o caminho por R2 passa a ser o melhor.
        self.sim.alterar_custo("R1", "R3", 10)

        self.assertTrue(
            self.sim.tabela_reflete(
                "R1",
                "R6",
                proximo_salto="R2",
                custo=6,
                caminho="R1 -> R2 -> R4 -> R6",
            )
        )

    def test_novo_custo_aparece_na_tabela(self):
        self.sim.alterar_custo("R1", "R3", 10)

        # O enlace direto R1-R3 ficou caro: a tabela agora desvia
        # para R1-R2-R4-R5-R3 (custo 6) em vez de usar o custo 10.
        self.assertEqual(
            self.sim.linha_da_tabela("R1", "R3"),
            ("R3", "R2", 6, "R1 -> R2 -> R4 -> R5 -> R3"),
        )

    def test_alteracao_aciona_recalculo(self):
        antes = self.sim.recalculos

        self.sim.alterar_custo("R1", "R3", 10)

        self.assertEqual(self.sim.recalculos, antes + 1)

    def test_alteracao_registrada_no_log(self):
        self.sim.alterar_custo("R1", "R3", 10)

        self.assertTrue(
            any("custo" in evento and "10" in evento
                for evento in self.sim.log)
        )

    def test_custo_invalido_levanta_erro(self):
        with self.assertRaises(ValueError):
            self.sim.alterar_custo("R1", "R3", 0)

    def test_restaurar_custo_devolve_a_rota(self):
        self.sim.alterar_custo("R1", "R3", 10)
        self.sim.alterar_custo("R1", "R3", 1)

        self.assertTrue(
            self.sim.tabela_reflete(
                "R1", "R6", proximo_salto="R3", custo=5
            )
        )


class TesteSimulacaoDinamica(unittest.TestCase):
    def test_sequencia_completa_de_eventos(self):
        sim = Simulacao()

        # Estado inicial: R1 -> R6 por R3, custo 5.
        self.assertTrue(
            sim.tabela_reflete("R1", "R6", proximo_salto="R3", custo=5)
        )

        # Falha desloca o caminho para o lado de R2.
        sim.falhar_enlace("R3", "R5")
        self.assertTrue(
            sim.tabela_reflete("R1", "R6", proximo_salto="R2", custo=6)
        )

        # Recuperação devolve o caminho original.
        sim.recuperar_enlace("R3", "R5")
        self.assertTrue(
            sim.tabela_reflete("R1", "R6", proximo_salto="R3", custo=5)
        )

        # Custo alto empurra o tráfego para R2 de novo.
        sim.alterar_custo("R1", "R3", 10)
        self.assertTrue(
            sim.tabela_reflete("R1", "R6", proximo_salto="R2", custo=6)
        )

        # Estado inicial + 3 eventos = 4 recálculos.
        self.assertEqual(sim.recalculos, 4)

        # A topologia reflete as alterações aplicadas.
        self.assertTrue(sim.rede.obter_enlace("R3", "R5").ativo)
        self.assertEqual(sim.rede.obter_enlace("R1", "R3").custo, 10)

    def test_lsdb_sincronizada_apos_eventos(self):
        sim = Simulacao()

        sim.falhar_enlace("R3", "R5")
        sim.alterar_custo("R5", "R4", 3)

        self.assertTrue(sim.lsdb.sincronizadas())

    def test_topologia_customizada(self):
        rede = Rede()
        for roteador in ("A", "B", "C"):
            rede.adicionar_roteador(roteador)
        rede.adicionar_enlace("A", "B", 1)
        rede.adicionar_enlace("B", "C", 1)
        rede.adicionar_enlace("A", "C", 5)

        sim = Simulacao(rede)
        self.assertTrue(
            sim.tabela_reflete(
                "A", "C", proximo_salto="B", custo=2,
                caminho="A -> B -> C",
            )
        )

        # Sem A-B, o enlace direto (custo 5) vira o melhor caminho.
        sim.falhar_enlace("A", "B")
        self.assertTrue(
            sim.tabela_reflete(
                "A", "C", proximo_salto="C", custo=5,
                caminho="A -> C",
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
