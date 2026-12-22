# 11 · Dicionários, tuplos e contagem de frequências

*Semana 06 · Aula A · 90 min*

Numa lista, chegas a cada valor pela posição. Hoje vais guardar valores com um nome. Assim contas palavras, agrupas ficheiros e fazes a classificação de um campeonato sem procurares índices.

Clica em **Começar**. Abre os ficheiros desta aula em `semana06/a`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Procura pela chave · 5 min

Um **dicionário** guarda pares de **chave** e **valor**. A chave ocupa o lugar do índice. `{}` é o dicionário vazio e `del d[k]` retira a chave `k`.

```python
>>> precos = {"sumo": 2, "bolo": 1}
```

Prevê e executa pela ordem.

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `precos["pão"] = 1` | | |
| `precos["sumo"] = 3` | | |
| `len(precos)` | | |
| `1 in precos` | | |
| `precos[0]` | | |
| `{7: "Eva"}["7"]` | | |

`precos.keys()` dá só as chaves e `precos.values()` só os valores. Escreve uma expressão que diga se algum produto custa 1 €. ____________________

<details><summary>Consultar dica</summary>

Numa lista, `lista[5] = 1` dava erro se a posição não existisse. Aqui, a segunda linha cria um par ou muda um que já existe? E o `in`, procura nas chaves ou nos valores?

<details><summary>Ver solução</summary>

As duas primeiras linhas não mostram nada. As outras dão `3`, `False`, `KeyError` e `KeyError`.

Atribuir um valor a uma chave nova cria um par. Atribuir a uma chave que já existe troca o valor. Por isso há três pares e não quatro. `in` e os parênteses retos procuram nas chaves. Um dicionário não tem posições e 0 não é uma chave.

O número `7` e o texto `"7"` são chaves diferentes. É um erro frequente com `input` e `split`, que dão sempre texto.

```python
>>> 1 in precos.values()
```

Raramente precisas de `keys`, porque `in` e `for` já usam as chaves.

</details>

</details>

## 2. Troca duas listas por um dicionário · 5 min

`placar.py` tem os nomes numa lista e os pontos noutra. A Eva sai do jogo e a Ana ganha 5 pontos. Prevê e executa.

| Pessoa | Devia ter | Mostra |
| --- | --- | --- |
| Rui | | |
| Ana | | |

O que falta em `sair`? ____________________

Reescreve o programa só com o dicionário `{"Eva": 12, "Rui": 9, "Ana": 15}`. As funções recebem `placar` no lugar das duas listas. `for nome in placar` percorre as chaves.

Por que razão este erro já não pode acontecer?

___

<details><summary>Consultar dica</summary>

Escreve as duas listas, uma por baixo da outra, depois de a Eva sair. Quem ficou com os 12 pontos? Com um dicionário, quantas instruções são precisas para retirar o nome e os pontos?

<details><summary>Ver solução</summary>

O Rui devia ter 9 e aparece com 12. A Ana devia ter 20 e aparece com 14. `sair` retira o nome e esquece-se dos pontos. A partir daí, cada nome fica com os pontos de quem estava antes. O programa não dá erro. `zip` para na lista mais curta e deixa de fora os 15 pontos da Ana.

```python
def ganhar(placar, nome, valor):
  """Soma pontos a uma pessoa que está no jogo."""
  placar[nome] += valor


def sair(placar, nome):
  """Retira uma pessoa do jogo."""
  del placar[nome]


if __name__ == "__main__":
  placar = {"Eva": 12, "Rui": 9, "Ana": 15}
  sair(placar, "Eva")
  ganhar(placar, "Ana", 5)
  for nome in placar:
    print(nome, placar[nome])
```

Agora o nome e os pontos entram e saem juntos. Tal como as listas, os dicionários são mutáveis. As funções alteram o que recebem e não devolvem nada.

</details>

</details>

## 3. Conta as palavras de um texto · 10 min

`d.get(k, 0)` devolve o valor da chave `k` ou 0, se ela faltar. `d.get(k)` devolve `None` nesse caso. `d.items()` dá os pares pela ordem em que as chaves entraram.

```python
for nome, pontos in {"Rui": 9, "Ana": 20}.items():
  print(nome, pontos)
```

As duas funções de `frequencias.py` não distinguem maiúsculas de minúsculas.

