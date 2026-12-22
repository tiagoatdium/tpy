# 18 · Árvores, filas e pesquisa em largura

*Semana 09 · Aula B · 90 min*

Na ficha 17 contaste os ficheiros de uma pasta e a ordem das visitas não importava. Hoje importa. Vais procurar o ficheiro mais próximo da raiz, seguir ligações entre páginas sem andar às voltas e sair de uma gruta pelo caminho mais curto.

Clica em **Começar**. Abre os ficheiros desta aula em `semana09/b`. Vais precisar de papel e lápis. Faz sempre a previsão antes de executar. Uma pesquisa com um erro pode nunca acabar. Se isso acontecer, usa **Parar**.

Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**. Assim, um teste que não acaba não prende os dos outros exercícios.

## 1. Desenha uma árvore · 5 min

```text
raiz = [["fundo"], "perto", ["outro"]]

nível 0            raiz
                /    |    \
nível 1     pasta "perto" pasta
              |             |
nível 2    "fundo"       "outro"
```

Cada **nó** está ligado aos seus **filhos**. `"perto"` não tem filhos. É uma **folha**. `"fundo"` está a dois passos da **raiz**, ou seja, à **profundidade** 2.

Desenha `["a", [["b"], "c"], [], "d"]`.

| Pergunta | Resposta |
| --- | --- |
| Quantos nós? Quantas folhas? | |
| Ficheiros pela ordem da recursão | |
| Ficheiros nível a nível | |

<details><summary>Consultar dica</summary>

Uma pasta também é um nó, mesmo que não tenha nada dentro. A recursão da ficha 17 só passa ao filho seguinte quando acaba o anterior. Para a última linha, lê o teu desenho de cima para baixo e, em cada nível, da esquerda para a direita.

<details><summary>Ver solução</summary>

```text
nível 0                 raiz
                 /    /      \    \
nível 1       "a"  pasta   pasta  "d"
                   /   \
nível 2        pasta   "c"
                 |
nível 3         "b"
```

São 8 nós e 5 folhas. A pasta vazia é uma folha, porque não tem filhos. As outras são os quatro ficheiros.

Pela ordem da recursão são a, b, c e d. Nível a nível são a, d, c e b.

</details>

</details>

## 2. Põe nós numa fila · 5 min

Numa **fila**, sai primeiro quem entrou primeiro. Num `deque`, `popleft()` retira o primeiro e `extend(x)` acrescenta os elementos de `x`.

```python
>>> from collections import deque
>>> fila = deque(["a", "b"])
```

| Instrução | Previsão | Fila depois |
| --- | --- | --- |
| `fila.append("c")` | | |
| `fila.popleft()` | | |
| `fila.pop()` | | |
| `fila.extend(["d", "e"])` | | |
| `fila.append(["d", "e"])` | | |

Numa lista, `pop(0)` também retira o primeiro. `carrossel.py` mede 1000 voltas em que o primeiro passa para o fim.

| Nós | `pop(0)` | `popleft()` |
| --- | --- | --- |
| 1000 | | |
| 100000 | | |

Que custo tem cada um? ____________

<details><summary>Consultar dica</summary>

Escreve `fila` na consola depois de cada instrução. Quantos elementos novos cria cada uma das duas últimas? Nos tempos, compara as duas linhas da tabela. Quando o primeiro sai de uma lista, o que acontece às posições dos outros?

<details><summary>Ver solução</summary>

```text
append("c")          a, b, c
popleft()            b, c           devolve 'a'
pop()                b              devolve 'c'
extend(["d", "e"])   b, d, e
append(["d", "e"])   b, d, e, ["d", "e"]
```

`extend` percorre a lista e acrescenta dois elementos. `append` acrescenta a lista inteira, como um só. Um `deque` serve de fila e de pilha. Com `append` e `popleft` tens uma fila. Com `append` e `pop` tens uma pilha. Se não houver elementos, `popleft` e `pop` dão `IndexError`.

Os tempos dependem do computador. Com 100 vezes mais nós, `pop(0)` demora perto de 100 vezes mais e `popleft` demora quase o mesmo. Numa lista, todos os outros elementos avançam uma posição e o custo é `O(n)`. Num `deque` é `O(1)`.

</details>

</details>

## 3. Encontra o ficheiro mais próximo da raiz · 10 min

A **pesquisa em largura** visita a árvore nível a nível, com uma fila que começa só com a raiz. Em cada volta sai um nó. Se for uma pasta, os filhos dela entram no fim. Repete enquanto houver nós à espera.

Segue a primeira árvore do exercício 1, até sair um ficheiro.

