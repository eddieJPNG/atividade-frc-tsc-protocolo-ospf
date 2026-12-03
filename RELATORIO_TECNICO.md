# Relatório Técnico — Simulador do Protocolo OSPF em Python

## 1. Capa

| Campo | Conteúdo |
|-------|----------|
| Título | Simulador do Protocolo OSPF em Python |
| Disciplina | FRC/TSC — Fundamentos de Redes de Computadores / Teoria e Sistemas de Comunicação |
| Linguagem | Python (execução e testes verificados em Python 3.14.8; o README declara Python 3.14+) |
| Dependências | Nenhuma externa — somente a biblioteca padrão (`dataclasses`, `collections`, `copy`, `heapq`, `unittest`) |
| Licença | MIT — Copyright (c) 2026 Edson Rocha da silva (arquivo `LICENSE`) |
| Repositório | `atividade-frc-tsc-protocolo-ospf` |

**Autores** (lista extraída do `README.md`):

| # | Autor |
|---|-------|
| 1 | Edson Rocha da Silva |
| 2 | Matheus Soares Diniz Couto |
| 3 | David de Carvalho Santos |
| 4 | Marcos Samuel Cornelio Barros |
| 5 | Bruno Vinicius dos Reis Souza |

Observação: o arquivo `LICENSE` registra o copyright apenas em nome de Edson Rocha da silva; a lista completa de cinco autores consta do `README.md`.

---

## 2. Resumo

Este relatório apresenta um simulador didático do protocolo OSPF escrito em Python puro, sem dependências externas. O código reproduz o ciclo de um protocolo de roteamento *link-state*: modela a topologia como grafo ponderado, gera e divulga LSAs por *flooding* com numeração de sequência, mantém uma LSDB independente por roteador, calcula caminhos mínimos com Dijkstra (fila de prioridade da biblioteca padrão), monta e exibe as tabelas de roteamento e reage a eventos dinâmicos — falha, recuperação e alteração de custo — com recálculo completo pós-evento. O projeto contém 6 módulos de biblioteca mais um script de demonstração, com 83 execuções de testes aprovadas (71 casos distintos) em Python 3.14.8. Na topologia de exemplo, a rota R1→R3→R5→R4→R6 (custo 5) desvia para R1→R2→R4→R6 (custo 6) quando o enlace R3–R5 falha.

*(Resumo com 127 palavras.)*

---

## 3. Introdução

O OSPF (*Open Shortest Path First*) é um protocolo de roteamento *link-state* usado em redes de área única e múltiplas áreas. Diferentemente dos protocolos de vetor de distância, que compartilham apenas a métrica acumulada com os vizinhos, cada roteador OSPF constrói uma visão completa da topologia: todos os roteadores geram anúncios de estado de enlace (*Link-State Advertisements*, LSAs) descrevendo seus enlaces e custos, e esses anúncios são propagados por *flooding* até que todos os roteadores da área possuam uma cópia idêntica da base de dados de enlaces (LSDB). Sobre essa base, cada roteador executa localmente o algoritmo de Dijkstra para calcular a árvore de caminhos mínimos com si mesmo como raiz e instala as rotas na tabela de roteamento.

Simular o protocolo é interessante porque isola a lógica do roteamento do hardware e do tempo real: em um programa, o *flooding*, a sincronização das LSDBs e o recálculo de rotas acontecem de forma determinística, instantânea e verificável por testes automatizados, sem a necessidade de roteadores físicos, topologias reais ou espera por temporizadores. Para a disciplina FRC/TSC, isso permite observar diretamente o efeito de uma falha de enlace ou de uma mudança de custo sobre as tabelas de roteamento de todos os roteadores, comparando o antes e o depois de cada evento. O projeto descrito neste relatório implementa exatamente esse ciclo, do modelo da topologia até a simulação dinâmica.

---

## 4. Fundamentação teórica

**Estado de enlace (*link-state*).** Cada roteador conhece não apenas o custo do próximo salto, mas o estado de todos os enlaces da rede. Essa visão global é o que permite calcular rotas ótimas de forma independente em cada nó — em contraste com os protocolos de vetor de distância (como o RIP), que trocam com os vizinhos apenas métricas acumuladas e dependem da contagem de saltos.

**LSA (*Link-State Advertisement*).** Unidade de informação do estado de enlace: identifica o roteador que a originou e lista seus vizinhos com o custo de cada enlace. No simulador, um LSA é uma estrutura com quatro campos: `roteador_id`, `sequencia`, `idade` e `vizinhos` (lista de pares vizinho–custo).

**Numeração de sequência.** Cada novo LSA de um roteador recebe um número de sequência crescente. O destinatário compara a sequência recebida com a última que já conhecia: se a sequência for menor ou igual, a mensagem é um duplicado ou está obsoleta e é descartada. É assim que se evita aceitar estado antigo após uma mudança de topologia.

**Flooding.** Cada LSA aceito é reencaminhado a todos os vizinhos, exceto ao remetente imediato, até alcançar toda a rede. A entrega redundante é normal: os ciclos do grafo fazem com que o mesmo LSA chegue mais de uma vez por caminhos diferentes, e o descarte por número de sequência elimina as repetições.