1. Em `contar(texto)`, separa as palavras com `lower().split()` e escreve `frequencias[palavra] += 1` no ciclo. Em que palavra para o programa? ____ Corrige com `get`.
2. Os quatro testes de `test_frequencias.py` passam. No entanto, `mais_frequente` está errada. Descobre um texto que o mostre, junta o teste e corrige a função.
3. Num empate, ganha a palavra que apareceu primeiro. Escreve um teste em que ela não seja também a primeira por ordem alfabética.

Que palavra devolvia sempre a versão inicial? ______________________________

<details><summary>Consultar dica</summary>

`x += 1` lê primeiro o valor de `x`. Que valor tem uma palavra que nunca apareceu? Para o passo 2, segue `melhor` e `maximo` com `"b b a"`. Qual das duas variáveis nunca muda?

<details><summary>Ver solução</summary>

O programa para em `"um"`, a primeira palavra, com `KeyError`. Para somar 1 é preciso ler um valor que ainda não existe.

```python
def contar(texto):
  """Devolve um dicionário com o número de ocorrências de cada palavra."""
  frequencias = {}
  for palavra in texto.lower().split():
    frequencias[palavra] = frequencias.get(palavra, 0) + 1
  return frequencias


def mais_frequente(texto):
  """Devolve a palavra mais frequente ou None se não houver palavras."""
  melhor = None
  maximo = 0
  for palavra, n in contar(texto).items():
    if n > maximo:
      melhor = palavra
      maximo = n
  return melhor
```

```python
def test_mais_repetida_no_inicio():
  assert mais_frequente("b b a") == "b"


def test_empate():
  assert mais_frequente("z a") == "z"


def test_contar_texto_vazio():
  assert contar("  ") == {}
```

Sem atualizar `maximo`, a condição compara sempre com 0. A função devolvia a última palavra **nova** do texto. Nos testes entregues, essa era também a mais frequente. Com `>=` em vez de `>`, o teste do empate falha, porque ganha a última das empatadas.

</details>

</details>

## 4. Descobre o que o get esconde · 10 min

Um bar tem o preçário num dicionário. Os três testes de `test_bar.py` passam e as duas funções de `bar.py` estão erradas.

1. Quanto cobra `conta(["sumo", "bolos"], precos)`? ____ Se algum produto não estiver no preçário, a função deve devolver `None`. Escreve o teste e corrige.
2. Testa `disponiveis` com um produto esgotado. `dict(precos)` cria um dicionário novo com os mesmos pares. Que erro aparece? ____________
3. Uma **compreensão de dicionário** tem `chave: valor` à esquerda.

```python
caros = {nome: preco for nome, preco in precos.items() if preco > 1}
```

Reescreve `disponiveis` com uma compreensão. Confirma também que o preçário recebido não muda.

Por que serve `get(..., 0)` para contar palavras e não para somar preços?

___

<details><summary>Consultar dica</summary>

Faz a pergunta com `in` antes de ires buscar o preço. Tem cuidado com produtos que custam 0. No passo 2, recorda o que acontecia na ficha 9 quando retiravas elementos da lista que o `for` estava a percorrer.

<details><summary>Ver solução</summary>

Cobra 2. O produto mal escrito fica de graça e ninguém repara. Com um produto esgotado, aparece `RuntimeError`. Uma lista salta elementos em silêncio, mas um dicionário dá erro se o número de chaves mudar durante o ciclo.

```python
def conta(pedido, precos):
  """Devolve o total ou None se faltar um produto no preçário."""
  total = 0
  for produto in pedido:
    if produto not in precos:
      return None
    total += precos[produto]
  return total


def disponiveis(precos, esgotados):
  """Devolve um preçário novo sem os produtos esgotados."""
  return {nome: preco for nome, preco in precos.items() if nome not in esgotados}
```

```python
def test_produto_desconhecido():
  assert conta(["sumo", "bolos"], precos) is None


def test_produto_gratis():
  assert conta(["água", "sumo"], {"água": 0, "sumo": 2}) == 2


def test_um_esgotado():
  assert disponiveis(precos, ["bolo"]) == {"sumo": 2, "sopa": 3}


def test_precario_recebido_fica_igual():
  recebido = {"sumo": 2, "bolo": 1}
  disponiveis(recebido, ["bolo"])
  assert recebido == {"sumo": 2, "bolo": 1}
```

Uma palavra que ainda não apareceu tem mesmo 0 ocorrências. Um produto que não está no preçário não custa 0. Só uses um valor por omissão quando ele for a resposta certa. Num `KeyError`, a dica do tpy sugere `d.get(...)`. Antes de a seguires, vê se a chave não está apenas mal escrita.