| Sai | Fila depois |
| --- | --- |
| raiz | |
| | |
| | |

1. Completa `primeiro(raiz)`, em `fila.py`. Devolve o ficheiro mais próximo da raiz. Num empate, ganha o da esquerda. Sem ficheiros, devolve `None`.
2. Troca `popleft()` por `pop()`. Os dois testes de `test_fila.py` passam na mesma. Desenha uma árvore em que o primeiro ficheiro a sair não é o mais próximo da raiz e transforma-a num teste. Testa também um empate. Repõe `popleft()`.
3. Na tua árvore, que ficheiro devolvia uma recursão que parasse no primeiro que encontra? ____________

Com uma fila, podes parar no primeiro ficheiro que sai. Porquê? E com `pop()`?

___

<details><summary>Consultar dica</summary>

O nó que sai é um texto ou uma lista. Só um deles tem filhos. Acrescentas os filhos com `append` ou com `extend`? Para a última pergunta, imagina que acabou de sair um ficheiro do nível 2. Pode ainda haver nós do nível 1 à espera?

<details><summary>Ver solução</summary>

```text
raiz         ["fundo"], "perto", ["outro"]
["fundo"]    "perto", ["outro"], "fundo"
"perto"      é um ficheiro e a pesquisa acaba
```

```python
def primeiro(raiz):
  """Devolve o ficheiro mais próximo da raiz ou None. Num empate, o da esquerda."""
  fila = deque([raiz])
  while fila:
    no = fila.popleft()
    if isinstance(no, str):
      return no
    fila.extend(no)
  return None
```

```python
def test_perto_antes_de_fundo():
  assert primeiro([["fundo"], "perto", ["outro"]]) == "perto"


def test_empate():
  assert primeiro([["a", "b"]]) == "a"
```

Com `fila.append(no)`, a mesma pasta voltava inteira para a fila e o ciclo nunca acabava.

Na árvore do primeiro teste, `pop()` abre primeiro a última pasta e devolve `"outro"`. A recursão abre a primeira e encontra `"fundo"`. As duas param num ficheiro do nível 2 e há um no nível 1.

Numa fila, os nós saem por ordem de nível. Quando sai um ficheiro, já saíram todos os nós dos níveis de cima e nenhum era um ficheiro. Com `pop()`, podem ainda estar à espera nós mais próximos da raiz. Para teres a certeza, tinhas de visitar a árvore toda e comparar os níveis.

</details>

</details>

## 4. Troca a fila por uma pilha · 10 min

A **pesquisa em profundidade** vai até ao fundo de uma pasta antes de passar à seguinte. É a ordem da recursão. Em `ordens.py`, `listar` usa a recursão da ficha 17.

1. No mesmo ficheiro, escreve `em_largura(raiz)`, que devolve a lista de todos os ficheiros nível a nível. Confirma as duas ordens que escreveste no exercício 1.
2. Copia-a para `em_profundidade(raiz)` e troca só `popleft()` por `pop()`. Prevê a ordem. ____________ Executa. ____________ Por que não é igual à de `listar`? ____________________
3. Muda outra linha de `em_profundidade`, para dar a ordem de `listar`. Em `test_ordens.py`, compara as duas em várias árvores. Testa também `em_largura`.

Em `listar` não há `pop()`. Onde está a pilha?

___

<details><summary>Consultar dica</summary>

Aqui não podes parar no primeiro ficheiro. O que fazes com ele em vez de `return`? Numa pilha sai primeiro o último a entrar. Por que ordem têm de entrar os filhos para sair primeiro o da esquerda? Uma fatia dá-te uma lista ao contrário.

<details><summary>Ver solução</summary>

```python
def em_largura(raiz):
  """Devolve a lista dos ficheiros, nível a nível."""
  ficheiros = []
  espera = deque([raiz])
  while espera:
    no = espera.popleft()
    if isinstance(no, str):
      ficheiros.append(no)
    else:
      espera.extend(no)
  return ficheiros


def em_profundidade(raiz):
  """Devolve a lista dos ficheiros, pela ordem da recursão."""
  ficheiros = []
  espera = deque([raiz])
  while espera:
    no = espera.pop()
    if isinstance(no, str):
      ficheiros.append(no)
    else:
      espera.extend(no[::-1])
  return ficheiros
```

A pilha também podia ser uma lista, com `append` e `pop`, porque só mexes numa ponta.

Só com `pop()`, a ordem é d, c, b, a. Os filhos entram da esquerda para a direita e o último a entrar é o primeiro a sair. Obténs a ordem de `listar` ao contrário. Se os filhos entrarem por ordem inversa, sai primeiro o da esquerda.

