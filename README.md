# Monitor de Topologia de Rede

Seminário de Teoria de Grafos e Matemática Discreta, CESUPA, Engenharia de Computação, turma EC6MA, 2026.2.
Prof. Claudio M. S. Coutinho. Tema 1: representação de grafos e suas variações.

Integrantes: Hugo Brasil dos Santos, Gabriel Eli de Almeida Dias, Anthony Freitas Nascimento de Oliveira.

## Problema e público-alvo

Quem administra uma rede pequena (laboratório, escritório, pequena empresa) precisa saber
quais equipamentos existem, quem está ligado a quem e o que acontece quando um deles falha.
Em planilhas ou desenhos isso fica desatualizado. O protótipo mantém a topologia como um grafo e
responde a essas perguntas:

- Quem são os vizinhos deste equipamento?
- Se este switch cair, quais máquinas ficam sem nenhuma conexão?
- Como a rede fica representada em lista e em matriz de adjacência?

Público: técnico de TI de uma rede pequena. Evolução possível: descoberta automática de
dispositivos (SNMP/LLDP), alerta de queda e detecção de pontos únicos de falha.

## Modelagem

| Mundo real | Grafo |
|---|---|
| Equipamento (roteador, switch, PC...) | Vértice |
| Cabo / enlace | Aresta |
| Latência do enlace (ms) | Peso da aresta (só na variação ponderada) |
| Sentido do fluxo | Direção da aresta (só na variação direcionada) |

A rede principal (`dados/rede_exemplo.json`) é um grafo simples, não direcionado e não ponderado.
Um cabo vale nos dois sentidos, não existe cabo ligando um equipamento a ele mesmo e dois
equipamentos têm no máximo um cabo entre si.

Todo enlace real tem latência, mesmo num laboratório. O modelo principal deixa o peso de fora
porque as perguntas que ele responde (quem está ligado a quem, quais são os vizinhos de um
equipamento, o que fica isolado quando um switch cai) só dependem de a conexão existir ou não.
Quando a pergunta envolve tempo, como comparar o atraso de dois caminhos, a latência passa a
importar e o modelo certo é a variação ponderada (`dados/rede_ponderada.json`).

## Estrutura escolhida: lista de adjacência

Cada dispositivo guarda os seus vizinhos: `dict[str, dict[str, float]]` (dispositivo → {vizinho: peso}).
A matriz de adjacência é gerada a partir da lista quando alguém pede para vê-la; ela não fica guardada.

Redes reais são esparsas: cada equipamento se liga a poucos outros, então E é da ordem de V.
A matriz guardaria V² células, quase todas com zero. Na rede de exemplo são 100 células e só 20
diferentes de zero (as 10 conexões, cada uma nos dois sentidos), ou seja, 80% de zeros. A consulta
mais comum num monitor, "quem são os vizinhos de X?", custa O(grau) na lista e O(V) na matriz.

| Operação | Lista de adjacência (esta implementação) | Matriz de adjacência |
|---|---|---|
| Espaço | O(V + E) | O(V²) |
| Existe conexão a → b? | O(1) médio (busca em `dict`) | O(1) |
| Vizinhos de v | O(grau(v)) | O(V) |
| Adicionar dispositivo | O(1) | O(V²) (realocar a matriz) |
| Remover dispositivo | O(grau) não direcionado; O(V + grau de saída) direcionado | O(V²) (reconstruir) |
| Adicionar / remover conexão | O(1) médio | O(1) |
| Gerar a matriz a partir da lista | O(V² + E) | não se aplica |

O livro-texto usa lista encadeada, em que "existe a → b?" custa O(grau). Aqui cada lista é um `dict`:
a busca custa O(1) em média e o peso fica guardado junto da aresta.

## Variações implementadas