**LSDB (*Link-State Database*).** Repositório com os LSAs aceitos. Quando todos os roteadores de uma área terminam o *flooding*, suas LSDBs são idênticas — é a condição de sincronização verificada pelo simulador (`LSDB.sincronizadas()`). A partir da LSDB, cada roteador monta o grafo que observa da rede.

**Dijkstra (SPF).** Algoritmo de caminho mínimo para grafos ponderados com custos não negativos: explora primeiro o nó com menor custo acumulado, relaxando os enlaces dos vizinhos. No simulador, a fila de prioridade é a `heapq` da biblioteca padrão. O resultado são duas estruturas — distâncias mínimas e roteadores predecessores — das quais se reconstrói o caminho completo de cada destino.

**Tabela de roteamento.** Derivada da execução do SPF: para cada destino, o primeiro salto do caminho mínimo (*próximo salto*), o custo acumulado e o caminho completo. Destinos sem caminho finito ficam marcados como inalcançáveis. Após qualquer mudança de topologia, o ciclo LSA → *flooding* → LSDB → Dijkstra → tabela se repete até que as tabelas reflitam o novo estado da rede.

---

## 5. Arquitetura do simulador

O código de produção (fora de `testes/`) é composto por **7 arquivos `.py`**: **6 módulos** que formam o pipeline do protocolo — um dos quais, `simulacao.py`, orquestra o ciclo completo com eventos dinâmicos — e **1 script de demonstração** (`main.py`). Há ainda 6 arquivos de teste em `testes/` (pacote com `__init__.py`).

| # | Módulo | Responsabilidade no pipeline |
|---|--------|------------------------------|
| 1 | `topologia.py` | Modela a rede como grafo ponderado não direcionado: `Roteador`, `Enlace` e `Rede` (lista de adjacência), com validação, ativação/desativação e alteração de custo |
| 2 | `lsa.py` | Gera o LSA de cada roteador e o divulga por *flooding* em BFS, com numeração de sequência e descarte de duplicados/obsoletos |
| 3 | `lsdb.py` | Mantém uma LSDB por roteador, instala os LSAs recebidos, monta o grafo observado, verifica sincronização e dispara o cálculo de rotas |
| 4 | `dijkstra.py` | Calcula distâncias mínimas e predecessores com fila de prioridade (`heapq`) |
| 5 | `roteamento.py` | Converte as rotas em linhas de tabela (destino, próximo salto, custo, caminho) e imprime a tabela formatada |
| 6 | `simulacao.py` | Aplica eventos dinâmicos (falha, recuperação, custo) e reexecuta o ciclo completo (`recalcular()`) |
| — | `main.py` | Script de demonstração que executa o ciclo estático uma única vez, imprimindo topologia, *flooding*, sincronização e tabelas |

**Diagrama do pipeline** (responsabilidade de cada camada):

```text
|  topologia.py   |   Rede, Enlace e Roteador (grafo ponderado)
+--------+--------+
         |
         v
|     lsa.py      |   LSA + Flooding (BFS) e numeração de sequência
+--------+--------+
         |
         v
|     lsdb.py     |   LSDB por roteador, grafo() e calcular_rotas()
+--------+--------+
         |
         v
|   dijkstra.py   |   menor caminho com heap binário (heapq)
+--------+--------+
         |
         v
|  roteamento.py  |   gerar_tabela() e exibir_tabela()

orquestradores:   main.py      -> ciclo estático (uma única execução)
                  simulacao.py -> eventos dinâmicos + recálculo completo
```

**Fluxo de dependências (verificado nos `import` do código):**

- `lsdb.py` importa `Flooding` (de `lsa`) e `dijkstra` (de `dijkstra`);
- `simulacao.py` e `main.py` importam `topologia`, `lsdb` e `roteamento`;
- `roteamento.py` e `dijkstra.py` não importam os demais módulos: `roteamento` recebe as rotas como dicionário pronto, e `dijkstra` recebe apenas um grafo — são as peças mais desacopladas do pipeline;
- os imports são "planos" (sem pacote): os módulos se referem uns aos outros como `from lsa import Flooding`. Por isso os scripts funcionam ao serem executados como `python projeto_osfp/main.py`, pois o Python coloca o diretório do script no `sys.path`.

---

## 6. Implementação por módulo

### 6.1 `topologia.py`

**Classes e funções principais**

- `Roteador` (*dataclass*): apenas o campo `id`. O `__post_init__` valida que o identificador é `str` não vazia (espaços em branco são rejeitados), levantando `ValueError`.
- `Enlace` (*dataclass*): `origem`, `destino`, `custo`, `ativo` (padrão `True`). O `__post_init__` rejeita origem/destino vazios, laço próprio (`origem == destino`), custo que não seja inteiro positivo (inclusive `bool` e `float`) e `ativo` não booleano.
- `Rede`: mantém `roteadores: dict[str, Roteador]` e `adjacencia: dict[str, dict[str, Enlace]]`.
- Métodos de `Rede`: `adicionar_roteador`, `remover_roteador` (remove também os enlaces incidentes), `adicionar_enlace`, `remover_enlace`, `alterar_custo`, `ativar_enlace`, `desativar_enlace`, `vizinhos`, `obter_enlace`, `enlaces_ativos`, além dos privados `_validar_roteador` e `_obter_enlace` e o `__str__` de impressão da topologia.
- `topologia_exemplo()`: monta a rede de 6 roteadores e 7 enlaces usada por todo o projeto.