```python
from ordens import em_largura, em_profundidade, listar


def test_igual_a_listar():
  arvores = [
    [],
    ["a"],
    ["a", "b"],
    ["a", [["b"], "c"], [], "d"],
    [[["a", "b"], "c"], ["d", ["e"]], "f"],
  ]
  for raiz in arvores:
    assert em_profundidade(raiz) == listar(raiz)


def test_em_largura():
  assert em_largura(["a", [["b"], "c"], [], "d"]) == ["a", "d", "c", "b"]
  assert em_largura([]) == []
```

`listar` usa a pilha de chamadas. As pastas que ficaram a meio esperam lá pela sua vez. O ciclo é o mesmo nas duas pesquisas. Só muda quem sai primeiro, o nó mais antigo ou o mais recente.

</details>

</details>

## 5. Descobre em que nível está · 10 min

`nivel(raiz, nome)`, em `niveis.py`, devolve o nível de um ficheiro ou `None`. A raiz está no nível 0. Se houver vários com esse nome, conta o mais próximo da raiz. Os três testes de `test_niveis.py` passam e a função está errada.

1. O que conta, na verdade, a variável `n`? ____________________
2. Encontra a árvore mais pequena que mostra o erro. ____________________ Escreve o teste. O que têm em comum as árvores dos testes entregues? ____________________
3. Corrige a função. Quando um nó sai da fila, tem de trazer consigo o seu nível.
4. Na versão corrigida, troca `popleft()` por `pop()`. Em que árvores muda o resultado? Escreve um teste para uma delas e repõe a linha.

___

<details><summary>Consultar dica</summary>

Segue `n` no papel. O que lhe acontece se uma pasta sair da fila quando ainda há nós do mesmo nível à espera? No passo 3, a fila pode guardar tuplos com dois valores. Se um nó está no nível `n`, em que nível estão os filhos dele? No passo 4, o nível de cada nó já não depende da ordem. O que ainda depende dela?

<details><summary>Ver solução</summary>

`n` conta as pastas que já saíram da fila. Nos testes entregues, cada nível tem no máximo uma pasta, que vem depois dos ficheiros. Assim, os dois números coincidem.

A árvore mais pequena é `[[], "a"]`. O ficheiro está no nível 1 e a função devolve 2.

```python
def nivel(raiz, nome):
  """Devolve o nível do ficheiro mais próximo da raiz com esse nome ou None."""
  fila = deque([(raiz, 0)])
  while fila:
    no, n = fila.popleft()
    if no == nome:
      return n
    if not isinstance(no, str):
      for filho in no:
        fila.append((filho, n + 1))
  return None
```

```python
def test_pasta_vazia_antes():
  assert nivel([[], "a"], "a") == 1


def test_nome_repetido():
  assert nivel(["a", ["a"]], "a") == 1
  assert nivel([["a"], "a"], "a") == 1
```

Com `pop()`, só pode mudar o resultado de um nome que exista em níveis diferentes. Em `["a", ["a"]]` sai primeiro o de dentro e a função devolve 2. Se o nome só existir uma vez, o nível está certo com qualquer ordem, porque veio com o nó.

O segundo `assert` do último teste apanha quem procure pela ordem da recursão.

</details>

</details>

## 6. Evita andar às voltas · 10 min

Um **grafo** é um conjunto de nós com ligações entre eles. Pode ter **ciclos**, que aqui são caminhos que voltam ao ponto de partida. Guarda-se num dicionário, de cada nó para a lista dos seus **vizinhos**. Num sítio da Internet, os vizinhos de uma página são as páginas a um clique.

```python
{"início": ["loja", "blogue"], "loja": ["início", "cesto"], "blogue": [], "cesto": [], "painel": ["início"]}
```

Desenha as páginas e as setas. A que páginas não chegas a partir de `início`? ____________

`alcancaveis(grafo, origem)`, em `sitio.py`, devia devolver as páginas a que chegas.

1. Executa o programa. **Nunca acaba**, usa **Parar**. Que ciclo o prende? ____________________
2. Corrige a função com um conjunto `vistos`. Marca cada página quando ela **entra** na fila. Testa este sítio e uma página ligada a si própria.
3. Passa a marca para quando a página **sai**. Os testes falham? ____ Muda a chamada para `alcancaveis(todas, 0)`, com 20 páginas todas ligadas entre si. Usa **Contar** e lê quantas vezes corre `fila.append`.

| Marca à entrada | Marca à saída |
| --- | --- |
| | |

<details><summary>Consultar dica</summary>