| Variação | O que muda no código | Arquivo de exemplo |
|---|---|---|
| Não direcionado | Cada aresta é gravada nas duas listas (a→b e b→a); a matriz é simétrica | `rede_exemplo.json` |
| Direcionado | Só a→b é gravada; a matriz deixa de ser simétrica; "quem aponta para v" exige varrer as listas | `rede_direcionada.json` |
| Ponderado | O número no `dict` é a latência em ms (positiva); a matriz guarda o peso no lugar do 1 | `rede_ponderada.json` |

Multigrafo (arestas paralelas) e grafo com laços aparecem na apresentação, mas não foram implementados.

## Funcionalidades

Cadastrar e remover dispositivos, criar e remover conexões, consultar vizinhos (e, no direcionado,
quem aponta para o dispositivo), mostrar lista e matriz de adjacência, estatísticas (V, E, densidade,
isolados, custo de armazenamento lista × matriz), carregar e salvar a rede em JSON.
O programa recusa laço, conexão repetida, dispositivo inexistente e peso inválido, e mostra o motivo.

## Como executar

Requisito: Python 3.9 ou superior (testado no 3.11, 3.12 e 3.13). Usa só a biblioteca padrão, sem nada para instalar.

```bash
python main.py                 # menu interativo, já com a rede de exemplo carregada
python main.py --demo          # demonstração roteirizada em 7 passos
python main.py --arquivo dados/rede_direcionada.json
python -m unittest -v          # 27 testes
```

No Windows, use `py` no lugar de `python` se o comando `python` não for reconhecido.

## Dados de teste

| Arquivo | Conteúdo |
|---|---|
| `dados/rede_exemplo.json` | 10 dispositivos, 10 conexões, não direcionada (laboratório com um enlace redundante entre switches) |
| `dados/rede_direcionada.json` | 7 dispositivos, 8 conexões, fluxo de requisições internet → firewall → balanceador → servidores → banco/cache |
| `dados/rede_ponderada.json` | 6 dispositivos, 6 conexões, latência em ms |

Formato JSON: `nome`, `direcionado`, `ponderado`, `dispositivos` (`nome`, `tipo`) e `conexoes`
(`origem`, `destino`, e `peso` se ponderado). `docs/saida_demo.txt` guarda a saída de `python main.py --demo`.

## Roteiro da demonstração (`--demo`)

1. Carregar a rede e mostrar a lista de adjacência.
2. Mostrar a matriz da mesma rede e o custo de armazenamento (esparsidade).
3. Consultar vizinhos do `switch-core`.
4. Remover `switch-lab1` e ver `pc-01` e `pc-02` ficarem isolados (grau 0).
5. Variação direcionada: matriz assimétrica, grau de entrada × saída.
6. Variação ponderada: matriz com latências, o modelo para perguntas que envolvem tempo.
7. Validações do grafo simples (laço, repetida, peso ausente, inexistente).

## Estrutura do repositório

```
grafo.py          classe Grafo (lista de adjacência, variações, matriz, JSON)
main.py           menu interativo e modo --demo
test_grafo.py     testes unitários
dados/            redes de exemplo em JSON
docs/             saída da demonstração
slides/           slides da apresentação
```

## Referências

- CORMEN, T. H.; LEISERSON, C. E.; RIVEST, R. L.; STEIN, C. *Introduction to Algorithms*. 3. ed. MIT Press, 2009. Seção 22.1 (Representations of graphs).
- ROSEN, K. H. *Discrete Mathematics and Its Applications*. 7. ed. McGraw-Hill, 2012. Seção 10.3 (Representing Graphs and Graph Isomorphism).
- SEDGEWICK, R.; WAYNE, K. *Algorithms*. 4. ed. Addison-Wesley, 2011. Seções 4.1 e 4.2 (grafos não direcionados e direcionados).
- SZWARCFITER, J. L. *Grafos e Algoritmos Computacionais*. 2. ed. Rio de Janeiro: Campus, 1988.
- Python Wiki. *TimeComplexity*. https://wiki.python.org/moin/TimeComplexity (custo médio das operações de `dict`).
