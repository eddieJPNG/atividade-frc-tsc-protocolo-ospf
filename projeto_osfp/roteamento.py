"""Tabela de roteamento do simulador OSPF.

Recebe as rotas calculadas por LSDB.calcular_rotas(roteador), organiza
destino, próximo salto, custo acumulado e caminho, e exibe a tabela
no terminal.

Formato esperado de `rotas` (devolvido por LSDB.calcular_rotas):
    {
        "R2": {"custo": 2, "proximo_salto": "R2", "caminho": ["R1", "R2"]},
        "R6": {"custo": inf, "proximo_salto": None, "caminho": []},
    }
"""

INALCANCAVEL = "Inalcançável"
INFINITO = "∞"


def _alcancavel(rota):
    """Uma rota é alcançável se tem caminho e custo finito."""
    custo = rota.get("custo")
    return (
        bool(rota.get("caminho"))
        and custo is not None
        and custo != float("inf")
    )


def gerar_tabela(origem, rotas):
    """Monta a tabela de roteamento de `origem`.

    Retorna uma lista de tuplas (destino, proximo_salto, custo, caminho),
    ordenada pelo nome do destino. A própria origem não aparece.
    Destinos sem caminho aparecem como ("X", "Inalcançável", "∞", "-").
    """
    tabela = []

    for destino in sorted(rotas):
        if destino == origem:
            continue

        rota = rotas[destino]

        if _alcancavel(rota):
            tabela.append(
                (
                    destino,
                    rota["proximo_salto"],
                    rota["custo"],
                    " -> ".join(rota["caminho"]),
                )
            )
        else:
            tabela.append((destino, INALCANCAVEL, INFINITO, "-"))

    return tabela


def exibir_tabela(origem, tabela):
    """Imprime a tabela de roteamento no terminal, com colunas alinhadas."""
    cabecalho = ("Destino", "Próximo salto", "Custo", "Caminho")

    larguras = [len(c) for c in cabecalho]
    for linha in tabela:
        for i, valor in enumerate(linha):
            larguras[i] = max(larguras[i], len(str(valor)))

    print(f"\nTabela de roteamento do roteador {origem}")
    print(" | ".join(c.ljust(larguras[i]) for i, c in enumerate(cabecalho)))
    print("-+-".join("-" * l for l in larguras))

    if not tabela:
        print("(nenhum destino)")
        return

    for destino, proximo, custo, caminho in tabela:
        print(
            f"{str(destino).ljust(larguras[0])} | "
            f"{str(proximo).ljust(larguras[1])} | "
            f"{str(custo).rjust(larguras[2])} | "
            f"{caminho}"
        )


def exibir_todas_as_tabelas(roteadores, lsdb):
    """Exibe a tabela de todos os roteadores (útil na demonstração)."""
    for origem in sorted(roteadores):
        rotas = lsdb.calcular_rotas(origem)
        exibir_tabela(origem, gerar_tabela(origem, rotas))