Uma página que já entrou na fila não precisa de entrar outra vez. Onde fazes essa pergunta? A origem também já entrou. No passo 3, desenha três páginas todas ligadas entre si e segue a fila. Quando sai a segunda, quem já lá está à espera?

<details><summary>Ver solução</summary>

Não chegas a `painel`. Ele tem uma ligação para `início`, mas nenhuma página tem uma ligação para ele. O programa anda de `início` para `loja` e de volta. O conjunto depressa fica completo, mas a fila nunca fica vazia.

```python
def alcancaveis(grafo, origem):
  """Devolve o conjunto das páginas a que se chega a partir da origem, com ela incluída."""
  vistos = {origem}
  fila = deque([origem])
  while fila:
    pagina = fila.popleft()
    for vizinho in grafo[pagina]:
      if vizinho not in vistos:
        vistos.add(vizinho)
        fila.append(vizinho)
  return vistos
```

```python
def test_com_ciclo():
  sitio = {
    "início": ["loja", "blogue"],
    "loja": ["início", "cesto"],
    "blogue": [],
    "cesto": [],
    "painel": ["início"],
  }
  assert alcancaveis(sitio, "início") == {"início", "loja", "blogue", "cesto"}
  assert len(alcancaveis(sitio, "painel")) == 5


def test_ligada_a_si_propria():
  assert alcancaveis({"a": ["a"]}, "a") == {"a"}
```

O teste entregue não tem ciclos. Por isso, a primeira versão acabava.

Marcar à saída dá os mesmos conjuntos e os testes passam. Mas o `append` corre 190 vezes em vez de 19. Enquanto uma página espera, ainda não está marcada e cada página que sai antes dela volta a pô-la na fila. Com 5 páginas todas ligadas, este é o tamanho da fila no fim de cada volta.

```text
à entrada  4 3 2 1 0
à saída    4 6 7 7 6 5 4 3 2 1 0
```

Uma árvore não precisa de `vistos`. Só há um caminho da raiz até cada nó.

</details>

</details>

## 7. Reconstrói o caminho mais curto · 15 min

`caminho(grafo, origem, destino)`, em `caminhos.py`, devia devolver a lista das páginas por onde passas, com o menor número de cliques, ou `None`. Cada elemento da fila é a lista das páginas até ali.

1. O programa procura um caminho de `início` até cada página do exercício 6. Compara a saída com o teu desenho. Que linhas estão erradas? ____________________ Quantas listas diferentes há na fila? ____
2. Reescreve a função sem listas na fila. Um dicionário `anterior` guarda, para cada página, aquela de onde vieste. O valor de `"cesto"` é `"loja"`. Quando chegares ao destino, recua até à origem.
3. O caminho mais curto pode não ser único. Quais são os de `a` para `d` em `{"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}`? ____________________ Em `test_caminhos.py`, um ficheiro novo, escreve um teste que aceite qualquer um deles e recuse todas as outras listas.
4. Testa um destino sem caminho, num grafo com um ciclo, e mais um caso teu. Que erro revela? ____________________

Que expressão dá o número de cliques? ____________________

Já não precisas do conjunto `vistos`. Porquê?

___

<details><summary>Consultar dica</summary>

No passo 1, desenha as setas da fila, como na ficha 10. O `append` cria uma lista? No passo 2, começa uma lista com o destino e junta-lhe o anterior do último elemento, até ser a origem. Por que ordem fica? No passo 3, em vez de comparares com uma lista, escreve o que tem de ser verdade no início, no fim e entre duas páginas seguidas.

<details><summary>Ver solução</summary>

Estão erradas as linhas de `loja`, `blogue` e `cesto`. Para a loja e para o cesto obténs `None`, apesar de lá chegares. Para o blogue obténs `['início', 'loja', 'blogue']`, e a loja não tem ligação para o blogue. Só há uma lista. `percurso.append` altera-a e a fila guarda duas setas para ela. Num grafo em que cada página só tivesse uma ligação, o erro não aparecia.

Para corrigir só esse erro, bastava criar uma lista nova com `fila.append(percurso + [vizinho])`. Com `anterior`, a fila só guarda nós e não copias caminhos.

```python
def caminho(grafo, origem, destino):
  """Devolve a lista dos nós de um caminho mais curto ou None se não houver."""
  anterior = {origem: None}
  fila = deque([origem])
  while fila:
    no = fila.popleft()
    if no == destino:
      percurso = [destino]
      while percurso[-1] != origem:
        percurso.append(anterior[percurso[-1]])
      return percurso[::-1]
    for vizinho in grafo[no]:
      if vizinho not in anterior:
        anterior[vizinho] = no
        fila.append(vizinho)
  return None
```