Com `if not precos.get(produto)`, um produto grátis passava por desconhecido.

</details>

</details>

## 5. Agrupa sem perder ficheiros · 10 min

O valor de uma chave pode ser uma lista. Queres saber que ficheiros de uma pasta têm cada extensão. `grupos.py` tem duas tentativas erradas. `dict.fromkeys(chaves, valor)` cria um dicionário com essas chaves e dá o mesmo valor a todas.

| Função | Previsão | Resultado |
| --- | --- | --- |
| `agrupar_a` | | |
| `agrupar_b` | | |

1. Na consola, guarda os dois resultados em variáveis e compara-os em **Caixas**. Explica cada erro.

___

2. Escreve `agrupar(ficheiros)` para quaisquer extensões. Os testes, em `test_grupos.py`, têm de passar na tua função e de falhar em cada uma das tentativas.

Em que pastas acerta `agrupar_a`? ______________________________

<details><summary>Consultar dica</summary>

Quando aparece o segundo `png`, o que acontece à lista que já lá estava? Em `agrupar_b`, quantas listas existem? Recorda a ficha 10. Na tua função, há duas situações. A chave já existe ou ainda não.

<details><summary>Ver solução</summary>

```text
a {'png': ['mapa.png'], 'txt': ['notas.txt']}
b {'png': ['foto.png', 'notas.txt', 'mapa.png'], 'txt': ['foto.png', 'notas.txt', 'mapa.png']}
```

`agrupar_a` põe uma lista nova em cada volta e apaga a anterior. Perde `foto.png` sem avisar. Em `agrupar_b` só há uma lista, com duas chaves a apontar para ela.

```python
def agrupar(ficheiros):
  """Devolve, para cada extensão, a lista dos seus ficheiros."""
  grupos = {}
  for ficheiro in ficheiros:
    chave = extensao(ficheiro)
    if chave not in grupos:
      grupos[chave] = []
    grupos[chave].append(ficheiro)
  return grupos
```

```python
from grupos import agrupar


def test_extensao_repetida():
  assert agrupar(["foto.png", "mapa.png"]) == {"png": ["foto.png", "mapa.png"]}


def test_listas_separadas():
  assert agrupar(["foto.png", "notas.txt"]) == {"png": ["foto.png"], "txt": ["notas.txt"]}


def test_pasta_vazia():
  assert agrupar([]) == {}
```

`agrupar_a` só falha no primeiro teste. Acerta sempre que não há duas extensões iguais. `agrupar_b` falha nos três, e com um `.pdf` dava `KeyError`. Na tua função, o `[]` dentro do ciclo cria uma lista nova para cada chave.

</details>

</details>

## 6. Junta valores num tuplo · 5 min

Um **tuplo** guarda valores por ordem, como uma lista, mas é imutável. O que o cria é a vírgula. `x, y = ponto` **desempacota** o tuplo em duas variáveis.

```python
>>> ponto = (4, 7)
```

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `ponto[0] = 5` | | |
| `(3)` | | |
| `(3,)` | | |
| `x, y = ponto` | | |
| `x, y = y, x` | | |
| `x` | | |

`divmod(200, 60)` divide e devolve um tuplo com o quociente e o resto. O que dá `divmod(200, 60) + 1`? ____________ Guarda as horas e os minutos em duas variáveis, numa só linha. ____________________

<details><summary>Consultar dica</summary>

Os parênteses sozinhos só agrupam uma conta. Em `x, y = y, x`, o Python calcula primeiro tudo o que está à direita. Quantos valores estão à direita do `=` na última pergunta?

<details><summary>Ver solução</summary>

A primeira linha dá `TypeError`. A segunda dá `3`, que é um número, e a terceira dá `(3,)`, um tuplo com um elemento. As duas atribuições não mostram nada e `x` vale `7`.

`x, y = y, x` troca dois valores sem a variável extra da ficha 1.

`divmod(200, 60) + 1` dá `TypeError`, porque não se soma um número a um tuplo.

```python
>>> horas, minutos = divmod(200, 60)
```

`horas` vale 3 e `minutos` vale 20. O número de variáveis à esquerda tem de ser igual ao número de valores. Se não for, aparece `ValueError`.

</details>

</details>

## 7. Segue um robô aspirador · 10 min