**Decisões de projeto**

1. **Um único objeto `Enlace` compartilhado nos dois sentidos.** As duas entradas da lista de adjacência apontam para o mesmo objeto, então custo e estado são alterados em um único lugar e sempre consistentes (o teste `test_enlace_compartilhado_nos_dois_sentidos` verifica a identidade dos objetos com `assertIs`):

```python
enlace = Enlace(origem=origem, destino=destino, custo=custo)

self.adjacencia[origem][destino] = enlace
self.adjacencia[destino][origem] = enlace
```

2. **`vizinhos()` esconde enlaces inativos por padrão.** É este o mecanismo pelo qual uma falha chega ao protocolo: como os LSAs são construídos a partir de `rede.vizinhos(...)`, um enlace desativado simplesmente deixa de ser anunciado.

```python
for vizinho_id, enlace in self.adjacencia[identificador].items():

    if enlace.ativo or incluir_inativos:
        resultado.append((vizinho_id, enlace.custo))
```

3. **Validação rigorosa em toda a camada**: cada operação levanta `ValueError` com mensagem explicativa (roteador inexistente, enlace duplicado, custo inválido, etc.), o que converte erros de uso em falhas de teste legíveis.
4. **Determinismo**: `vizinhos()` retorna lista ordenada e `enlaces_ativos()` lista cada enlace não direcionado uma única vez usando a condição `origem < destino`, com ordenação final por `(origem, destino)`.

### 6.2 `lsa.py`

**Classes e funções principais**

- `LSA` (*dataclass*): `roteador_id`, `sequencia`, `idade`, `vizinhos`.
- `Flooding`: estado da divulgação — `rede` (referência à topologia), `sequencias` (última sequência gerada por roteador), `recebidos` (histórico por destinatário) e `log` (linhas de auditoria).
- `gerar_lsa(roteador_id)`: cria o LSA com os vizinhos ativos do roteador e incrementa a sequência dele:

```python
def gerar_lsa(self, roteador_id):
    vizinhos = self.rede.vizinhos(roteador_id)
    sequencia = self.sequencias.get(roteador_id, 0) + 1
    self.sequencias[roteador_id] = sequencia
    return LSA(roteador_id, sequencia, 0, vizinhos)
```

- `divulgar(lsa, instalar=None)`: propaga o LSA e devolve a lista de roteadores que o aceitaram. A propagação usa uma fila (`deque`) com `popleft()`, ou seja, **BFS**; a cada destino visitado o histórico é consultado e, se `lsa.sequencia <= anterior`, a mensagem é descartada e registrada no log como *"descartou LSA ... (duplicado ou antigo)"*. Aceitações e reencaminhamentos também são registrados no log.
- `divulgar_todos(instalar=None)`: percorre os roteadores em ordem crescente, gerando e divulgando um LSA por roteador.

**Decisões de projeto**

- **Número de sequência por (destinatário, roteador origem)** é o que permite descartar LSA obsoleto: como `divulgar` guarda em `recebidos[destino][roteador_id]` a última sequência aceita, a redivulgação de um LSA antigo (por exemplo, o de antes de uma falha) nunca sobrescreve o estado mais recente.
- **Prevenção de laço por origem imediata**: o código não reencaminha o LSA de volta para o vizinho de onde ele veio (`if vizinho != origem`); as demais entregas redundantes são filtradas pela checagem de sequência — e aparecem no log como descartes.
- **Números reais da execução**: na topologia de exemplo, `main.py` gera 6 LSAs com `sequencia=1` e imprime 114 linhas de log: 36 aceitações (6 roteadores × 6 LSAs), 54 reencaminhamentos e 24 descartes de duplicados.
- **`idade` sempre 0**: o campo existe na estrutura, mas nenhum código o incrementa (o teste `test_geracao` fixa `lsa.idade == 0`), ou seja, não há envelhecimento/MaxAge.

### 6.3 `lsdb.py`

**Classes e funções principais**

- `LSDB(rede)`: cria `bases = {roteador: {}}` — uma base independente por roteador — e um objeto `Flooding`.
- `instalar(destino, lsa)`: instala o LSA na base do destinatário apenas se a sequência for maior que a já existente, guardando uma cópia (`deepcopy`) para que os roteadores não compartilhem o mesmo objeto:

```python
def instalar(self, destino, lsa):
    base = self.bases[destino]
    anterior = base.get(lsa.roteador_id)
    if anterior is not None and lsa.sequencia <= anterior.sequencia:
        return False
    base[lsa.roteador_id] = deepcopy(lsa)
    return True
```