```python
from caminhos import caminho


def test_dois_vizinhos():
  grafo = {"a": ["b", "c"], "b": [], "c": []}
  assert caminho(grafo, "a", "b") == ["a", "b"]
  assert caminho(grafo, "a", "c") == ["a", "c"]


def test_menos_cliques():
  grafo = {"a": ["b", "c"], "b": ["d"], "c": ["e"], "d": ["a"], "e": ["d"]}
  assert caminho(grafo, "a", "d") == ["a", "b", "d"]


def test_dois_caminhos_mais_curtos():
  grafo = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}
  percurso = caminho(grafo, "a", "d")
  assert len(percurso) == 3
  assert percurso[0] == "a"
  assert percurso[-1] == "d"
  for pagina, seguinte in zip(percurso, percurso[1:]):
    assert seguinte in grafo[pagina]


def test_sem_caminho():
  assert caminho({"a": ["b"], "b": ["a"], "c": ["a"]}, "a", "c") is None


def test_sem_sair_da_origem():
  assert caminho({"a": ["b"], "b": []}, "a", "a") == ["a"]
```

Com `pop()`, `test_menos_cliques` recebia a, c, e, d. Também é um caminho, mas é mais comprido.

No passo 3, os dois caminhos são a, b, d e a, c, d. Um teste que só aceite o primeiro falha numa função certa que veja os vizinhos por outra ordem.

O número de cliques é o de páginas menos uma.

```python
len(percurso) - 1
```

As chaves de `anterior` são as páginas que já entraram na fila. Fazem o trabalho de `vistos`. Sem o `if`, uma pesquisa que não encontra o destino volta a nunca acabar, se houver um ciclo pelo meio.

</details>

</details>

## 8. Escolhe entre fila e pilha · 5 min

`espera.py` diz quantos nós chegam a estar à espera ao mesmo tempo, numa visita completa a duas árvores. Prevê e executa.

| Árvore | Fila | Pilha |
| --- | --- | --- |
| Larga, 10 filhos por pasta, 4 níveis | | |
| Funda, 1000 níveis, um ficheiro e uma pasta em cada | | |

Escolhe fila, pilha ou tanto faz.

| Problema | Escolha |
| --- | --- |
| Encontrar o ficheiro mais próximo da raiz | |
| Contar todos os ficheiros | |
| Procurar um nome na árvore larga, com pouca memória | |

<details><summary>Consultar dica</summary>

Quando a fila acaba um nível, o que tem lá dentro? E a pilha, quando chega ao fundo, o que deixou à espera em cada nível? Para contar tudo, há algum nó que possas saltar?

<details><summary>Ver solução</summary>

Na árvore larga são 10000 na fila e 37 na pilha. Na funda são 2 na fila e 1001 na pilha.

A fila chega a ter um nível inteiro. O último nível da árvore larga tem 10 × 10 × 10 × 10 ficheiros. A pilha só guarda os nós que ficaram por ver em cada nível do caminho que está a seguir. São 9 em cada um dos três primeiros níveis e 10 no último. Na árvore funda, fica um ficheiro à espera em cada nível. Se o ficheiro viesse depois da pasta, saía logo e a pilha não passava de 2.

As escolhas são fila, tanto faz e pilha. Para o mais próximo, a fila para logo no primeiro que sai. Para contar, visitas todos os nós com qualquer das duas. Para procurar um nome sem quereres o mais próximo, a pilha gasta muito menos memória na árvore larga.

</details>

</details>

## 9. Sai de uma gruta · 20 min

No mapa de uma gruta, `#` é rocha. Estás em `A` e a saída é `S`. Cada passo leva-te a uma casa ao lado, na horizontal ou na vertical. O programa mostra um caminho com o menor número de passos.

```text
Passos = 7
.S#...#
.+#A.#.
.+#+..#
#+++...
.......
```

- O mapa é uma lista de textos com o mesmo comprimento. Tem um `A`, um `S`, rochas e pontos, que são casas livres. Cada `+` ficou no lugar de um ponto.
- As funções não alteram o mapa.
- Se não houver caminho, aparece `Sem saída`.

A tua função `caminho`, de `caminhos.py`, serve sem mudares nada. Que nós e que vizinhos tem este grafo?

Escolhe os nomes dos ficheiros e das funções. Só o programa principal usa `print`.

| Função e parâmetros | O que devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Conta à mão os passos de alguns mapas pequenos. Escolhe também uma propriedade que qualquer resultado tem de cumprir e testa-a em todos os mapas.