O robô começa em `(0, 0)`. Cada letra do percurso move-o uma casa. `N` soma 1 a `y` e `S` subtrai 1. `E` soma 1 a `x` e `O` subtrai 1.

Só um valor imutável pode ser chave, como um número, um texto ou um tuplo deles. O Python chama-lhe *hashable*. O que dá `{[0, 0]: 1}`? ____________

Em `robo.py`, um ficheiro novo, escreve `aspirar(percurso)`. Devolve **dois** valores com `return a, b`, que cria um tuplo. São a posição final e um dicionário com o número de passagens por cada casa. A partida conta como uma passagem.

1. Guarda num dicionário o movimento de cada letra, como `"N": (0, 1)`, em vez de usares quatro `if`. Cria-o fora da função com o nome `MOVIMENTOS`. As maiúsculas indicam uma **constante**, um valor global que nenhuma função altera.
2. Em `test_robo.py`, testa um percurso vazio, as quatro letras e um regresso a uma casa. Junta um percurso teu. Que erro revela? ____________________

Alguém quis usar a chave `str(x) + str(y)`. Que duas casas se confundiam? ____________________

<details><summary>Consultar dica</summary>

Guarda `x` e `y` em duas variáveis. Em cada volta, vai buscar o movimento da letra e desempacota-o. Contar passagens é igual a contar palavras, mas a chave é `(x, y)`. No fim, experimenta casas com números de dois algarismos.

<details><summary>Ver solução</summary>

Uma lista como chave dá `TypeError`, com a mensagem `unhashable type`. Se a chave mudasse depois de guardada, o dicionário deixava de a encontrar. Um tuplo que contenha uma lista também não serve.

```python
MOVIMENTOS = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "O": (-1, 0)}


def aspirar(percurso):
  """Devolve a posição final e as passagens por cada casa."""
  x, y = 0, 0
  passagens = {(0, 0): 1}
  for letra in percurso:
    dx, dy = MOVIMENTOS[letra]
    x += dx
    y += dy
    passagens[(x, y)] = passagens.get((x, y), 0) + 1
  return (x, y), passagens
```

```python
from robo import aspirar


def test_percurso_vazio():
  assert aspirar("") == ((0, 0), {(0, 0): 1})


def test_as_quatro_letras():
  posicao, passagens = aspirar("NNNEESO")
  assert posicao == (1, 2)
  assert passagens[(2, 2)] == 1


def test_casas_repetidas():
  posicao, passagens = aspirar("NSN")
  assert passagens == {(0, 0): 2, (0, 1): 2}
```

Na ficha 3 retiraste uma variável global, porque o valor dela mudava entre chamadas. Uma constante não muda e não tem esse problema.

O teste das quatro letras falha se dois movimentos estiverem trocados. O das casas repetidas falha se cada passagem apagar a anterior ou se a partida não contar.

`aspirar("NS")[(0, 1)]` daria `TypeError`, porque a função devolve um tuplo e não o dicionário. Desempacota primeiro.

As casas `(1, 11)` e `(11, 1)` dariam a mesma chave, `"111"`. Com números de um só algarismo não há confusão, e um teste com um percurso curto não mostrava o erro.

</details>

</details>

## 8. Ordena com um critério teu · 10 min

`sorted`, `max` e `min` aceitam uma função em `key`. Comparam o que ela devolve para cada elemento, e não o próprio elemento. `lambda par: par[1]` é uma função sem nome, igual a `segundo`, de `votos.py`. Executa esse ficheiro. Cada par de `items()` é um tuplo.

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `sorted(votos)` | | |
| `max(votos)` | | |
| `min(votos, key=lambda nome: votos[nome])` | | |
| `sorted(votos.items(), key=segundo)` | | |

Escreve a expressão que dá o nome mais votado. ____________________

1. Os tuplos comparam-se da esquerda para a direita. Só um empate leva ao valor seguinte. Em `frequencias.py`, escreve `ranking(texto)`, que devolve os pares `(palavra, n)`, da palavra mais frequente para a menos. Os empates ficam por ordem alfabética. Usa uma `lambda` e testa. Por que não chega `reverse=True`, que inverte todos os critérios? ____________________
2. `Counter(lista)`, do módulo `collections`, conta como a tua função. Num teste, compara `contar` com `Counter`. `Counter(lista).most_common(2)` dá os dois pares mais frequentes. Em que textos difere de `ranking(texto)[:2]`? ____________________