- `atualizar()`: "nova rodada completa" — zera todas as bases, limpa o histórico de *flooding* e chama `divulgar_todos(self.instalar)`. O comentário no código explica o motivo: evitar anúncios obsoletos após uma partição.
- `grafo(roteador)`: reconstrói o grafo observado pela base daquele roteador, mantendo apenas vizinhos que também possuem LSA instalado (`if v in base`); destinos sem anúncio permanecem sem enlaces conhecidos.
- `sincronizadas()`: compara todas as bases; retorna `True` quando são iguais (ou quando não há nenhuma).
- `calcular_rotas(origem)`: executa `dijkstra(grafo(origem), origem)` e reconstrói o caminho de cada destino percorrendo os predecessores até `None` e invertendo a lista; destino inalcançável recebe `{"custo": float("inf"), "proximo_salto": None, "caminho": []}`.
- `montar_lsdb(rede, origem=None)`: função auxiliar que monta a base, atualiza e devolve o grafo; se nenhuma origem for informada e as bases não estiverem sincronizadas, levanta `ValueError` (*"Rede não sincronizada: informe o roteador de origem."*). É usada apenas pelos testes.

**Decisões de projeto**

- **Uma LSDB por roteador, e não uma global**: permite verificar de verdade a condição de sincronização e detectar partições (quando um enlace cai, alguns roteadores deixam de alcançar os demais e as bases divergem).
- **Profundidade defensiva na descarte**: a checagem de sequência existe tanto no *flooding* (`Flooding.divulgar`) quanto na instalação (`LSDB.instalar`), protegendo a base contra qualquer chamada direta.
- **Recálculo global em vez de incremental**: `atualizar()` reconstrói tudo a cada rodada, o que simplifica o modelo e garante convergência, ao custo de refazer o *flooding* inteiro (limitação discutida na seção 11).

### 6.4 `dijkstra.py`

**Função principal**

- `dijkstra(grafo, origem)` → `(distancias, predecessores)`. Levanta `ValueError` se a origem não existir no grafo. Inicializa `distancias` com `float("inf")` e `predecessores` com `None`, zera a origem e alimenta uma fila de prioridade `heapq` com pares `(distância, roteador)`.

**Decisões de projeto**

1. **Heap binário (`heapq`)**: a extração do menor custo é feita por `heapq.heappop`, não há varredura linear procurando o mínimo.
2. **Remoção "preguiçosa" de entradas obsoletas**: não há conjunto de visitados; entradas antigas são ignoradas pela comparação com a distância já registrada:

```python
distancia_atual, atual = heapq.heappop(fila)

if distancia_atual > distancias[atual]:
    continue
```

3. **Relaxação com `<` estrito**: em caso de empate de custo, o primeiro predecessor que alcançou o mínimo permanece — o que torna a saída determinística.
4. **Retorno em duas estruturas separadas**: distâncias e predecessores permitem a `LSDB.calcular_rotas` reconstruir o caminho completo sem reapresentar a árvore.

### 6.5 `roteamento.py`

**Funções e constantes principais**

- Constantes `INALCANCAVEL = "Inalcançável"` e `INFINITO = "∞"`, usadas nas linhas sem caminho.
- `_alcancavel(rota)`: considera alcançável apenas rotas com caminho não vazio e custo finito (não `None` nem `inf`).
- `gerar_tabela(origem, rotas)`: percorre os destinos em ordem alfabética, **pula a própria origem** e monta tuplas `(destino, proximo_salto, custo, caminho)`; destinos inalcançáveis viram a tupla padrão:

```python
else:
    tabela.append((destino, INALCANCAVEL, INFINITO, "-"))
```

- `exibir_tabela(origem, tabela)`: calcula a largura de cada coluna a partir do conteúdo, imprime cabeçalho, régua (`-+-`) e linhas alinhadas com `ljust`/`rjust`; imprime `(nenhum destino)` se a tabela estiver vazia.
- `exibir_todas_as_tabelas(roteadores, lsdb)`: atalho que percorre todos os roteadores (definido no módulo, mas não usado pelos scripts `main.py`/`simulacao.py`, que fazem o próprio laço).

**Decisões de projeto**

- A tabela é um **dado puro** (lista de tuplas), separada da impressão: é isso que torna as tabelas assertáveis nos testes (`assertIn(("R6", "R3", 5, "R1 -> R3 -> R5 -> R4 -> R6"), tabela)`).
- O próximo salto é derivado do próprio caminho (`caminho[1]` é definido em `LSDB.calcular_rotas`), e o teste `test_proximo_salto_e_primeiro_do_caminho` confere essa coerência para todas as linhas.

### 6.6 `simulacao.py`

**Classe `Simulacao`**

- `__init__(rede=None)`: usa `topologia_exemplo()` se nenhuma rede for passada (os testes constroem redes próprias, como a topologia A–B–C); cria a `LSDB` e os atributos `tabelas`, `log` e `recalculos`, e já executa um `recalcular()` inicial — por isso `sim.recalculos == 1` logo após a construção.
- `falhar_enlace(origem, destino)`: **desativa** o enlace (`Rede.desativar_enlace`) em vez de removê-lo — a topologia mantém a estrutura, apenas o enlace deixa de ser anunciado — e recalcula. Se o enlace já estiver inativo, registra no log e retorna sem recalcular (idempotência).
- `recuperar_enlace(origem, destino)`: reativa o enlace e recalcula; também é idempotente se já estiver ativo.
- `alterar_custo(origem, destino, novo_custo)`: delega a validação para `Rede.alterar_custo` (valor inválido levanta `ValueError`), registra o custo anterior e o novo e recalcula.
- `recalcular()`: o coração da camada — aciona o ciclo completo:

```python
def recalcular(self):
    self.lsdb.atualizar()          # LSA -> flooding -> LSDBs
    self.tabelas = {
        roteador: gerar_tabela(
            roteador, self.lsdb.calcular_rotas(roteador))
        for roteador in sorted(self.rede.roteadores)
    }
    self.recalculos += 1
```

- `linha_da_tabela(origem, destino)`: devolve a tupla `(destino, proximo_salto, custo, caminho)` ou `None`; levanta `ValueError` se o roteador não tiver tabela.
- `tabela_reflete(origem, destino, proximo_salto=None, custo=None, caminho=None)`: compara **apenas os campos informados** e devolve `True`/`False` — é a primitiva usada pelos testes para verificar que a tabela reflete o evento aplicado.
- `exibir_tabelas()`, `exibir_log()` e `_registrar(mensagem)`: visualização e auditoria.
- Bloco `__main__`: cenário de demonstração em 7 etapas (estado inicial, falha, recuperação, mudança de custo, restauro do custo, histórico e tabelas finais).

**Decisões de projeto**

- **Evento = mudança de estado + recálculo imediato**: não há fila de eventos nem tempo simulado; cada evento dispara uma rodada completa e determinística do protocolo.
- **Contador e log como contrato observável**: `recalculos` e `log` permitem aos testes afirmar que houve exatamente um novo recálculo (e nenhum, em evento repetido).

### 6.7 `main.py`

Script de demonstração do ciclo estático, com quatro blocos impressos: `[1] TOPOLOGIA DA REDE` (imprime `rede` via `__str__`), `[2] DIVULGAÇÃO DOS LSAs` (`lsdb.atualizar()` e impressão de `lsdb.flooding.log`), `[3] SINCRONIZAÇÃO DAS LSDBs` (`lsdb.sincronizadas()`) e `[4] CÁLCULO DAS ROTAS`:

```python
for roteador in sorted(rede.roteadores):
    rotas = lsdb.calcular_rotas(roteador)
    tabela = gerar_tabela(roteador, rotas)
    exibir_tabela(roteador, tabela)
```

---

## 7. Topologia de exemplo

A topologia é definida em `topologia_exemplo()` (`topologia.py`) e é a mesma para `main.py`, `simulacao.py` e a maior parte dos testes: **6 roteadores e 7 enlaces** (confirmado pelo teste `test_quantidade_de_enlaces`).

**Enlaces e custos (dados do código):**

| Enlace | Custo |
|--------|-------|
| R1–R2 | 2 |
| R1–R3 | 1 |
| R2–R4 | 2 |
| R3–R5 | 1 |
| R4–R5 | 1 |
| R4–R6 | 2 |
| R5–R6 | 8 |

**Diagrama reconstruído a partir dos dados acima:**

```text
             (2)         (2)         (2)
        R1 -------- R2 -------- R4 -------- R6
        |                       |           |
        | (1)                   | (1)   (8) |
        |                       |           |
        R3 -------------------- R5 ---------+
                   (1)
```

**Impressão real da topologia** (saída de `python projeto_osfp/main.py`):

```text
Topologia da rede:
R1: R2 (custo=2, ativo), R3 (custo=1, ativo)
R2: R1 (custo=2, ativo), R4 (custo=2, ativo)
R3: R1 (custo=1, ativo), R5 (custo=1, ativo)
R4: R2 (custo=2, ativo), R5 (custo=1, ativo), R6 (custo=2, ativo)
R5: R3 (custo=1, ativo), R4 (custo=1, ativo), R6 (custo=8, ativo)
R6: R4 (custo=2, ativo), R5 (custo=8, ativo)
```

**Rota canônica R1 → R6 (calculada de verdade pelo Dijkstra):**

`R1 → R3 → R5 → R4 → R6`, com custo `1 + 1 + 1 + 2 = 5`, vencendo o caminho concorrente `R1 → R2 → R4 → R6`, de custo `2 + 2 + 2 = 6`. A tabela real do roteador R1, saída do `main.py`, mostra a rota e todos os demais destinos:

```text
Tabela de roteamento do roteador R1
Destino | Próximo salto | Custo | Caminho
--------+---------------+-------+---------------------------
R2      | R2            |     2 | R1 -> R2
R3      | R3            |     1 | R1 -> R3
R4      | R3            |     3 | R1 -> R3 -> R5 -> R4
R5      | R3            |     2 | R1 -> R3 -> R5
R6      | R3            |     5 | R1 -> R3 -> R5 -> R4 -> R6
```

Note-se que R4 é alcançado por R3 (custo 3) e não por R2 (custo 4), coerente com a otimidade global do SPF.

---

## 8. Simulação dinâmica

**Eventos suportados** (métodos de `Simulacao`):

