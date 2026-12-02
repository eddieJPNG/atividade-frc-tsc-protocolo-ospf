"""Geracao e divulgacao de LSAs no simulador OSPF."""
from collections import deque
from dataclasses import dataclass


@dataclass
class LSA:
    roteador_id: str
    sequencia: int
    idade: int
    vizinhos: list[tuple[str, int]]


class Flooding:
    def __init__(self, rede):
        self.rede = rede
        self.sequencias = {}
        self.recebidos = {}
        self.log = []

    def gerar_lsa(self, roteador_id):
        vizinhos = self.rede.vizinhos(roteador_id)
        sequencia = self.sequencias.get(roteador_id, 0) + 1
        self.sequencias[roteador_id] = sequencia
        return LSA(roteador_id, sequencia, 0, vizinhos)

    def divulgar(self, lsa, instalar=None):
        """Divulga um LSA. instalar(destino, lsa) integra a futura LSDB."""
        self.rede.vizinhos(lsa.roteador_id)
        fila = deque([(None, lsa.roteador_id)])
        aceitos = []
        while fila:
            origem, destino = fila.popleft()
            historico = self.recebidos.setdefault(destino, {})
            anterior = historico.get(lsa.roteador_id, 0)
            if lsa.sequencia <= anterior:
                self.log.append(f'{destino}: descartou LSA de {lsa.roteador_id} seq={lsa.sequencia} (duplicado ou antigo)')
                continue
            if instalar is not None:
                instalar(destino, lsa)
            historico[lsa.roteador_id] = lsa.sequencia
            aceitos.append(destino)
            self.log.append(f'{destino}: aceitou LSA de {lsa.roteador_id} seq={lsa.sequencia}')
            for vizinho, _ in self.rede.vizinhos(destino):
                if vizinho != origem:
                    self.log.append(f'{destino} -> {vizinho}: LSA de {lsa.roteador_id} seq={lsa.sequencia}')
                    fila.append((destino, vizinho))
        return aceitos

    def divulgar_todos(self, instalar=None):
        for roteador_id in sorted(self.rede.roteadores):
            self.divulgar(self.gerar_lsa(roteador_id), instalar)