<details><summary>Consultar dica</summary>

Percorrer um dicionário dá só as chaves. No `ranking`, a `lambda` pode devolver um tuplo com os dois critérios. O número tem de ficar por ordem decrescente. O que muda na ordem dos números se lhes trocares o sinal?

<details><summary>Ver solução</summary>

```text
['Ilha', 'Mar', 'Onda', 'Sol']
'Sol'
'Onda'
[('Onda', 2), ('Mar', 2), ('Sol', 3), ('Ilha', 5)]
```

`max(votos)` dá a última chave por ordem alfabética. O nome mais votado, `'Ilha'`, obtém-se com `max(votos, key=lambda nome: votos[nome])`. Num empate, `min` e `max` dão o primeiro que encontram e `sorted` conserva a ordem que os pares já tinham.

```python
def ranking(texto):
  """Devolve os pares (palavra, n) por frequência e depois por ordem alfabética."""
  return sorted(contar(texto).items(), key=lambda par: (-par[1], par[0]))
```

```python
from collections import Counter
from frequencias import contar, mais_frequente, ranking


def test_igual_a_counter():
  assert contar("Mar sol mar") == Counter(["mar", "sol", "mar"])


def test_ranking():
  assert ranking("sol ilha mar mar") == [("mar", 2), ("ilha", 1), ("sol", 1)]
```

Com o tuplo `(n, palavra)`, `reverse=True` põe o maior primeiro, mas também inverte a ordem alfabética dos empates. O sinal menos só inverte os números.

`most_common` conserva, nos empates, a ordem em que as palavras apareceram. Com `"sol mar"`, `Counter` dá `sol` primeiro e `ranking` dá `mar`. Num programa teu, usa `Counter`. Já sabes o que ele faz.

</details>

</details>

## 9. Escolhe a estrutura · 5 min

Escolhe entre lista, tuplo e dicionário.

| Dados | Estrutura | Razão |
| --- | --- | --- |
| Documentos à espera da impressora | | |
| Quantidade de vermelho, verde e azul de um píxel | | |
| Dono de cada cacifo ocupado, de 1 a 500 | | |
| Temperatura a cada hora, das 0 às 23 | | |
| Pessoa sentada em cada lugar de um cinema, com fila e número | | |

O valor de uma chave também pode ser outro dicionário.

```python
>>> salas = {"A1": {"lugares": 30, "piso": 1}}
```

Escreve a instrução que acrescenta 5 lugares à sala A1. ____________________

<details><summary>Consultar dica</summary>

Pergunta como vais procurar cada valor. É pela ordem ou por um nome? Pergunta também se os dados mudam. Na sala, escolhe primeiro a sala e depois a informação, como na tabela da chuva da ficha 9.

<details><summary>Ver solução</summary>

Os documentos pedem uma lista, porque a ordem conta e a fila cresce e encolhe. O píxel pede um tuplo, com três valores fixos em que cada posição tem um significado. Os cacifos pedem um dicionário, com o número como chave. Só guardas os que têm dono.

As temperaturas pedem uma lista. As horas vão de 0 a 23, sem falhas, e já são os índices. Os lugares do cinema pedem um dicionário com o tuplo `(fila, número)` como chave.

```python
>>> salas["A1"]["lugares"] += 5
```

Se te enganares e escreveres `salas["A1"]["lugar"] = 35`, não há erro. Ficas com uma chave a mais e os 30 lugares não mudam.

</details>

</details>

## 10. Faz a classificação de um campeonato · 20 min

O programa lê um resultado por linha até receber uma linha vazia. Uma vitória vale 3 pontos, um empate 1 e uma derrota 0.

```text
Jogo? Raias 1-0 Linces
Jogo? Linces 4-1 Corvos
Jogo? Corvos 2-1 Raias
Jogo?
1. Linces, pontos = 3, diferença = 2
2. Raias, pontos = 3, diferença = 0
3. Corvos, pontos = 3, diferença = -2
```

- A diferença é o número de golos marcados menos o de sofridos.
- Ficam primeiro as equipas com mais pontos. Com os mesmos pontos, decide a maior diferença. Se também for igual, decide a ordem alfabética.
- Aparecem todas as equipas que jogaram, mesmo com 0 pontos.
- O nome de uma equipa é uma só palavra. Os golos são inteiros não negativos. O programa ignora as linhas com outro formato.

