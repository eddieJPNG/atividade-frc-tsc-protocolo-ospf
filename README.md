# Simulador de Protocolo OSPF

[![Python](https://img.shields.io/badge/Python-3.14+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/testes-83%20passando-brightgreen.svg)](#testes)
[![Code style: stdlib](https://img.shields.io/badge/dependências-stdlib%20apenas-ff7a45)](#requisitos)

Simulador didático do protocolo **OSPF** (*Open Shortest Path First*) implementado em Python puro, sem dependências externas. O projeto modela o ciclo completo do protocolo — desde a topologia da rede e a geração de *Link-State Advertisements* (LSAs), passando pela propagação por *flooding* e pela sincronização das bases de dados de enlaces (LSDBs), até o cálculo de rotas com o algoritmo de Dijkstra e a atualização dinâmica das tabelas de roteamento diante de falhas e alterações de custo.

> **Disciplina:** FRC/TSC — Fundamentos de Redes de Computadores / Teoria e Sistemas de Comunicação
> **Linguagem:** Python 3.14 · **Licença:** MIT

---

## Sumário

- [Autores](#autores)
- [Visão geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Topologia de exemplo](#topologia-de-exemplo)
- [Requisitos](#requisitos)
- [Instalação e execução](#instalação-e-execução)
- [Testes](#testes)
- [Estrutura do projeto](#estrutura-do-projeto)
- [API principal](#api-principal)
- [Licença](#licença)

---

## Autores

| # | Autor |
|---|-------|
| 1 | **Edson Rocha da Silva** |
| 2 | **Matheus Soares Diniz Couto** |
| 3 | **David de Carvalho Santos** |
| 4 | **Marcos Samuel Cornelio Barros** |
| 5 | **Bruno Vinicius dos Reis Souza** |

Desenvolvido em conjunto na disciplina FRC/TSC, com divisão de responsabilidades entre as camadas do simulador (topologia, LSA/flooding, LSDB, cálculo de rotas, tabela de roteamento e simulação dinâmica).

---

## Visão geral

O OSPF é um protocolo de roteamento *link-state* em que cada roteador:

1. **Descobre seus vizinhos** e o custo de cada enlace;
2. **Gera LSAs** descrevendo esses enlaces e os propaga por *flooding* para toda a rede;
3. **Sincroniza sua LSDB** — após o flooding, todos os roteadores compartilham a mesma visão do grafo;
4. **Executa Dijkstra** sobre a LSDB para derivar a árvore de caminhos mínimos;
5. **Instala as rotas** na tabela de roteamento e reage a eventos (falha, recuperação, mudança de custo).

Este simulador implementa todas essas etapas de forma determinística e testável, com log detalhado de cada evento.

### Funcionalidades

- ✅ Modelagem de rede como grafo ponderado não direcionado com validação rigorosa de dados
- ✅ Geração, numeração sequencial e divulgação de LSAs via *flooding* (BFS), com descarte de duplicados/obsoletos
- ✅ LSDBs independentes por roteador, com verificação de sincronização e detecção de partições
- ✅ Cálculo de rotas com Dijkstra (fila de prioridade) e reconstrução de caminhos completos
- ✅ Tabelas de roteamento formatadas com próximo salto, custo acumulado e caminho; destinos inalcançáveis marcados como `∞`
- ✅ Simulação dinâmica: falha/recuperação de enlaces e alteração de custo, com recálculo automático pós-evento
- ✅ 83 testes unitários cobrindo todas as camadas

---

## Arquitetura

O sistema é organizado em um pipeline de cinco camadas, cada uma responsável por uma etapa do protocolo:

```
┌─────────────┐    ┌─────────┐    ┌─────────┐    ┌──────────┐    ┌──────────────┐
│ topologia.py│───▶│ lsa.py  │───▶│ lsdb.py │───▶│dijkstra.py│──▶│roteamento.py │
│  Rede,      │    │  LSA,   │    │  LSDB,  │    │  menor   │    │  gerar/      │
│  Enlace,    │    │Flooding │    │  grafo  │    │  caminho │    │  exibir      │
│  Roteador   │    │         │    │         │    │          │    │  tabela      │
└─────────────┘    └─────────┘    └─────────┘    └──────────┘    └──────────────┘
                                                              │
                                              ┌───────────────┴───────────────┐
                                              │         simulacao.py          │
                                              │  eventos dinâmicos + recálculo│
                                              └───────────────────────────────┘
```

| Camada | Módulo | Responsabilidade |
|--------|--------|------------------|
| 1 — Topologia | `topologia.py` | Modela roteadores e enlaces (grafo de adjacência), com ativação/desativação e alteração de custo |
| 2 — Divulgação | `lsa.py` | Gera LSAs e os propaga por flooding, descartando mensagens antigas por número de sequência |
| 3 — Base de dados | `lsdb.py` | Mantém uma LSDB por roteador, monta o grafo observado e orquestra o cálculo de rotas |
| 4 — Cálculo | `dijkstra.py` | Algoritmo de Dijkstra com fila de prioridade (heap) |
| 5 — Roteamento | `roteamento.py` | Converte as rotas em tabela e exibe no terminal |
| 6 — Simulação | `simulacao.py` | Aplica eventos dinâmicos e recalcula todas as tabelas |

---

## Topologia de exemplo

```
        R1 ──(2)── R2 ──(2)── R4 ──(2)── R6
         │                   ╱            ╱
        (1)                (1)          (8)
         │                 ╱            ╱
         ▼               ▼            ▲
        R3 ──(1)── R5 ────┘────────────
```

| Enlace | Custo |
|--------|-------|
| R1–R2 | 2 |
| R1–R3 | 1 |
| R2–R4 | 2 |
| R3–R5 | 1 |
| R4–R5 | 1 |
| R4–R6 | 2 |
| R5–R6 | 8 |

**Rota canônica R1 → R6:** `R1 → R3 → R5 → R4 → R6` (custo **5**), vencendo o caminho por R2 (custo 6). Ao falhar o enlace R3–R5 ou elevar o custo de R1–R3 para 10, a rota desvia para `R1 → R2 → R4 → R6` (custo 6) — cenário clássico exercitado nos testes.

---

## Requisitos

- **Python 3.14+** (compatível com versões anteriores que suportem `dataclasses` e type hints em dicionários)
- Nenhuma dependência externa — apenas a biblioteca padrão

---

## Instalação e execução

```bash
# 1. Clone o repositório
git clone https://github.com/<usuario>/atividade-frc-tsc-protocolo-ospf.git
cd atividade-frc-tsc-protocolo-ospf

# 2. (Opcional) crie um ambiente virtual
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

### Demonstração estática

Executa o ciclo completo uma única vez: topologia → flooding de LSAs → verificação de sincronização → tabelas de roteamento.

```bash
cd projeto_osfp
python main.py
```

### Simulação dinâmica

Executa cenário com falha, recuperação e alteração de custo, exibindo o histórico de eventos e as tabelas resultantes.

```bash
cd projeto_osfp
python simulacao.py
```

---

## Testes

A suíte utiliza `unittest` da biblioteca padrão. Execute na **raiz do repositório**:

```bash
python -m unittest discover -s projeto_osfp/testes -t projeto_osfp -v
```

> **83 testes** cobrindo topologia, LSA/flooding, LSDB (incluindo partições), tabelas de roteamento e a simulação dinâmica.

Para rodar apenas um módulo de testes:

```bash
python -m unittest projeto_osfp.testes.teste_simulacao -v
```

---

## Estrutura do projeto

```
.
├── LICENSE
├── README.md
└── projeto_osfp/
    ├── main.py            # Demonstração do ciclo estático
    ├── topologia.py       # Grafo da rede: Roteador, Enlace, Rede
    ├── lsa.py             # LSA e flooding
    ├── lsdb.py            # Base de estados dos enlaces
    ├── dijkstra.py        # Algoritmo de Dijkstra
    ├── roteamento.py      # Geração e exibição das tabelas
    ├── simulacao.py       # Eventos dinâmicos e recálculo
    └── testes/
        ├── teste_topologia.py
        ├── teste_lsa.py
        ├── teste_lsdb.py
        ├── teste_roteamento.py
        └── teste_simulacao.py
```

---

## API principal

```python
from topologia import topologia_exemplo
from lsdb import LSDB
from roteamento import gerar_tabela, exibir_tabela

# --- Ciclo estático ---
rede = topologia_exemplo()          # monta a topologia
lsdb = LSDB(rede)                   # cria as LSDBs
lsdb.atualizar()                    # gera e propaga os LSAs
lsdb.sincronizadas()                # True se todas as LSDBs coincidem
rotas = lsdb.calcular_rotas("R1")   # Dijkstra a partir de R1
tabela = gerar_tabela("R1", rotas)  # lista de tuplas (destino, salto, custo, caminho)
exibir_tabela("R1", tabela)

# --- Simulação dinâmica ---
from simulacao import Simulacao

sim = Simulacao()
sim.linha_da_tabela("R1", "R6")     # ('R6', 'R3', 5, 'R1 -> R3 -> R5 -> R4 -> R6')
sim.falhar_enlace("R3", "R5")       # falha + recálculo automático
sim.recuperar_enlace("R3", "R5")    # recuperação + recálculo
sim.alterar_custo("R1", "R3", 10)   # novo custo + recálculo
sim.tabela_reflete(                 # verifica se a tabela reflete o evento
    "R1", "R6", proximo_salto="R2", custo=6
)
sim.exibir_tabelas()
sim.exibir_log()
```

### Formato de uma linha de tabela

```python
(destino, proximo_salto, custo, caminho)
# Ex.: ("R6", "R3", 5, "R1 -> R3 -> R5 -> R4 -> R6")
# Inalcançável: ("R6", "Inalcançável", "∞", "-")
```

---

## Licença

Distribuído sob a licença [MIT](LICENSE).

Copyright (c) 2026 **Edson Rocha da Silva** e colaboradores.

---

*Projeto acadêmico da disciplina FRC/TSC — simulador de protocolo OSPF.*
