"""Simulação dinâmica de falhas, alterações de custos e recálculo de rotas.

Integrante 5 — Falhas, alterações e recálculo.

Esta camada recebe a topologia (Integrante 1), aciona o ciclo completo
LSA -> LSDB -> Dijkstra -> tabela (Integrantes 2, 3 e 4) e permite
aplicar eventos dinâmicos:

    * falha de enlaces;
    * recuperação de enlaces;
    * alteração de custo de enlaces.

Após cada evento a topologia é atualizada e as tabelas de roteamento de
todos os roteadores são recalculadas. A consulta ``tabela_reflete``
verifica se a tabela resultante reflete a alteração aplicada
(entrega: "Simulação dinâmica e testes de atualização").

Uso rápido:
    from simulacao import Simulacao

    sim = Simulacao()
    sim.tabelas["R1"]                          # tabela inicial
    sim.falhar_enlace("R3", "R5")              # falha + recálculo
    sim.tabela_reflete("R1", "R6",
                       proximo_salto="R2", custo=6)
    sim.recuperar_enlace("R3", "R5")           # recuperação + recálculo
    sim.alterar_custo("R1", "R3", 10)          # novo custo + recálculo
    sim.exibir_tabelas()                       # visualização
"""

from topologia import Rede, topologia_exemplo
from lsdb import LSDB
from roteamento import gerar_tabela, exibir_tabela


class Simulacao:
    """Aplica eventos na topologia e mantém as tabelas sempre atualizadas."""

    def __init__(self, rede: Rede | None = None):
        self.rede = rede if rede is not None else topologia_exemplo()
        self.lsdb = LSDB(self.rede)
        self.tabelas: dict[str, list[tuple]] = {}
        self.log: list[str] = []
        self.recalculos = 0

        # Estado inicial: ciclo completo sem eventos.
        self.recalcular()

    # ------------------------------------------------------------------ #
    # Eventos dinâmicos
    # ------------------------------------------------------------------ #

    def falhar_enlace(self, origem: str, destino: str) -> dict[str, list[tuple]]:
        """Simula a falha de um enlace e recalcula as tabelas."""

        enlace = self.rede.obter_enlace(origem, destino)

        if not enlace.ativo:
            self._registrar(
                f"falha: enlace {origem}-{destino} já estava inativo"
            )
            return self.tabelas

        self.rede.desativar_enlace(origem, destino)
        self._registrar(
            f"falha: enlace {origem}-{destino} inativado "
            f"(custo {enlace.custo})"
        )
        return self.recalcular()

    def recuperar_enlace(self, origem: str, destino: str) -> dict[str, list[tuple]]:
        """Reativa um enlace que falhou e recalcula as tabelas."""

        enlace = self.rede.obter_enlace(origem, destino)

        if enlace.ativo:
            self._registrar(
                f"recuperação: enlace {origem}-{destino} já estava ativo"
            )
            return self.tabelas

        self.rede.ativar_enlace(origem, destino)
        self._registrar(
            f"recuperação: enlace {origem}-{destino} reativado "
            f"(custo {enlace.custo})"
        )
        return self.recalcular()

    def alterar_custo(
        self, origem: str, destino: str, novo_custo: int
    ) -> dict[str, list[tuple]]:
        """Altera o custo de um enlace e recalcula as tabelas."""

        enlace = self.rede.obter_enlace(origem, destino)
        custo_anterior = enlace.custo

        self.rede.alterar_custo(origem, destino, novo_custo)
        self._registrar(
            f"custo: enlace {origem}-{destino} "
            f"{custo_anterior} -> {novo_custo}"
        )
        return self.recalcular()

    # ------------------------------------------------------------------ #
    # Recálculo
    # ------------------------------------------------------------------ #

    def recalcular(self) -> dict[str, list[tuple]]:
        """Aciona o recálculo completo: LSA -> LSDB -> Dijkstra -> tabela."""

        # 1. Divulga os LSAs e reconstrói as LSDBs de todos os roteadores.
        self.lsdb.atualizar()

        # 2. Calcula as rotas e gera a tabela de cada roteador.
        self.tabelas = {
            roteador: gerar_tabela(
                roteador, self.lsdb.calcular_rotas(roteador)
            )
            for roteador in sorted(self.rede.roteadores)
        }

        self.recalculos += 1
        self._registrar(
            f"recálculo #{self.recalculos}: "
            f"tabelas de {len(self.tabelas)} roteadores atualizadas"
        )
        return self.tabelas

    # ------------------------------------------------------------------ #
    # Consulta e verificação
    # ------------------------------------------------------------------ #

    def linha_da_tabela(self, origem: str, destino: str) -> tuple | None:
        """Retorna (destino, próximo salto, custo, caminho) ou None."""

        tabela = self.tabelas.get(origem)

        if tabela is None:
            raise ValueError(
                f"Tabela do roteador '{origem}' não existe."
            )

        for linha in tabela:
            if linha[0] == destino:
                return linha

        return None

    def tabela_reflete(
        self,
        origem: str,
        destino: str,
        proximo_salto: str | None = None,
        custo: int | None = None,
        caminho: str | None = None,
    ) -> bool:
        """Confere se a linha da tabela bate com o esperado após o evento.

        Compara apenas os campos informados. Retorna False se a linha
        não existir ou se algum campo informado divergir.
        """

        linha = self.linha_da_tabela(origem, destino)

        if linha is None:
            return False

        _, salto_real, custo_real, caminho_real = linha

        if proximo_salto is not None and salto_real != proximo_salto:
            return False

        if custo is not None and custo_real != custo:
            return False

        if caminho is not None and caminho_real != caminho:
            return False

        return True

    # ------------------------------------------------------------------ #
    # Visualização
    # ------------------------------------------------------------------ #

    def exibir_tabelas(self) -> None:
        """Exibe a tabela de roteamento de todos os roteadores."""

        for origem in sorted(self.tabelas):
            exibir_tabela(origem, self.tabelas[origem])

    def exibir_log(self) -> None:
        """Exibe o histórico de eventos e recálculos da simulação."""

        for evento in self.log:
            print(evento)

    def _registrar(self, mensagem: str) -> None:
        self.log.append(mensagem)