Escolhe os nomes dos ficheiros. Usa várias funções pequenas, com docstrings. Só o programa principal usa `input` e `print`. Decide primeiro que estrutura guarda a classificação.

| Função e parâmetros | O que devolve ou altera | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Inclui um empate resolvido por cada critério.

Alguém só junta uma equipa ao dicionário quando ela ganha pontos e ignora as derrotas anteriores. O que muda no exemplo? E que equipas nunca apareciam?

___

- [ ] Experimentei uma linha vazia logo no início, `Raias 2-1`, `Raias 2-x Linces` e `Raias 2 Linces`. O programa nunca terminou com um erro.

<details><summary>Consultar dica</summary>

Cada linha altera duas equipas. Uma função que atualiza **uma** equipa pode ser chamada duas vezes, com os golos trocados. Antes de somares, garante que a equipa já está no dicionário, como em `agrupar`. Para ordenar, uma função com nome lê-se melhor do que uma `lambda` com três critérios.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `campeonato.py`. A classificação é um dicionário em que o valor de cada equipa é outro dicionário.

```python
def separar(linha):
  """Devolve (casa, golos, golos, fora) ou None se a linha não servir."""
  partes = linha.split()
  if len(partes) != 3:
    return None
  golos = partes[1].split("-")
  if len(golos) != 2 or not golos[0].isdigit() or not golos[1].isdigit():
    return None
  return partes[0], int(golos[0]), int(golos[1]), partes[2]


def registar(tabela, equipa, marcados, sofridos):
  """Soma à tabela o resultado de um jogo de uma equipa."""
  if equipa not in tabela:
    tabela[equipa] = {"pontos": 0, "diferença": 0}
  if marcados > sofridos:
    tabela[equipa]["pontos"] += 3
  elif marcados == sofridos:
    tabela[equipa]["pontos"] += 1
  tabela[equipa]["diferença"] += marcados - sofridos


def criterio(par):
  """Devolve os valores que ordenam um par (equipa, dados)."""
  equipa, dados = par
  return -dados["pontos"], -dados["diferença"], equipa


def classificacao(linhas):
  """Devolve os pares (equipa, dados), da primeira para a última."""
  tabela = {}
  for linha in linhas:
    jogo = separar(linha)
    if jogo:
      casa, golos_casa, golos_fora, fora = jogo
      registar(tabela, casa, golos_casa, golos_fora)
      registar(tabela, fora, golos_fora, golos_casa)
  return sorted(tabela.items(), key=criterio)


if __name__ == "__main__":
  linhas = []
  linha = input("Jogo? ")
  while linha:
    linhas.append(linha)
    linha = input("Jogo? ")
  for lugar, par in enumerate(classificacao(linhas), start=1):
    equipa, dados = par
    pontos = dados["pontos"]
    diferenca = dados["diferença"]
    print(f"{lugar}. {equipa}, pontos = {pontos}, diferença = {diferenca}")
```

Estes são os testes, em `test_campeonato.py`.

```python
from campeonato import classificacao, registar, separar


def nomes(linhas):
  """Devolve só os nomes das equipas, por ordem."""
  return [par[0] for par in classificacao(linhas)]


def test_linha_certa():
  assert separar(" Raias  10-0 Linces") == ("Raias", 10, 0, "Linces")


def test_partes_a_menos_e_a_mais():
  assert separar("Raias 2-1") is None
  assert separar("Raias 2-1 Linces Corvos") is None


def test_golos_invalidos():
  assert separar("Raias 2 Linces") is None
  assert separar("Raias 2-1-0 Linces") is None
  assert separar("Raias x-1 Linces") is None
  assert separar("Raias 2-x Linces") is None


def test_soma_jogos_da_mesma_equipa():
  tabela = {}
  registar(tabela, "Raias", 3, 1)
  registar(tabela, "Raias", 2, 2)
  registar(tabela, "Raias", 0, 1)
  assert tabela == {"Raias": {"pontos": 4, "diferença": 1}}


def test_mais_pontos():
  assert nomes(["A 9-0 B", "C 1-0 D", "C 1-0 D"]) == ["C", "A", "D", "B"]


def test_empate_em_pontos():
  assert nomes(["A 1-0 B", "C 3-0 D"]) == ["C", "A", "B", "D"]


def test_empate_em_tudo():
  assert nomes(["B 1-1 A"]) == ["A", "B"]


def test_linha_invalida_pelo_meio():
  assert nomes(["A 1-0 B", "A B", "C 0-0 D"]) == ["A", "C", "D", "B"]


def test_sem_jogos():
  assert classificacao([]) == []
```

