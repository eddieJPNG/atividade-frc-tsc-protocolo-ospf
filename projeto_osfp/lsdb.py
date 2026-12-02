"""Base de estados dos enlaces do simulador OSPF."""
from copy import deepcopy
from lsa import Flooding
from dijkstra import dijkstra

class LSDB:
    def __init__(self, rede):
        self.rede = rede
        self.bases = {r: {} for r in rede.roteadores}
        self.flooding = Flooding(rede)

    def instalar(self, destino, lsa):
        base = self.bases[destino]
        anterior = base.get(lsa.roteador_id)
        if anterior is not None and lsa.sequencia <= anterior.sequencia:
            return False
        base[lsa.roteador_id] = deepcopy(lsa)
        return True

    def atualizar(self):
        # Nova rodada completa: evita anúncios obsoletos após uma partição.
        self.bases = {r: {} for r in self.rede.roteadores}
        self.flooding.recebidos.clear()
        self.flooding.divulgar_todos(self.instalar)

    def grafo(self, roteador):
        base = self.bases[roteador]
        # Destinos sem anúncios permanecem sem enlaces conhecidos.
        grafo = {r: {} for r in self.bases}
        for origem, lsa in base.items():
            grafo[origem] = {v: custo for v, custo in lsa.vizinhos if v in base}
        return grafo

    def sincronizadas(self):
        bases = list(self.bases.values())
        return not bases or all(base == bases[0] for base in bases)

    def calcular_rotas(self, origem):
        grafo = self.grafo(origem)

        distancias, predecessores = dijkstra(
            grafo,
            origem
        )

        rotas = {}

        for destino in grafo:
            if distancias[destino] == float("inf"):
                rotas[destino] = {
                    "custo": float("inf"),
                    "proximo_salto": None,
                    "caminho": []
                }
                continue

            caminho = []
            atual = destino

            while atual is not None:
                caminho.append(atual)
                atual = predecessores[atual]

            caminho.reverse()

            rotas[destino] = {
                "custo": distancias[destino],
                "proximo_salto": (
                    caminho[1] if len(caminho) > 1 else None
                ),
                "caminho": caminho
            }

        return rotas


def montar_lsdb(rede, origem=None):
    """Retorna o grafo anunciado, no formato esperado por Dijkstra."""
    banco = LSDB(rede)
    banco.atualizar()
    if origem is None:
        if not banco.bases:
            return {}
        if not banco.sincronizadas():
            raise ValueError('Rede não sincronizada: informe o roteador de origem.')
        origem = next(iter(banco.bases))
    return banco.grafo(origem)