| Evento | Método | Efeito na topologia | Efeito no recálculo |
|--------|--------|----------------------|---------------------|
| Falha de enlace | `falhar_enlace(origem, destino)` | `Rede.desativar_enlace` — o enlace permanece na topologia com `ativo=False` e deixa de ser anunciado | Ciclo completo: novo LSA sem aquele enlace → LSDBs reconstruídas → Dijkstra → novas tabelas |
| Recuperação de enlace | `recuperar_enlace(origem, destino)` | `Rede.ativar_enlace` — o enlace volta a aparecer em `vizinhos()` | Mesmo ciclo completo, restaurando as rotas originais |
| Alteração de custo | `alterar_custo(origem, destino, novo_custo)` | `Rede.alterar_custo` (valida inteiro > 0) | Mesmo ciclo completo, com os novos pesos no grafo |

**O que acontece no recálculo.** `Simulacao.recalcular()` chama `lsdb.atualizar()`, que limpa as seis LSDBs e redivulga um LSA por roteador (ordem alfabética), e em seguida gera a tabela de todos os roteadores (também em ordem alfabética). Cada evento incrementa o contador `recalculos` e acrescenta uma linha de evento no `log`. Eventos repetidos sobre o mesmo estado (falhar um enlace já inativo, recuperar um já ativo) apenas registram o log e **não** contam novo recálculo.

**Antes e depois reais — falha do enlace R3–R5** (saída de `python projeto_osfp/simulacao.py`):

```text
[1] ESTADO INICIAL
R1 -> R6: ('R6', 'R3', 5, 'R1 -> R3 -> R5 -> R4 -> R6')

[2] FALHA DO ENLACE R3-R5
R1 -> R6: ('R6', 'R2', 6, 'R1 -> R2 -> R4 -> R6')

[3] RECUPERAÇÃO DO ENLACE R3-R5
R1 -> R6: ('R6', 'R3', 5, 'R1 -> R3 -> R5 -> R4 -> R6')

[4] ALTERAÇÃO DO CUSTO R1-R3: 1 -> 10
R1 -> R6: ('R6', 'R2', 6, 'R1 -> R2 -> R4 -> R6')
```

**Tabela completa do R1 antes e depois da mesma falha** (execução real da classe `Simulacao` pela API):

```text
== ANTES (estado inicial) ==
Tabela de roteamento do roteador R1
Destino | Próximo salto | Custo | Caminho
--------+---------------+-------+---------------------------
R2      | R2            |     2 | R1 -> R2
R3      | R3            |     1 | R1 -> R3
R4      | R3            |     3 | R1 -> R3 -> R5 -> R4
R5      | R3            |     2 | R1 -> R3 -> R5
R6      | R3            |     5 | R1 -> R3 -> R5 -> R4 -> R6

== DEPOIS (falha do enlace R3-R5) ==
Tabela de roteamento do roteador R1
Destino | Próximo salto | Custo | Caminho
--------+---------------+-------+---------------------
R2      | R2            |     2 | R1 -> R2
R3      | R3            |     1 | R1 -> R3
R4      | R2            |     4 | R1 -> R2 -> R4
R5      | R2            |     5 | R1 -> R2 -> R4 -> R5
R6      | R2            |     6 | R1 -> R2 -> R4 -> R6
```

Com o enlace R3–R5 fora do serviço, o lado esquerdo da rede deixa de alcançar R4/R5/R6: R4 passa de custo 3 para 4, R5 de 2 para 5 e R6 de 5 para 6, e todos os saltos migram para o lado de R2. Ao recuperar o enlace, a tabela volta exatamente ao estado inicial.

**Histórico real de eventos e recálculos** (mesma execução; são 5 recálculos — o inicial mais 4 eventos):

```text
recálculo #1: tabelas de 6 roteadores atualizadas
falha: enlace R3-R5 inativado (custo 1)
recálculo #2: tabelas de 6 roteadores atualizadas
recuperação: enlace R3-R5 reativado (custo 1)
recálculo #3: tabelas de 6 roteadores atualizadas
custo: enlace R1-R3 1 -> 10
recálculo #4: tabelas de 6 roteadores atualizadas
custo: enlace R1-R3 10 -> 1
recálculo #5: tabelas de 6 roteadores atualizadas
```

**Verificação programática.** Após qualquer evento, `tabela_reflete(...)` confere que a linha da tabela bate com o esperado — por exemplo, após a falha, `sim.tabela_reflete("R1", "R6", proximo_salto="R2", custo=6, caminho="R1 -> R2 -> R4 -> R6")` retorna `True`. Se os dois enlaces de R6 caírem, o destino passa a aparecer como `("R6", "Inalcançável", "∞", "-")`.

---

## 9. Testes e validação

**Execução oficial** (comando da seção 10, Python 3.14.8): **83 execuções de testes, 0 falhas**, em cerca de 0,07 s:

```text
----------------------------------------------------------------------
Ran 83 tests in 0.069s

OK
```

**Distribuição real por arquivo** (contada na saída `-v`):

