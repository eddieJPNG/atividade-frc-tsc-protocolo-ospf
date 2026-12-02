
import heapq


def dijkstra(grafo, origem):

    # 1. Validação da origem
    # Verifica se o roteador de origem existe no grafo.
    # Caso contrário, não é possível iniciar o cálculo das rotas.
    if origem not in grafo:
        raise ValueError(f"Roteador {origem} não encontrado.")

    # 2. Inicialização das estruturas de dados

    # Armazena o menor custo conhecido para chegar a cada roteador.
    # Inicialmente, todos recebem infinito, pois ainda não conhecemos
    # nenhum caminho até eles.
    distancias = {
        roteador: float("inf") for roteador in grafo
    }

    # Armazena o roteador predecessor de cada destino.
    # O predecessor é o roteador imediatamente anterior no caminho mínimo.
    # Inicialmente, todos recebem None porque nenhum caminho foi descoberto.
    predecessores = {
        roteador: None for roteador in grafo
    }

    # A distância da origem até ela mesma é sempre zero.
    distancias[origem] = 0

    # 3. Inicialização da fila de prioridade

    # A fila armazena pares (distância, roteador).
    # A heapq organiza os elementos para que o de menor distância
    # seja sempre removido primeiro.
    fila = [(0, origem)]

    # 4. Exploração dos caminhos

    # Continua enquanto existirem roteadores para explorar na fila.
    while fila:

        # Remove o roteador que possui a menor distância acumulada.
        distancia_atual, atual = heapq.heappop(fila)

        # Verifica se a distância removida ainda é válida.
        # Se for maior que a distância já registrada, significa que
        # encontramos um caminho melhor anteriormente.
        # Nesse caso, ignoramos essa entrada.
        if distancia_atual > distancias[atual]:
            continue

        # Percorre todos os vizinhos do roteador atual
        # e obtém o custo de cada enlace.
        for vizinho, custo in grafo[atual].items():

            # Calcula o custo para alcançar o vizinho passando
            # pelo roteador atual.
            nova_distancia = distancia_atual + custo

            # 5. Relaxamento do enlace

            # Verifica se o caminho encontrado é melhor que o
            # menor caminho conhecido até o vizinho.
            if nova_distancia < distancias[vizinho]:

                # Atualiza o menor custo conhecido.
                distancias[vizinho] = nova_distancia

                # Registra o roteador atual como predecessor
                # do vizinho no caminho mínimo.
                predecessores[vizinho] = atual

                # Insere o vizinho na fila para que seus próprios
                # enlaces também sejam explorados posteriormente.
                heapq.heappush(
                    fila,
                    (nova_distancia, vizinho)
                )

    # 6. Retorno dos resultados

    # Retorna os custos mínimos e os predecessores.
    # Com essas informações, podemos reconstruir os caminhos
    # mínimos entre a origem e os demais roteadores.
    return distancias, predecessores