Que erro escapa a essa propriedade? Que função mudavas para poderes andar também na diagonal?

___

- [ ] Experimentei um mapa sem saída, um com uma só linha e outro com `A` ao lado de `S`.

<details><summary>Consultar dica</summary>

Uma casa pode ser o tuplo `(linha, coluna)`, que serve de chave. Cria primeiro uma chave para cada casa livre e só depois as listas de vizinhos. Assim, `in` responde ao mesmo tempo a «está dentro do mapa?» e «não é rocha?». Para desenhares o caminho, lembra-te de que um texto não se altera. Constrói outro.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `gruta.py`.

```python
from caminhos import caminho

MAPA = [
  ".S#...#",
  "..#A.#.",
  "..#...#",
  "#......",
  ".......",
]


def onde(mapa, letra):
  """Devolve a casa (linha, coluna) em que está a letra."""
  for i, linha in enumerate(mapa):
    if letra in linha:
      return i, linha.find(letra)


def em_grafo(mapa):
  """Devolve, para cada casa livre, a lista das casas livres ao lado."""
  grafo = {}
  for i, linha in enumerate(mapa):
    for j, letra in enumerate(linha):
      if letra != "#":
        grafo[(i, j)] = []
  for i, j in grafo:
    for lado in [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]:
      if lado in grafo:
        grafo[(i, j)].append(lado)
  return grafo


def marcar(mapa, casas):
  """Devolve um mapa novo, com + nos pontos por onde passa o caminho."""
  novo = []
  for i, linha in enumerate(mapa):
    texto = ""
    for j, letra in enumerate(linha):
      if letra == "." and (i, j) in casas:
        texto += "+"
      else:
        texto += letra
    novo.append(texto)
  return novo


if __name__ == "__main__":
  casas = caminho(em_grafo(MAPA), onde(MAPA, "A"), onde(MAPA, "S"))
  if casas is None:
    print("Sem saída")
  else:
    print("Passos =", len(casas) - 1)
    for linha in marcar(MAPA, casas):
      print(linha)
```

Estes são os testes, em `test_gruta.py`.

```python
from caminhos import caminho
from gruta import em_grafo, marcar, onde

CONTADOS = [
  (["AS"], 1),
  (["S..A"], 3),
  (["A.", ".S"], 2),
  (["A#S", "...", "..."], 4),
  (["A....", "####.", "S...."], 10),
  ([".S#...#", "..#A.#.", "..#...#", "#......", "......."], 7),
]


def procurar(mapa, partida, chegada):
  """Devolve o caminho entre duas letras do mapa."""
  return caminho(em_grafo(mapa), onde(mapa, partida), onde(mapa, chegada))


def test_passos_contados_a_mao():
  for mapa, passos in CONTADOS:
    assert len(procurar(mapa, "A", "S")) - 1 == passos


def test_cada_passo_e_possivel():
  for mapa, passos in CONTADOS:
    casas = procurar(mapa, "A", "S")
    assert casas[0] == onde(mapa, "A")
    assert casas[-1] == onde(mapa, "S")
    for casa, seguinte in zip(casas, casas[1:]):
      i, j = casa
      k, m = seguinte
      assert mapa[k][m] != "#"
      assert abs(i - k) + abs(j - m) == 1


def test_ida_e_volta():
  for mapa, passos in CONTADOS:
    assert len(procurar(mapa, "S", "A")) == len(procurar(mapa, "A", "S"))


def test_sem_saida():
  assert procurar(["A#S"], "A", "S") is None
  assert procurar(["A.#", ".#S"], "A", "S") is None


def test_marcar():
  mapa = ["A#S", "..."]
  casas = procurar(mapa, "A", "S")
  assert marcar(mapa, casas) == ["A#S", "+++"]
  assert mapa == ["A#S", "..."]


def test_marcar_so_o_caminho():
  assert marcar(["A..", "S.."], [(0, 0), (1, 0)]) == ["A..", "S.."]
```

`test_cada_passo_e_possivel` aceita um caminho com voltas a mais. Com `pop()` em `caminho`, continua a passar e são os passos contados à mão que falham. Ao contrário, as contagens aceitam um caminho do tamanho certo que atravesse a rocha. Precisas dos dois testes. Inclui uma gruta com espaço aberto. Em corredores estreitos, a pilha também acerta muitas vezes.

Para andares na diagonal, só mudas a lista dos lados em `em_grafo`. A pesquisa não sabe o que é uma gruta. Recebe nós e vizinhos.

`lado in grafo` também trata das margens. Quem ler `mapa[i - 1][j]` na primeira linha obtém a última, porque o índice -1 existe.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Junta os ficheiros de cada nível · 10 min