| Arquivo de teste | Testes | O que cobre |
|------------------|-------:|-------------|
| `teste_topologia.py` | 27 | `Roteador` (id vazio/branco), `Enlace` (custo 0, negativo, decimal, laço próprio), `Rede` (adição/remoção de roteadores e enlaces, duplicados, objeto de enlace compartilhado, custo inválido, ativar/desativar, `vizinhos()` só com ativos ou incluindo inativos, roteador inexistente, `enlaces_ativos()` sem duplicidade) e `topologia_exemplo()` (6 roteadores, 7 enlaces, vizinhanças e custos dos caminhos) |
| `teste_lsa.py` | 4 | Geração do LSA (vizinhos, `idade=0`, sequência crescente), divulgação a todos os roteadores, descarte do LSA antigo, atualização após desativar enlace e integração: 36 instalações (6 roteadores × 6 destinatários) |
| `teste_lsdb.py` | 5 | Sincronização das LSDBs (todas com as 6 entradas e cópias distintas), grafo equivalente à adjacência, descarte de sequência antiga, atualização após mudança de custo/falha e cenário de partição (bases divergem, `montar_lsdb` levanta erro e a reativação ressincroniza) |
| `teste_roteamento.py` | 12 | `gerar_tabela` (próximo salto e custo, origem ausente, ordenação, inalcançável por caminho vazio e por custo `inf`) e comportamento com a topologia real (rota canônica, coerência próximo salto/caminho, lista de destinos, rota após falha, rota após mudança de custo, roteador isolado, enlace desativado como falha) |
| `test_roteamento.py` | 12 | Arquivo **idêntico byte a byte** ao anterior — os mesmos 12 testes executados uma segunda vez (ver Notas de consistência) |
| `teste_simulacao.py` | 23 | Estado inicial (tabelas dos 6 roteadores, rota inicial, `linha_da_tabela`, `tabela_reflete`, contador de recálculo), falha (mudança de rota, recálculo, log, idempotência, recuperação, enlace inexistente com erro, roteador isolado), alteração de custo (mudança de rota, novo custo na tabela, recálculo, log, custo inválido, restauro) e sequência dinâmica completa (4 recálculos, LSDBs sincronizadas após eventos, topologia personalizada A–B–C) |
| **Total** | **83** | **71 casos distintos** (83 − 12 duplicados) |

**Observações de cobertura**

- Não há arquivo de teste dedicado a `dijkstra.py`: nenhuma linha de teste importa `dijkstra` diretamente. O módulo é coberto indiretamente por todos os testes de roteamento, LSDB e simulação, que exercitam o caminho mínimo de ponta a ponta.
- Os testes usam três formas distintas de montar o caminho de importação: import de pacote (`teste_lsa.py`, com `from projeto_osfp.topologia import ...`), `sys.path.append` (`teste_topologia.py`, `teste_lsdb.py`) e `sys.path.insert` (`teste_roteamento.py`, `test_roteamento.py`, `teste_simulacao.py`). Todas funcionam no comando oficial, executado na raiz do repositório.
- A suíte é 100% determinística: não há temporizadores, aleatoriedade nem rede real.

---

## 10. Como executar

Comandos verificados na raiz do repositório:

```bash
# 1) suíte de testes completa (83 execuções, 0 falhas)
python -m unittest discover -s projeto_osfp/testes -t projeto_osfp -v

# 2) demonstração estática: topologia, flooding, sincronização e tabelas
python projeto_osfp/main.py

# 3) simulação dinâmica: falha, recuperação, custo, log e tabelas finais
python projeto_osfp/simulacao.py
```

Também verificados:

```bash
# um único módulo de teste (23 testes, OK)
python -m unittest projeto_osfp.testes.teste_simulacao -v

# variante a partir da pasta do projeto
cd projeto_osfp
python main.py
python simulacao.py
```

Requisitos: Python (verificado em 3.14.8) e a biblioteca padrão — não há passo de instalação de dependências.

---

## 11. Limitações e trabalhos futuros

**O que o simulador não implementa do OSPF real** (verificado ausente no código-fonte):

- **Áreas OSPF**: não existe noção de área, backbone, ABR ou ASBR — a rede é um domínio único e plano.
- **DR/BDR e tipos de rede**: não há eleição de designado nem modelagem de redes broadcast/NBMA; a topologia é tratada como ponto-a-ponto.
- **Hello/Dead timers e máquina de estados de vizinhança**: não há mensagens periódicas nem estados Down/Init/2-Way/Full; a adjacência é implícita e o *flooding* acontece de forma síncrona e instantânea, em memória.
- **Tipos de LSA**: existe uma única estrutura de LSA (`roteador_id`, `sequencia`, `idade`, `vizinhos`), sem o campo de tipo e sem os LSAs de rede, resumo ou externo.
- **Autenticação**: nenhuma verificação de autenticação de pacote/LSA.
- **Custo derivado de banda**: o custo é um inteiro positivo informado manualmente (`Enlace.custo`); não há banda nem valor de referência.
- **Envelhecimento de LSA**: o campo `idade` existe, mas é sempre 0 — não há periodicidade de *refresh* nem MaxAge.
- **ECMP**: cada destino tem exatamente um próximo salto, mesmo havendo caminhos de custo igual.
- **Tempo e assincronismo**: não há fila de eventos nem retardo de propagação; cada evento dispara um recálculo global imediato (`LSDB.atualizar()` reconstrói todas as bases), sem SPF parcial, *throttling* ou *hold-down*.
- **Interface de configuração**: a topologia vem de `topologia_exemplo()` no código; não há arquivo de configuração, CLI nem visualização gráfica. A camada `Simulacao` só expõe eventos de enlace (falha, recuperação, custo), embora `Rede` permita adicionar/remover roteadores.