As equipas que perderam todos os jogos nunca apareciam. No exemplo aparecem as três, mas a derrota dos Linces e a dos Corvos, antes da primeira vitória, não contavam. As diferenças passavam a 3 e 1, e os Corvos ficavam à frente das Raias.

`criterio` usa o sinal menos nos dois números. Com `reverse=True`, os nomes empatados ficavam por ordem alfabética inversa.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Junta os anagramas · 10 min

`amor` e `roma` são anagramas. Têm as mesmas letras por outra ordem. Em `anagramas.py`, escreve `anagramas(palavras)`, que devolve uma lista com os grupos de duas ou mais palavras. Os grupos e as palavras ficam pela ordem em que aparecem. `["amor", "sol", "roma", "ramo"]` dá `[["amor", "roma", "ramo"]]`.

Encontra uma chave que seja igual para todas as palavras de um grupo. O que devolve `sorted("roma")`? Esse valor pode ser uma chave? `tuple(lista)` cria um tuplo com os elementos de uma lista.

Alguém usou como chave a soma das posições das letras no alfabeto. Que dois textos curtos se confundem?

___

<details><summary>Consultar dica</summary>

Agrupa as palavras como fizeste com os ficheiros. Só muda a chave. No fim, percorre os valores do dicionário e fica com os grupos que têm mais do que um elemento.

<details><summary>Ver solução</summary>

`sorted("roma")` devolve `['a', 'm', 'o', 'r']`. É uma lista e não pode ser chave. O tuplo com as mesmas letras já pode. Também servia o texto `"".join(sorted(palavra))`.

```python
def anagramas(palavras):
  """Devolve os grupos de duas ou mais palavras com as mesmas letras."""
  grupos = {}
  for palavra in palavras:
    chave = tuple(sorted(palavra))
    if chave not in grupos:
      grupos[chave] = []
    grupos[chave].append(palavra)
  return [grupo for grupo in grupos.values() if len(grupo) > 1]
```

```python
from anagramas import anagramas


def test_um_grupo():
  assert anagramas(["amor", "sol", "roma", "ramo"]) == [["amor", "roma", "ramo"]]


def test_dois_grupos():
  assert anagramas(["sol", "amor", "los", "roma"]) == [["sol", "los"], ["amor", "roma"]]


def test_letras_repetidas():
  assert anagramas(["asa", "as"]) == []


def test_mesma_soma():
  assert anagramas(["ad", "bc"]) == []


def test_sem_palavras():
  assert anagramas([]) == []
```

Com a soma das posições, `ad` dá 1 + 4 e `bc` dá 2 + 3. As duas ficam no mesmo grupo. Uma chave tem de ser igual quando o grupo é o mesmo e **diferente** quando não é.

</details>

</details>

### B. Calcula a média de cada curso · 10 min

Uma lista de dicionários representa uma tabela. Cada dicionário é uma linha, com as mesmas chaves.

```python
pauta = [
  {"nome": "Eva", "curso": "Física", "nota": 14},
  {"nome": "Ana", "curso": "Química", "nota": 10},
  {"nome": "Rui", "curso": "Física", "nota": 17},
]
```

Em `medias.py`, escreve duas funções e os testes.

- `medias(pauta)` devolve um dicionário com a nota média de cada curso.
- `melhores(pauta)` devolve os nomes, da nota mais alta para a mais baixa. Os empates ficam por ordem alfabética.

Alguém guardou só a média e, em cada nota nova, fez `(media + nota) / 2`. O exemplo dá certo. Que notas mostram o erro?

___

<details><summary>Consultar dica</summary>

Uma média precisa da soma e da quantidade. Se agrupares primeiro as notas de cada curso numa lista, `sum` e `len` fazem o resto. Para `melhores`, a função em `key` recebe um dicionário inteiro.

<details><summary>Ver solução</summary>

```python
def medias(pauta):
  """Devolve a nota média de cada curso."""
  notas = {}
  for linha in pauta:
    curso = linha["curso"]
    if curso not in notas:
      notas[curso] = []
    notas[curso].append(linha["nota"])
  return {curso: sum(lista) / len(lista) for curso, lista in notas.items()}


def melhores(pauta):
  """Devolve os nomes, da nota mais alta para a mais baixa."""
  ordenada = sorted(pauta, key=lambda linha: (-linha["nota"], linha["nome"]))
  return [linha["nome"] for linha in ordenada]
```