Em `camadas.py`, um ficheiro novo, escreve `por_nivel(raiz)`. A segunda árvore do exercício 1 dá `{1: ["a", "d"], 2: ["c"], 3: ["b"]}`. Os níveis sem ficheiros não aparecem.

Desta vez, não guardes o nível com cada nó e não uses `deque`. Usa duas listas, uma com os nós deste nível e outra com os do nível seguinte.

Testa uma árvore sem ficheiros e outra com um nível só de pastas.

Com o resultado na variável `niveis`, escreve a expressão que dá o nível com mais ficheiros. ____________________ Que árvores a fazem falhar? ____________________

<details><summary>Consultar dica</summary>

Um ciclo de fora avança um nível em cada volta. Um ciclo de dentro percorre os nós desse nível. Quando é que já não há mais níveis? Em que momento crias a lista do nível seguinte?

<details><summary>Ver solução</summary>

```python
def por_nivel(raiz):
  """Devolve, para cada nível com ficheiros, a lista desses ficheiros."""
  ficheiros = {}
  n = 0
  atual = [raiz]
  while atual:
    seguinte = []
    for no in atual:
      if not isinstance(no, str):
        seguinte.extend(no)
      elif n in ficheiros:
        ficheiros[n].append(no)
      else:
        ficheiros[n] = [no]
    atual = seguinte
    n += 1
  return ficheiros
```

```python
from camadas import por_nivel


def test_tres_niveis():
  raiz = ["a", [["b"], "c"], [], "d"]
  assert por_nivel(raiz) == {1: ["a", "d"], 2: ["c"], 3: ["b"]}


def test_nivel_so_com_pastas():
  assert por_nivel([["a"], ["b"]]) == {2: ["a", "b"]}


def test_sem_ficheiros():
  assert por_nivel([[], [[]]]) == {}
```

Cria `seguinte` dentro do ciclo de fora. Se só a criares uma vez, `atual` e `seguinte` passam a ser a mesma lista, que cresce enquanto a percorres. O ciclo nunca acaba.

```python
max(niveis, key=lambda n: len(niveis[n]))
```

Num empate, ganha o nível mais perto da raiz, porque foi a primeira chave a entrar. Uma árvore sem ficheiros dá um dicionário vazio e `max` lança `ValueError`.

</details>

</details>

### B. Espalha um boato · 10 min

Quem ouve um boato conta-o aos seus contactos uma hora depois. As pessoas em `origens` já o conhecem na hora 0.

```python
contactos = {"Ana": ["Rui"], "Rui": ["Eva", "Ana"], "Eva": [], "Gil": ["Eva"], "Bia": ["Gil"]}
```

Em `boato.py`, um ficheiro novo, escreve `horas(contactos, origens)`, que devolve um dicionário com a hora a que cada pessoa fica a conhecer o boato. Com as origens `["Ana", "Gil"]`, a Eva ouve-o na hora 1.

Escreve os testes. Inclui uma lista de origens vazia.

1. Como se vê no resultado que alguém nunca ouviu o boato? ____________________
2. Quantas pesquisas em largura precisas de fazer com três origens? ____

Alguém volta a escrever a hora de cada vez que uma pessoa ouve o boato, sem a pôr outra vez na fila. O que muda no exemplo?

___

<details><summary>Consultar dica</summary>

A fila pode começar com vários nós. Que hora tem cada um deles? Se sabes a hora de quem conta, qual é a de quem ouve? O dicionário das horas também diz quem já ouviu.

<details><summary>Ver solução</summary>

```python
from collections import deque


def horas(contactos, origens):
  """Devolve a hora a que cada pessoa fica a conhecer o boato."""
  resultado = {pessoa: 0 for pessoa in origens}
  fila = deque(origens)
  while fila:
    pessoa = fila.popleft()
    for contacto in contactos[pessoa]:
      if contacto not in resultado:
        resultado[contacto] = resultado[pessoa] + 1
        fila.append(contacto)
  return resultado
```

```python
from boato import horas

CONTACTOS = {"Ana": ["Rui"], "Rui": ["Eva", "Ana"], "Eva": [], "Gil": ["Eva"], "Bia": ["Gil"]}


def test_duas_origens():
  assert horas(CONTACTOS, ["Ana", "Gil"]) == {"Ana": 0, "Gil": 0, "Rui": 1, "Eva": 1}


def test_uma_origem():
  assert horas(CONTACTOS, ["Ana"]) == {"Ana": 0, "Rui": 1, "Eva": 2}


def test_ganha_a_primeira_vez():
  contactos = {"Ana": ["Rui", "Gil"], "Rui": ["Eva"], "Gil": ["Bia"], "Bia": ["Eva"], "Eva": []}
  assert horas(contactos, ["Ana"]) == {"Ana": 0, "Rui": 1, "Gil": 1, "Eva": 2, "Bia": 2}


def test_sem_origens():
  assert horas(CONTACTOS, []) == {}
```