if __name__ == "__main__":
    print("=" * 50)
    print("SIMULAÇÃO DINÂMICA — FALHAS, CUSTOS E RECÁLCULO")
    print("=" * 50)

    sim = Simulacao()

    print("\n[1] ESTADO INICIAL")
    print(f"R1 -> R6: {sim.linha_da_tabela('R1', 'R6')}")

    print("\n[2] FALHA DO ENLACE R3-R5")
    sim.falhar_enlace("R3", "R5")
    print(f"R1 -> R6: {sim.linha_da_tabela('R1', 'R6')}")

    print("\n[3] RECUPERAÇÃO DO ENLACE R3-R5")
    sim.recuperar_enlace("R3", "R5")
    print(f"R1 -> R6: {sim.linha_da_tabela('R1', 'R6')}")

    print("\n[4] ALTERAÇÃO DO CUSTO R1-R3: 1 -> 10")
    sim.alterar_custo("R1", "R3", 10)
    print(f"R1 -> R6: {sim.linha_da_tabela('R1', 'R6')}")

    print("\n[5] RESTAURAÇÃO DO CUSTO R1-R3: 10 -> 1")
    sim.alterar_custo("R1", "R3", 1)
    print(f"R1 -> R6: {sim.linha_da_tabela('R1', 'R6')}")

    print("\n[6] HISTÓRICO DE EVENTOS E RECÁLCULOS")
    sim.exibir_log()

    print("\n[7] TABELAS FINAIS")
    sim.exibir_tabelas()
