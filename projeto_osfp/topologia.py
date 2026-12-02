
"""
Modelo da topologia de rede utilizado pelo simulador OSPF.

A rede e representada como um grafo ponderado nao direcionado,
utilizando uma lista de adjacencia. Cada enlace e compartilhado
pelas entradas dos dois roteadores que ele conecta.
"""

from dataclasses import dataclass


@dataclass
class Roteador:
    """Representa um roteador identificado por um ID unico na rede."""

    id: str

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError(
                "O identificador do roteador deve ser uma string nao vazia."
            )


@dataclass
class Enlace:
    """Representa um enlace bidirecional entre dois roteadores."""

    origem: str
    destino: str
    custo: int
    ativo: bool = True

    def __post_init__(self):
        if not isinstance(self.origem, str) or not self.origem.strip():
            raise ValueError("A origem deve ser uma string nao vazia.")

        if not isinstance(self.destino, str) or not self.destino.strip():
            raise ValueError("O destino deve ser uma string nao vazia.")

        if self.origem == self.destino:
            raise ValueError("Um roteador nao pode estar conectado a si mesmo.")

        if (
            not isinstance(self.custo, int)
            or isinstance(self.custo, bool)
            or self.custo <= 0
        ):
            raise ValueError("O custo deve ser um numero inteiro positivo.")

        if not isinstance(self.ativo, bool):
            raise ValueError("O estado do enlace deve ser booleano.")


class Rede:
    """Gerencia roteadores e enlaces por meio de uma lista de adjacencia."""

    def __init__(self):
        self.roteadores: dict[str, Roteador] = {}
        self.adjacencia: dict[str, dict[str, Enlace]] = {}

    def adicionar_roteador(self, identificador: str) -> Roteador:
        """Adiciona um roteador e retorna o objeto criado."""

        roteador = (
            identificador
            if isinstance(identificador, Roteador)
            else Roteador(identificador)
        )

        if roteador.id in self.roteadores:
            raise ValueError(
                f"O roteador '{roteador.id}' ja existe na rede."
            )

        self.roteadores[roteador.id] = roteador
        self.adjacencia[roteador.id] = {}

        return roteador

    def remover_roteador(self, identificador: str) -> None:
        """Remove um roteador e todos os enlaces ligados a ele."""

        self._validar_roteador(identificador)

        for vizinho_id in list(self.adjacencia[identificador]):
            del self.adjacencia[vizinho_id][identificador]

        del self.adjacencia[identificador]
        del self.roteadores[identificador]

    def adicionar_enlace(
        self, origem: str, destino: str, custo: int
    ) -> Enlace:
        """Cria um enlace bidirecional entre dois roteadores existentes."""

        self._validar_roteador(origem)
        self._validar_roteador(destino)

        if origem == destino:
            raise ValueError(
                "Um roteador nao pode estar conectado a si mesmo."
            )

        if destino in self.adjacencia[origem]:
            raise ValueError(
                f"Ja existe um enlace entre '{origem}' e '{destino}'."
            )

        enlace = Enlace(
            origem=origem,
            destino=destino,
            custo=custo
        )

        self.adjacencia[origem][destino] = enlace
        self.adjacencia[destino][origem] = enlace

        return enlace

    def remover_enlace(self, origem: str, destino: str) -> None:
        """Remove o enlace entre dois roteadores."""

        self._validar_roteador(origem)
        self._validar_roteador(destino)

        if destino not in self.adjacencia[origem]:
            raise ValueError(
                f"Nao existe enlace entre '{origem}' e '{destino}'."
            )

        del self.adjacencia[origem][destino]
        del self.adjacencia[destino][origem]

    def alterar_custo(
        self, origem: str, destino: str, novo_custo: int
    ) -> None:
        """Altera o custo de um enlace existente."""

        enlace = self._obter_enlace(origem, destino)

        if (
            not isinstance(novo_custo, int)
            or isinstance(novo_custo, bool)
            or novo_custo <= 0
        ):
            raise ValueError(
                "O custo deve ser um numero inteiro positivo."
            )

        enlace.custo = novo_custo

    def ativar_enlace(self, origem: str, destino: str) -> None:
        """Ativa um enlace existente."""

        self._obter_enlace(origem, destino).ativo = True

    def desativar_enlace(self, origem: str, destino: str) -> None:
        """Desativa um enlace sem remove-lo da topologia."""

        self._obter_enlace(origem, destino).ativo = False

    def vizinhos(
        self, identificador: str, incluir_inativos: bool = False
    ) -> list[tuple[str, int]]:
        """Retorna os vizinhos e seus custos."""

        self._validar_roteador(identificador)

        resultado = []

        for vizinho_id, enlace in self.adjacencia[identificador].items():

            if enlace.ativo or incluir_inativos:
                resultado.append((vizinho_id, enlace.custo))

        return sorted(resultado)

    def obter_enlace(self, origem: str, destino: str) -> Enlace:
        """Retorna o objeto Enlace que conecta dois roteadores."""

        return self._obter_enlace(origem, destino)

    def enlaces_ativos(self) -> list[Enlace]:
        """Retorna cada enlace ativo apenas uma vez."""

        enlaces = []

        for origem, vizinhos in self.adjacencia.items():

            for destino, enlace in vizinhos.items():

                if origem < destino and enlace.ativo:
                    enlaces.append(enlace)

        return sorted(
            enlaces,
            key=lambda e: (e.origem, e.destino)
        )

    def _validar_roteador(self, identificador: str) -> None:
        """Verifica se o roteador existe na rede."""

        if identificador not in self.roteadores:
            raise ValueError(
                f"O roteador '{identificador}' nao existe na rede."
            )

    def _obter_enlace(self, origem: str, destino: str) -> Enlace:
        """Localiza um enlace entre dois roteadores."""

        self._validar_roteador(origem)
        self._validar_roteador(destino)

        enlace = self.adjacencia[origem].get(destino)

        if enlace is None:
            raise ValueError(
                f"Nao existe enlace entre '{origem}' e '{destino}'."
            )

        return enlace

    def __str__(self) -> str:
        """Retorna uma representacao textual da topologia."""

        linhas = ["Topologia da rede:"]

        for identificador in sorted(self.roteadores):

            vizinhos = self.vizinhos(
                identificador,
                incluir_inativos=True
            )

            if not vizinhos:
                linhas.append(f"{identificador}: sem enlaces")
                continue

            detalhes = []

            for vizinho, custo in vizinhos:

                estado = self.adjacencia[identificador][vizinho].ativo

                situacao = "ativo" if estado else "inativo"

                detalhes.append(
                    f"{vizinho} (custo={custo}, {situacao})"
                )

            linhas.append(
                f"{identificador}: " + ", ".join(detalhes)
            )

        return "\n".join(linhas)


def topologia_exemplo() -> Rede:
    """Cria uma rede de exemplo para OSPF e comparacao com RIP."""

    rede = Rede()

    # Cadastro dos roteadores
    for identificador in ("R1", "R2", "R3", "R4", "R5", "R6"):
        rede.adicionar_roteador(identificador)

    # Cadastro dos enlaces e seus respectivos custos
    enlaces = [
        ("R1", "R2", 2),
        ("R2", "R4", 2),
        ("R1", "R3", 1),
        ("R3", "R5", 1),
        ("R5", "R4", 1),
        ("R4", "R6", 2),
        ("R5", "R6", 8),
    ]

    for origem, destino, custo in enlaces:
        rede.adicionar_enlace(origem, destino, custo)

    return rede