Quem nunca ouviu, como a Bia, não é uma chave do resultado. Basta uma pesquisa. A fila começa com todas as origens e continua a sair por ordem de hora.

Na outra versão, a Eva passa a ter 2 em vez de 1, porque o Rui lhe conta o boato depois do Gil. A Ana, que já o conhecia, também passa a ter 2. Na pesquisa em largura, a primeira hora é sempre a menor.

</details>

</details>

### C. Mede 4 litros com dois jarros · 15 min

Tens uma torneira e dois jarros sem marcas, um de 5 litros e outro de 3. Queres exatamente 4 litros num deles. Em cada jogada enches um jarro, esvazias um jarro ou despejas um no outro, até o primeiro ficar vazio ou o segundo cheio.

Aqui ninguém te dá o grafo. Cada nó é um par com os litros dos dois jarros. Em `jarros.py`, um ficheiro novo, escreve duas funções. `jarros` é o par das capacidades.

- `jogadas(estado, jarros)` devolve a lista dos estados a uma jogada de distância.
- `medir(litros, jarros)` devolve a lista de estados, a partir de `(0, 0)`, com o menor número de jogadas, ou `None`.

Quantas jogadas são precisas para os 4 litros? ____ Com jarros de 6 e 4 litros, que quantidades de 1 a 6 não consegues medir? ____________

Por que acaba a pesquisa quando a quantidade é impossível?

___

<details><summary>Consultar dica</summary>

Só passam de um jarro para o outro os litros que existem no primeiro e que cabem no segundo. É o menor dos dois números. Em `medir`, adapta `caminho`. Em vez de `grafo[no]`, chamas `jogadas`. E como sabes que chegaste, se não conheces o estado final?

<details><summary>Ver solução</summary>

```python
from collections import deque


def jogadas(estado, jarros):
  """Devolve os estados a uma jogada de distância."""
  a, b = estado
  max_a, max_b = jarros
  para_b = min([a, max_b - b])
  para_a = min([b, max_a - a])
  return [
    (max_a, b),
    (a, max_b),
    (0, b),
    (a, 0),
    (a - para_b, b + para_b),
    (a + para_a, b - para_a),
  ]


def medir(litros, jarros):
  """Devolve os estados até haver esses litros num dos jarros ou None."""
  anterior = {(0, 0): None}
  fila = deque([(0, 0)])
  while fila:
    estado = fila.popleft()
    if litros in estado:
      percurso = [estado]
      while percurso[-1] != (0, 0):
        percurso.append(anterior[percurso[-1]])
      return percurso[::-1]
    for novo in jogadas(estado, jarros):
      if novo not in anterior:
        anterior[novo] = estado
        fila.append(novo)
  return None
```

```python
from jarros import jogadas, medir


def test_seis_jogadas():
  esperado = {(5, 1), (2, 3), (0, 1), (2, 0), (0, 3), (3, 0)}
  assert set(jogadas((2, 1), (5, 3))) == esperado


def test_despejar_so_o_que_cabe():
  assert (2, 3) in jogadas((5, 0), (5, 3))
  assert (5, 1) in jogadas((3, 3), (5, 3))


def test_quatro_litros():
  estados = medir(4, (5, 3))
  assert len(estados) - 1 == 6
  assert estados[0] == (0, 0)
  assert 4 in estados[-1]
  for estado, novo in zip(estados, estados[1:]):
    assert novo in jogadas(estado, (5, 3))


def test_uma_jogada():
  assert medir(3, (5, 3)) == [(0, 0), (0, 3)]


def test_impossivel():
  assert [n for n in range(1, 7) if medir(n, (6, 4)) is None] == [1, 3, 5]
```

São 6 jogadas. Uma solução passa por `(5, 0)`, `(2, 3)`, `(2, 0)`, `(0, 2)`, `(5, 2)` e `(4, 3)`.

Com 6 e 4 litros, não consegues medir 1, 3 nem 5. Só entram e saem quantidades pares.

A pesquisa acaba porque há poucos estados, no máximo 7 × 5 neste caso, e nenhum entra duas vezes na fila. Algumas jogadas deixam tudo na mesma, como esvaziar um jarro vazio. `anterior` também as ignora.

</details>

</details>
