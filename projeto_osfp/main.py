
from topologia import topologia_exemplo
from lsdb import LSDB


def main():

    # 1. Criação da topologia da rede
    rede = topologia_exemplo()

    print("=" * 50)
    print("SIMULADOR OSPF")
    print("=" * 50)

    print("\n[1] TOPOLOGIA DA REDE")
    print(rede)

    # 2. Inicialização da LSDB
    # Cada roteador terá sua própria base de estados dos enlaces.
    lsdb = LSDB(rede)

    # 3. Geração e divulgação dos LSAs
    # Os roteadores anunciam seus enlaces e os demais recebem
    # essas informações por meio do processo de flooding.
    print("\n[2] DIVULGAÇÃO DOS LSAs")

    lsdb.atualizar()

    for evento in lsdb.flooding.log:
        print(evento)

    # 4. Verificação da sincronização das LSDBs
    print("\n[3] SINCRONIZAÇÃO DAS LSDBs")

    if lsdb.sincronizadas():
        print("Todas as LSDBs estão sincronizadas.")
    else:
        print("As LSDBs não estão sincronizadas.")

    # 5. Cálculo das rotas utilizando Dijkstra
    print("\n[4] CÁLCULO DAS ROTAS")

    for roteador in sorted(rede.roteadores):

        print(f"\nTabela de roteamento de {roteador}")
        print("-" * 50)

        rotas = lsdb.calcular_rotas(roteador)

        print(
            f"{'Destino':<12}"
            f"{'Custo':<12}"
            f"{'Próximo salto':<16}"
            f"Caminho"
        )

        for destino, rota in rotas.items():

            custo = rota["custo"]
            proximo_salto = rota["proximo_salto"]

            caminho = (
                " -> ".join(rota["caminho"])
                if rota["caminho"]
                else "Inalcançável"
            )

            print(
                f"{destino:<12}"
                f"{custo:<12}"
                f"{str(proximo_salto):<16}"
                f"{caminho}"
            )


if __name__ == "__main__":
    main()