**Melhorias concretas sugeridas (6):**

1. **Vizinhança com Hello/Dead timers**: introduzir temporizadores e estados de adjacência (Down, Init, 2-Way, Full), com a LSDB só sendo atualizada após a adjacência atingir o estado completo.
2. **Suporte a áreas**: implementar área backbone + ao menos uma área não-backbone, classificação ABR e seleção de rotas intra-área × inter-área, mantendo LSDBs separadas por área.
3. **Tipos de LSA e envelhecimento**: adicionar o campo de tipo (Router LSA tipo 1, Network LSA tipo 2), fazendo o campo `idade` evoluir com o tempo simulado, com *refresh* periódico e descarte em MaxAge.
4. **Atualização incremental**: em vez de limpar as bases em `atualizar()`, redivulgar apenas os LSAs cujos enlaces mudaram e disparar o SPF somente nos roteadores afetados, com atraso mínimo de recomputação (SPF delay).
5. **Custo por banda e ECMP**: derivar o custo da banda do enlace a partir de um valor de referência configurável e permitir múltiplos próximos saltos de custo igual na tabela.
6. **Testes e ferramentas complementares**: remover o arquivo de teste duplicado, criar um módulo de testes dedicado a `dijkstra.py` (grafos com empate, nó inalcançável, grafo unitário) e acrescentar configuração de topologia por arquivo (JSON) com exportação do grafo para visualização.

---

## 12. Conclusão

O projeto atinge o objetivo de materializar, em código pequeno e testável, o ciclo completo de um protocolo de roteamento *link-state*: a topologia é modelada com validação rigorosa, os LSAs são gerados e propagados por *flooding* BFS com descarte por número de sequência, cada roteador mantém sua própria LSDB verificavelmente sincronizada, o Dijkstra com heap deriva as rotas e a camada de roteamento as apresenta em tabela — tudo isso reexecutado a cada evento dinâmico. A execução real dos 83 testes sem falhas e as saídas de `main.py` e `simulacao.py` confirmam o comportamento esperado, em especial a rota canônica R1→R3→R5→R4→R6 (custo 5) e seu desvio para R1→R2→R4→R6 (custo 6) diante da falha do enlace R3–R5. As limitações remanescentes — ausência de áreas, temporizadores, tipos de LSA e atualização incremental — são deliberadas para manter o escopo didático e constituem evoluções naturais do trabalho.

---

## 13. Notas de consistência

Divergências encontradas entre o `README.md` e o código (vale o código):

1. **Arquivo de teste duplicado.** `projeto_osfp/testes/test_roteamento.py` é idêntico byte a byte a `teste_roteamento.py` (verificado com `diff`). O padrão de descoberta do `unittest` (`test*.py`) coleta os dois, então os mesmos 12 testes são executados duas vezes. Os "83 testes" reportados no README e nos badges correspondem a 83 execuções, mas apenas **71 casos distintos**. A seção "Estrutura do projeto" do README lista apenas 5 arquivos de teste e omite `test_roteamento.py` (o diretório tem 6 arquivos, além de `__init__.py`).

2. **"Cinco camadas" versus seis.** O README diz "pipeline de cinco camadas", mas a própria tabela seguinte lista **seis** camadas/módulos (topologia, divulgação, base de dados, cálculo, roteamento e simulação). O código confirma 6 módulos de biblioteca mais `main.py` como script de demonstração (7 arquivos `.py` fora de `testes/`).

3. **Versão mínima de Python.** O README declara "Python 3.14+" e afirma compatibilidade com "versões anteriores que suportem `dataclasses` e type hints em dicionários". Na prática, `simulacao.py` usa a anotação `rede: Rede | None = None` (união com `|`), sintaxe disponível apenas a partir de **Python 3.10** — portanto, `dataclasses` (3.7) e dicionários genéricos (3.9) não bastam.

4. **Diagrama ASCII da topologia no README.** O diagrama é ambíguo: as setas `▼`/`▲` e o posicionamento de R5 não deixam legíveis as arestas R4–R5 e R5–R6. Já a **tabela** de enlaces do README confere exatamente com o código (7 enlaces, mesmos custos), e o diagrama deste relatório foi reconstruído a partir desses dados.

5. **Diagrama de arquitetura do README.** O diagrama ASCII do README mostra apenas os 5 módulos do ciclo estático ligados em sequência com `simulacao.py` abaixo de `dijkstra`/`roteamento`; no código, `simulacao.py` orquestra o ciclo inteiro (LSDB + Dijkstra + tabela) e o script `main.py` não aparece em nenhum dos dois diagramas do README.