```python
from medias import medias, melhores

pauta = [
  {"nome": "Eva", "curso": "Física", "nota": 14},
  {"nome": "Ana", "curso": "Química", "nota": 10},
  {"nome": "Rui", "curso": "Física", "nota": 17},
]


def test_dois_cursos():
  assert medias(pauta) == {"Física": 15.5, "Química": 10}


def test_tres_notas_no_mesmo_curso():
  tres = pauta + [{"nome": "Gil", "curso": "Física", "nota": 11}]
  assert medias(tres)["Física"] == 14


def test_pauta_vazia():
  assert medias([]) == {}


def test_melhores():
  assert melhores(pauta) == ["Rui", "Eva", "Ana"]


def test_empate():
  empate = [{"nome": "Rui", "nota": 12}, {"nome": "Eva", "nota": 12}]
  assert melhores(empate) == ["Eva", "Rui"]
```

Com 14, 17 e 11, a média certa é 14. A outra versão calcula 15.5 e depois `(15.5 + 11) / 2`, que dá 13.25. A última nota pesa tanto como todas as anteriores juntas. Com uma ou duas notas por curso, as duas versões dão o mesmo.

</details>

</details>

### C. Sugere a palavra seguinte · 15 min

O teclado do telemóvel sugere a palavra que mais vezes veio a seguir à última que escreveste. Em `sugestoes.py`, escreve duas funções.

- `aprender(texto)` devolve um dicionário de dicionários. `"o mar e o sol e o mar"` dá `{"o": {"mar": 2, "sol": 1}, "mar": {"e": 1}, "e": {"o": 2}, "sol": {"e": 1}}`. Não distingue maiúsculas de minúsculas.
- `sugerir(modelo, palavra)` devolve a palavra que mais vezes veio a seguir, ou `None` se não conhecer nenhuma. Num empate, escolhe a que apareceu primeiro.

Testa-as. No programa principal, aprende um texto teu, começa numa palavra e mostra dez sugestões seguidas, cada uma a partir da anterior. Para se não houver sugestão.

Por que razão as sugestões acabam quase sempre por se repetir em círculo?

___

<details><summary>Consultar dica</summary>

`zip(palavras, palavras[1:])` dá cada palavra com a seguinte. É uma contagem dentro de outro dicionário. Antes de contar, garante que a palavra já tem o seu dicionário. Em `sugerir`, `max` precisa de uma `key` e de pelo menos um elemento.

<details><summary>Ver solução</summary>

```python
def aprender(texto):
  """Devolve, para cada palavra, quantas vezes veio cada uma a seguir."""
  palavras = texto.lower().split()
  modelo = {}
  for atual, seguinte in zip(palavras, palavras[1:]):
    if atual not in modelo:
      modelo[atual] = {}
    modelo[atual][seguinte] = modelo[atual].get(seguinte, 0) + 1
  return modelo


def sugerir(modelo, palavra):
  """Devolve a palavra mais frequente a seguir a esta ou None."""
  if palavra not in modelo:
    return None
  seguintes = modelo[palavra]
  return max(seguintes, key=lambda candidata: seguintes[candidata])


if __name__ == "__main__":
  modelo = aprender("o mar e o sol e o mar e a lua")
  palavra = "sol"
  for vez in range(10):
    palavra = sugerir(modelo, palavra)
    if palavra is None:
      break
    print(palavra)
```

```python
from sugestoes import aprender, sugerir


def test_exemplo():
  esperado = {"o": {"mar": 2, "sol": 1}, "mar": {"e": 1}, "e": {"o": 2}, "sol": {"e": 1}}
  assert aprender("O mar e o sol e o mar") == esperado


def test_texto_curto():
  assert aprender("") == {}
  assert aprender(" mar ") == {}


def test_mais_frequente():
  assert sugerir(aprender("o sol o mar o mar"), "o") == "mar"


def test_empate():
  assert sugerir(aprender("o sol o mar"), "o") == "sol"


def test_desconhecida():
  assert sugerir(aprender("o mar"), "mar") is None
```

Cada palavra dá sempre a mesma sugestão. Se as sugestões não pararem, alguma palavra tem de aparecer outra vez, porque o texto tem um número limitado de palavras. A partir daí, tudo se repete. O programa mostra `e`, `o`, `mar`, `e`, `o`, `mar` e continua.

</details>

</details>
