# 12 · Conjuntos e índices invertidos

*Semana 06 · Aula B · 90 min*

Numa lista contam a posição e as repetições. Num conjunto só interessa quem está e quem não está. Hoje vais comparar grupos de pessoas, retirar repetições e construir um índice que diz em que linhas aparece cada palavra.

Clica em **Começar**. Abre os ficheiros desta aula em `semana06/b`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Guarda cada valor uma só vez · 5 min

Um **conjunto** guarda valores sem repetições nem posições. Escreve-se `{1, 2}`, entre chavetas. `set(x)` cria um conjunto com os elementos de `x` e `set()` cria um conjunto vazio.

```python
>>> letras = set("ana")
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `len(letras)` | | |
| `letras == {"ana"}` | | |
| `letras[0]` | | |
| `type({})` | | |
| `len({(1, 2), (2, 1), (1, 2)})` | | |
| `{[1, 2]}` | | |

A variável `texto` guarda uma frase. Com um conjunto, escreve uma expressão que diga quantas palavras diferentes ela tem. ____________________

<details><summary>Consultar dica</summary>

Quais são os elementos de um texto? Para a última linha, recorda que valores podiam ser chaves de um dicionário. Os elementos de um conjunto seguem a mesma regra.

<details><summary>Ver solução</summary>

Os resultados são `2`, `False`, `TypeError`, `<class 'dict'>`, `2` e `TypeError`.

`set("ana")` percorre o texto e guarda as letras `a` e `n`. `{"ana"}` guarda um só elemento, o texto inteiro. Um conjunto não tem posições e por isso não tem índices.

`{}` já era o dicionário vazio. Para um conjunto vazio, escreve sempre `set()`.

Um tuplo pode ser elemento de um conjunto e uma lista não, porque pode mudar. `(1, 2)` e `(2, 1)` são tuplos diferentes.

```python
>>> texto = "Mar sol mar"
>>> len(set(texto.lower().split()))
```

</details>

</details>

## 2. Regista quem está no laboratório · 10 min

`add(x)` acrescenta um elemento. `update(x)` acrescenta todos os elementos de `x`. `discard(x)` e `remove(x)` retiram `x`.

```python
>>> sala = {"Eva", "Rui"}
```

Prevê e executa pela ordem. Consulta `sala` depois de cada linha.

| Instrução | Previsão | Elementos ou erro |
| --- | --- | --- |
| `sala.add("Rui")` | | |
| `sala.add("Ana", "Gil")` | | |
| `sala.update("Ivo")` | | |
| `sala.discard("Ana")` | | |
| `sala.remove("Ana")` | | |

O que fica em `sala` depois de `sala = sala.add("Ana")`? ____

Num ficheiro novo, `laboratorio.py`, escreve `presentes(movimentos)`. Recebe uma lista com entradas, como `"+Eva"`, e saídas, como `"-Eva"`. Devolve o conjunto de quem está lá dentro no fim. O leitor de cartões às vezes repete uma entrada ou não a regista.

Escreve os testes em `test_laboratorio.py`. Alguém usou uma lista, com `append` e `remove`. Que movimentos mostram os dois erros?

___

<details><summary>Consultar dica</summary>

Na tabela, pergunta o que são os elementos de `"Ivo"`. Na função, separa o sinal do nome com um índice e uma fatia. O que deve acontecer se sair alguém cuja entrada não ficou registada?

<details><summary>Ver solução</summary>

Este é o resultado de cada linha.

```text
Eva e Rui, sem mudança
TypeError
Eva, Rui, I, v, o
sem mudança
KeyError
```

`add` recebe um só elemento. `update` percorre o texto e junta letras soltas. Para juntar várias pessoas, usa `sala.update(["Ana", "Gil"])`. `discard` não faz nada se o elemento faltar e `remove` dá erro.

`add` altera o conjunto e devolve `None`, tal como `append`. `sala = sala.add("Ana")` perde o conjunto.

```python
def presentes(movimentos):
  """Devolve o conjunto de quem está no laboratório no fim."""
  dentro = set()
  for movimento in movimentos:
    nome = movimento[1:]
    if movimento[0] == "+":
      dentro.add(nome)
    else:
      dentro.discard(nome)
  return dentro
```

```python
from laboratorio import presentes


def test_entradas_e_saida():
  assert presentes(["+Eva", "+Rui", "-Eva"]) == {"Rui"}


def test_volta_a_entrar():
  assert presentes(["+Eva", "-Eva", "+Eva"]) == {"Eva"}


def test_entrada_repetida():
  assert presentes(["+Eva", "+Eva", "-Eva"]) == set()


def test_saida_sem_entrada():
  assert presentes(["-Eva", "+Rui"]) == {"Rui"}


def test_sem_movimentos():
  assert presentes([]) == set()
```

Com uma lista, `["+Eva", "+Eva", "-Eva"]` deixa a Eva lá dentro, porque `remove` só retira a primeira. `["-Eva"]` dá `ValueError`.

No último teste, `== {}` falhava. Um conjunto vazio não é igual a um dicionário vazio.

</details>

</details>

## 3. Traduz perguntas em operações · 10 min

`a | b` junta os dois conjuntos e `a & b` dá os elementos comuns. `a - b` dá os de `a` que não estão em `b`. `a ^ b` dá os que estão só num deles. `a <= b` diz se todos os de `a` estão em `b`.

```python
>>> inscritos = {"Ana", "Eva", "Gil", "Rui"}
>>> entregas = {"Eva", "Gil", "Ivo"}
>>> aprovados = {"Eva"}
```

Desenha três círculos e põe os cinco nomes no lugar certo. Responde pelo desenho e confirma na consola.

| Pergunta | Expressão | Resultado |
| --- | --- | --- |
| Quem se inscreveu e não entregou? | | |
| Quem entregou sem se inscrever? | | |
| Quantas pessoas há ao todo? | | |
| Todos os inscritos entregaram? | | |

Agora ao contrário. Um conjunto vazio conta como falso.

| Expressão | Pergunta | Resultado |
| --- | --- | --- |
| `(inscritos & entregas) - aprovados` | | |
| `inscritos ^ entregas` | | |
| `not (aprovados - inscritos)` | | |

`and` e `or` não dão erro entre conjuntos. O que dá `inscritos and entregas`? ____________________ E com `or`? ____________________ Porquê?

___

<details><summary>Consultar dica</summary>

Nas diferenças, a ordem conta. De que grupo retiras o outro? Para `and` e `or`, recorda o curto-circuito da ficha 5. `inscritos` conta como verdadeiro. Falta olhar para a direita?

<details><summary>Ver solução</summary>

```python
>>> inscritos - entregas
>>> entregas - inscritos
>>> len(inscritos | entregas)
>>> inscritos <= entregas
```

Dão Ana e Rui, Ivo, `5` e `False`. Somar `len(inscritos)` e `len(entregas)` dava 7, porque contava duas vezes a Eva e o Gil.

Na segunda tabela, as perguntas são estas.

```text
Quem se inscreveu, entregou e não foi aprovado?  Gil
Quem está só numa das duas listas?               Ana, Ivo, Rui
Todos os aprovados estão inscritos?              True
```

A última também se escreve `aprovados <= inscritos`.

`inscritos and entregas` dá `entregas`, com o Ivo, que não se inscreveu. `inscritos or entregas` dá `inscritos` e falta o Ivo. `and` e `or` só veem se um conjunto está vazio e devolvem um dos dois, sem os combinar. O resultado só está certo se todos os elementos do segundo estiverem no primeiro ou se o primeiro estiver vazio. É um erro difícil de ver, porque nada avisa.

</details>

</details>

## 4. Conserva a ordem de chegada · 10 min

Não podes contar com a ordem de um conjunto. Para o mostrares, usa `sorted(conjunto)`, que devolve uma lista ordenada. `list(x)` põe os elementos de `x` numa lista, pela ordem em que aparecem.

Numa prova de bicicleta, a antena da meta lê alguns dorsais mais do que uma vez. `chegada(leituras)`, em `meta.py`, passa nos três testes de `test_meta.py` e está errada.

1. Executa três vezes com **Ctrl+R**. O que muda? ____________________
2. Escreve um teste com números que falhe. Corrige a função com um ciclo e um conjunto `vistos`.
3. `dict.fromkeys(leituras)` cria um dicionário com as leituras como chaves. Reescreve a função com ele, num só `return`, e repete os testes.

Por que passavam os três testes? Por que não deves usar nomes no teste do passo 2?

___

<details><summary>Consultar dica</summary>

Conjuntos de números pequenos saem muitas vezes por ordem crescente. Que ordem de chegada seria diferente? Na função, o conjunto responde a «já vi este?» e uma lista guarda a ordem. No passo 3, por que ordem guarda um dicionário as suas chaves?

<details><summary>Ver solução</summary>

A linha dos dorsais fica igual. A ordem dos nomes muda quase sempre, porque o Python arruma os textos de outra forma em cada execução.

```python
def chegada(leituras):
  """Devolve as leituras sem repetições, pela ordem da primeira."""
  vistos = set()
  ordem = []
  for leitura in leituras:
    if leitura not in vistos:
      vistos.add(leitura)
      ordem.append(leitura)
  return ordem
```

```python
def test_ordem_de_chegada():
  assert chegada([3, 1, 3, 2]) == [3, 1, 2]
```

Nos testes entregues, os dorsais já chegavam por ordem crescente e o conjunto devolveu-os assim. `sorted(set(leituras))` também passava nos três.

Com nomes, a ordem muda entre execuções e o teste podia passar por acaso. Um teste que ora passa ora falha não serve para confirmar uma correção.

Esta é a versão curta.

```python
def chegada(leituras):
  """Devolve as leituras sem repetições, pela ordem da primeira."""
  return list(dict.fromkeys(leituras))
```

Um dicionário guarda as chaves pela ordem em que entraram e não as repete. Usa `set` quando a ordem não interessa.

</details>

</details>

## 5. Mede uma procura · 5 min

`timeit(f, number=100)` mede quantos segundos demoram 100 chamadas à função `f`. `tempos.py` procura 100 vezes um número que não existe e mostra o menor de cinco tempos.

Prevê que coluna muda menos de uma linha para a outra. Executa e regista os tempos.

| Quantos números | `x in lista` | `x in conjunto` | `x in set(lista)` |
| --- | --- | --- | --- |
| 100000 | | | |
| 1000 | | | |

Por que é a última coluna a mais lenta?

___

Muda `ALVO` para 0. Que coluna melhora e porquê? ____________________

<details><summary>Consultar dica</summary>

Quantas vezes é criado o conjunto em cada coluna? Lê a função `com_conversao`. Na última pergunta, em que posição da lista está o 0?

<details><summary>Ver solução</summary>

Os tempos dependem do computador. Compara as duas linhas da tabela. Com 100 vezes mais números, a procura na lista demora perto de 100 vezes mais e no conjunto demora quase o mesmo.

Numa lista, `in` compara os elementos um a um. Se o número faltar, vai até ao fim. Com `ALVO = 0`, encontra-o logo na primeira posição e a primeira coluna fica muito rápida. As outras não melhoram.

`set(lista)` percorre a lista toda e constrói um conjunto novo em cada procura. Se vais procurar muitas vezes, converte **uma vez**, antes do ciclo. No exercício anterior, `vistos` também só é criado uma vez.

</details>

</details>

## 6. Conta os pontos de um jogo de letras · 10 min

`{p.lower() for p in palavras}` é uma **compreensão de conjunto**. Dentro de `sum`, `max`, `any`, `all`, `sorted` ou `join`, podes escrever a compreensão sem `[ ]`. É uma **expressão geradora**. Dá os valores um a um, sem criar uma lista.

```python
>>> palavras = ["sol", "mar", "onda"]
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `sum(len(p) for p in palavras)` | | |
| `sum({len(p) for p in palavras})` | | |
| `sorted(len(p) for p in palavras)` | | |
| `any("z" in p for p in palavras)` | | |
| `len(p for p in palavras)` | | |

Num jogo, formas palavras com um conjunto de letras. Em `letras.py`, um ficheiro novo, escreve e testa duas funções. Usa compreensões e operações de conjuntos em vez de ciclos.

- `valida(palavra, letras)` diz se a palavra tem quatro letras ou mais e só usa letras do conjunto. Pode repeti-las.
- `pontos(palavras, letras)` soma os comprimentos das palavras válidas. `Sala` e `sala` são a mesma palavra e só contam uma vez.

Que palavras do teu teste apanham quem use `sum({...})` em `pontos`? ____________________

<details><summary>Consultar dica</summary>

Compara as duas primeiras linhas da tabela. Que comprimento desapareceu? Em `valida`, transforma a palavra num conjunto e escolhe uma operação do exercício 3. Em `pontos`, retira primeiro as palavras repetidas e só depois calcula os comprimentos.

<details><summary>Ver solução</summary>

Os resultados são `10`, `7`, `[3, 3, 4]`, `False` e `TypeError`. O conjunto dos comprimentos é `{3, 4}` e perde um dos 3. Uma expressão geradora não tem tamanho, porque ainda não calculou os valores.

```python
def valida(palavra, letras):
  """Diz se a palavra tem quatro letras ou mais e só usa as do conjunto."""
  return len(palavra) >= 4 and set(palavra) <= letras


def pontos(palavras, letras):
  """Soma os comprimentos das palavras válidas, sem repetições."""
  diferentes = {palavra.lower() for palavra in palavras}
  return sum(len(palavra) for palavra in diferentes if valida(palavra, letras))
```

```python
from letras import pontos, valida

LETRAS = set("salo")


def test_quatro_letras_chegam():
  assert valida("sala", LETRAS)


def test_palavra_curta():
  assert not valida("sol", LETRAS)


def test_todas_as_letras():
  assert valida("solas", LETRAS)


def test_letra_que_nao_existe():
  assert not valida("saldo", LETRAS)


def test_mesmo_comprimento():
  assert pontos(["sala", "solo"], LETRAS) == 8


def test_palavra_repetida():
  assert pontos(["Sala", "sala", "SALSA", "mar"], LETRAS) == 9


def test_sem_palavras():
  assert pontos([], LETRAS) == 0
```

`sala` e `solo` têm o mesmo comprimento. Com `sum({...})`, a função devolve 4 em vez de 8. Também podes escrever `all(c in letras for c in palavra)` em vez de `set(palavra) <= letras`.

</details>

</details>

## 7. Constrói um índice invertido · 10 min

No fim de alguns livros há um índice que vai de cada assunto às páginas em que aparece. Um **índice invertido** faz o mesmo com as palavras e as linhas de um texto. É um dicionário de conjuntos. `["Sol e mar", "Mar"]` dá `{"sol": {1}, "e": {1}, "mar": {1, 2}}`.

Em `indice.py`, completa `indexar(titulos)`. As linhas contam-se a partir de 1 e as maiúsculas não importam. Escreve primeiro os testes em `test_indice.py`.

| Teste | Esperado | Erro que revela |
| --- | --- | --- |
| A mesma palavra duas vezes numa linha | | |
| Uma linha vazia entre duas com texto | | |
| | | |

Alguém criou um só conjunto antes dos ciclos e usou-o para todas as palavras. O que devolve com `["lua", "", "sol"]`? ____________________

Com o teu índice, escreve uma expressão que dê a palavra presente em mais linhas. ____________________

<details><summary>Consultar dica</summary>

Precisas de dois ciclos, um dentro do outro. O de fora dá o número e o título, com `enumerate`. O de dentro percorre as palavras desse título. Quando uma palavra aparece pela primeira vez, ainda não tem conjunto.

<details><summary>Ver solução</summary>

```python
def indexar(titulos):
  """Devolve, para cada palavra, o conjunto dos números das suas linhas."""
  indice = {}
  for numero, titulo in enumerate(titulos, start=1):
    for palavra in titulo.lower().split():
      if palavra not in indice:
        indice[palavra] = set()
      indice[palavra].add(numero)
  return indice
```

```python
def test_repetida_na_mesma_linha():
  assert indexar(["Sol sol"]) == {"sol": {1}}


def test_linha_vazia_no_meio():
  assert indexar(["lua", "", "sol"]) == {"lua": {1}, "sol": {3}}
```

Com listas e `append` em vez de conjuntos e `add`, `sol` ficava com `[1, 1]` no primeiro teste. O segundo falha se retirares as linhas vazias antes de numerar, porque `sol` passa para a linha 2.

Com um só conjunto, o resultado é `{"lua": {1, 3}, "sol": {1, 3}}`. As duas chaves apontam para o mesmo conjunto. O `set()` tem de ficar dentro do `if`, para cada palavra ter o seu.

```python
>>> indice = indexar(["Sol e mar", "Mar"])
>>> max(indice, key=lambda palavra: len(indice[palavra]))
```

O tamanho de cada conjunto é o número de linhas e não o de ocorrências.

</details>

</details>

## 8. Pesquisa sem estragar o índice · 10 min

`pesquisar(indice, consulta)`, em `pesquisa.py`, devolve os números das linhas com **todas** as palavras da consulta. Os quatro testes de `test_pesquisa.py` passam.

1. Executa `pesquisa.py`. Na consola, pesquisa `"sol"` no mesmo `indice`. Devia dar ____________ e deu ____________.
2. `a & b` cria um conjunto novo. `a &= b` altera o próprio `a`. Desenha as setas durante a pesquisa. Como se estraga o índice?

___

3. Escreve um teste que falhe e corrige a função. O que têm em comum os quatro testes que não o apanharam? ____________________
4. Uma linha sem nenhuma palavra da consulta nunca pode aparecer. O que deve então devolver uma consulta vazia, e porquê? ____________________ Trata esse caso e testa-o.

Escreve uma expressão para as linhas com `sol`, `mar` ou ambas. ____________________ E para as que têm `sol` e não têm `mar`. ____________________

<details><summary>Consultar dica</summary>

`indice.get("sol", set())` devolve uma cópia do conjunto ou o próprio? Para o teste, faz duas pesquisas seguidas no mesmo índice. As duas expressões usam `indice["sol"]`, `indice["mar"]` e uma operação do exercício 3.

<details><summary>Ver solução</summary>

Devia dar `[1, 2, 4]` e deu `[2, 4]`. `linhas` e a chave `"sol"` apontam para o mesmo conjunto. `&=` retira-lhe a linha 1 e o índice fica sem ela. É o erro da ficha 10, agora com um conjunto dentro de um dicionário.

```python
def pesquisar(indice, consulta):
  """Devolve, por ordem, os números das linhas com todas as palavras."""
  palavras = consulta.lower().split()
  if not palavras:
    return []
  linhas = indice.get(palavras[0], set())
  for palavra in palavras[1:]:
    linhas = linhas & indice.get(palavra, set())
  return sorted(linhas)
```

```python
def test_duas_pesquisas_no_mesmo_indice():
  indice = {"sol": {1, 2, 4}, "mar": {2, 3, 4}}
  assert pesquisar(indice, "sol mar") == [2, 4]
  assert pesquisar(indice, "sol") == [1, 2, 4]


def test_consulta_vazia():
  assert pesquisar({"sol": {1}}, "  ") == []
```

Cada teste entregue cria o seu índice e faz uma só pesquisa. O resultado dessa pesquisa está certo e ninguém volta a olhar para o índice.

Numa consulta vazia, nenhuma linha tem palavras da consulta. Por isso, o resultado é `[]`. Sem o `if`, `palavras[0]` dava `IndexError`.

Não podes começar com `linhas = set()`. A interseção com um conjunto vazio é sempre vazia. Outra correção é copiar o primeiro conjunto, com `set(...)`, e manter `&=`.

```python
>>> sorted(indice["sol"] | indice["mar"])
>>> sorted(indice["sol"] - indice["mar"])
```

Se uma das palavras pudesse faltar, usavas `indice.get(palavra, set())`.

</details>

</details>

## 9. Escolhe o que cozinhar · 20 min

O programa lê uma receita por linha, com o nome e os ingredientes, até receber uma linha vazia. Depois lê o que há na despensa e aconselha **uma** compra.

```text
Receita? omelete ovos sal
Receita? crepes Ovos leite farinha
Receita? pudim leite ovos mel leite
Receita? focaccia farinha azeite sal
Receita?
Despensa? sal ovos leite
Podes fazer: omelete
Compra: farinha
Passas a fazer: crepes
```

- As maiúsculas não importam. Cada nome e cada ingrediente é uma só palavra.
- A compra é o ingrediente em falta que aparece em mais receitas. Num empate, decide a ordem alfabética.
- `Passas a fazer` mostra só as receitas que essa compra torna possíveis.
- As receitas aparecem por ordem alfabética, separadas por vírgulas. Se não houver nenhuma, aparece `nada`.
- Se não faltar nenhum ingrediente, o programa acaba com `Compra: nada`.
- Uma linha só com o nome não é uma receita. O programa ignora-a.

Escolhe os nomes dos ficheiros. Só o programa principal usa `input` e `print`. Decide primeiro de que dicionários precisas. Um deles vai do ingrediente para as receitas.

| Função e parâmetros | O que devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Um deles tem de falhar se a tua função alterar a despensa.

Se aceitasses uma linha só com o nome, onde aparecia essa receita? Porquê?

___

- [ ] Experimentei uma despensa vazia, uma despensa com tudo e uma linha vazia logo no início. O programa nunca terminou com um erro.

<details><summary>Consultar dica</summary>

Guarda cada receita como um conjunto de ingredientes. «Posso fazê-la?» e «o que falta?» são operações do exercício 3. Para saber em quantas receitas aparece um ingrediente, inverte o dicionário, como em `indexar`. Para a última linha, calcula as receitas possíveis duas vezes e compara os dois resultados.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `cozinha.py`.

```python
def ler_receitas(linhas):
  """Devolve, para cada receita, o conjunto dos ingredientes."""
  receitas = {}
  for linha in linhas:
    partes = linha.lower().split()
    if len(partes) > 1:
      receitas[partes[0]] = set(partes[1:])
  return receitas


def possiveis(receitas, despensa):
  """Devolve o conjunto das receitas que a despensa permite."""
  return {nome for nome, precisa in receitas.items() if precisa <= despensa}


def usos(receitas):
  """Devolve, para cada ingrediente, o conjunto das receitas que o usam."""
  resultado = {}
  for nome, ingredientes in receitas.items():
    for ingrediente in ingredientes:
      if ingrediente not in resultado:
        resultado[ingrediente] = set()
      resultado[ingrediente].add(nome)
  return resultado


def melhor_compra(receitas, despensa):
  """Devolve o ingrediente em falta em mais receitas ou None se nada faltar."""
  onde = usos(receitas)
  em_falta = set(onde) - despensa
  if not em_falta:
    return None
  return min(em_falta, key=lambda nome: (-len(onde[nome]), nome))


def em_texto(nomes):
  """Devolve os nomes por ordem alfabética ou "nada" se não houver nenhum."""
  if not nomes:
    return "nada"
  return ", ".join(sorted(nomes))


if __name__ == "__main__":
  linhas = []
  linha = input("Receita? ")
  while linha:
    linhas.append(linha)
    linha = input("Receita? ")
  receitas = ler_receitas(linhas)
  despensa = set(input("Despensa? ").lower().split())
  agora = possiveis(receitas, despensa)
  print("Podes fazer:", em_texto(agora))
  compra = melhor_compra(receitas, despensa)
  if compra is None:
    print("Compra: nada")
  else:
    depois = possiveis(receitas, despensa | {compra})
    print("Compra:", compra)
    print("Passas a fazer:", em_texto(depois - agora))
```

Estes são os testes, em `test_cozinha.py`.

```python
from cozinha import em_texto, ler_receitas, melhor_compra, possiveis, usos


def test_ler_receitas():
  linhas = ["Pudim leite Ovos leite", "omelete ovos"]
  assert ler_receitas(linhas) == {"pudim": {"leite", "ovos"}, "omelete": {"ovos"}}


def test_linhas_sem_ingredientes():
  assert ler_receitas(["sopa", "  "]) == {}


def test_possiveis():
  receitas = {"omelete": {"ovos", "sal"}, "focaccia": {"farinha", "sal"}}
  assert possiveis(receitas, {"ovos", "sal"}) == {"omelete"}
  assert possiveis(receitas, {"ovos", "sal", "leite"}) == {"omelete"}
  assert possiveis(receitas, set()) == set()


def test_usos():
  receitas = {"omelete": {"ovos", "sal"}, "focaccia": {"sal"}}
  assert usos(receitas) == {"ovos": {"omelete"}, "sal": {"omelete", "focaccia"}}


def test_falta_em_mais_receitas():
  receitas = {"crepes": {"leite", "sal"}, "focaccia": {"azeite", "sal"}, "pudim": {"leite"}}
  assert melhor_compra(receitas, {"leite"}) == "sal"


def test_empate():
  receitas = {"mistura": set("bcdefghijklmnopqrstuvwxyz")}
  assert melhor_compra(receitas, set()) == "b"


def test_nada_em_falta():
  assert melhor_compra({"omelete": {"ovos"}}, {"ovos", "sal"}) is None
  assert melhor_compra({}, set()) is None


def test_nao_altera():
  receitas = {"omelete": {"ovos", "sal"}}
  despensa = {"sal"}
  possiveis(receitas, despensa)
  melhor_compra(receitas, despensa)
  assert despensa == {"sal"}
  assert receitas == {"omelete": {"ovos", "sal"}}


def test_em_texto():
  assert em_texto(set("fedcba")) == "a, b, c, d, e, f"
  assert em_texto(set()) == "nada"
```

Uma linha só com o nome aparecia sempre em `Podes fazer`, mesmo com a despensa vazia. Um conjunto vazio está contido em todos os conjuntos.

No teste do empate há 25 ingredientes de uma letra. Com dois, uma função que não desempatasse acertava cerca de metade das vezes, porque a ordem de um conjunto de textos muda.

`despensa | {compra}` cria um conjunto novo. Com `despensa.add(compra)`, o programa mostrava o mesmo, mas a despensa passava a ter farinha que ainda ninguém comprou.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Gasta o vale até ao fim · 10 min

Tens um vale e queres gastá-lo todo em **dois** produtos. Em `vale.py`, escreve duas funções que dizem se há dois produtos cujos preços somem `valor`.

- `par_a(precos, valor)` compara todos os pares, com dois ciclos.
- `par_b(precos, valor)` usa um só ciclo e um conjunto com os preços já vistos.

Dois produtos podem ter o mesmo preço, mas não podes contar o mesmo produto duas vezes. Usa os mesmos testes nas duas.

No programa principal, chama as duas com `list(range(100))` e o valor 1000. Com **Contar**, regista quantas vezes corre cada `if`. `par_a` ____ `par_b` ____

Em `par_b`, o que acontece se guardares o preço antes de o verificares?

___

<details><summary>Consultar dica</summary>

Se um produto custa 30 e o vale é de 50, que preço procuras nos que já viste? Para `par_a`, recorda os pares da ficha 7. O segundo ciclo começa depois da posição do primeiro.

<details><summary>Ver solução</summary>

```python
def par_a(precos, valor):
  """Diz se dois produtos somam o valor. Compara todos os pares."""
  for i in range(len(precos)):
    for j in range(i + 1, len(precos)):
      if precos[i] + precos[j] == valor:
        return True
  return False


def par_b(precos, valor):
  """Diz se dois produtos somam o valor. Usa os preços já vistos."""
  vistos = set()
  for preco in precos:
    if valor - preco in vistos:
      return True
    vistos.add(preco)
  return False


if __name__ == "__main__":
  precos = list(range(100))
  print(par_a(precos, 1000), par_b(precos, 1000))
```

```python
from vale import par_a, par_b


def confirmar(precos, valor, esperado):
  assert par_a(precos, valor) == esperado
  assert par_b(precos, valor) == esperado


def test_ha_um_par():
  confirmar([10, 30, 5, 20], 50, True)
  confirmar([30, 20], 50, True)


def test_nao_ha_par():
  confirmar([10, 30, 5], 50, False)


def test_o_mesmo_produto_nao_conta():
  confirmar([25, 10], 50, False)


def test_dois_produtos_com_o_mesmo_preco():
  confirmar([25, 10, 25], 50, True)


def test_poucos_produtos():
  confirmar([], 50, False)
  confirmar([50], 50, False)
```

O `if` corre 4950 vezes em `par_a` e 100 em `par_b`. Se guardares o preço antes de o verificares, um só produto de 25 forma par consigo próprio num vale de 50.

</details>

</details>

### B. Confere um sudoku pequeno · 10 min

Num sudoku de 4 por 4, cada linha, cada coluna e cada bloco de 2 por 2 tem os números 1, 2, 3 e 4. Em `sudoku.py`, escreve `certo(tabela)`, que recebe quatro listas com quatro números e diz se a solução está certa. Usa conjuntos e `all`.

Alguém só verificou as linhas e as colunas. Inventa uma tabela que essa versão aceite e a tua recuse.

Outra pessoa verificou se cada linha soma 10. Que linha a engana? ____________________

<details><summary>Consultar dica</summary>

Uma linha está certa se o conjunto dos seus números for igual a `{1, 2, 3, 4}`. Para uma coluna, faz uma compreensão de conjunto que percorra as linhas. Um bloco são duas fatias de duas linhas seguidas. Em que linhas e colunas começam os quatro blocos?

<details><summary>Ver solução</summary>

```python
NUMEROS = {1, 2, 3, 4}


def certo(tabela):
  """Diz se as linhas, as colunas e os blocos têm todos os números."""
  linhas = all(set(linha) == NUMEROS for linha in tabela)
  colunas = all({linha[c] for linha in tabela} == NUMEROS for c in range(4))
  blocos = True
  for i in [0, 2]:
    for c in [0, 2]:
      if set(tabela[i][c:c + 2] + tabela[i + 1][c:c + 2]) != NUMEROS:
        blocos = False
  return linhas and colunas and blocos
```

```python
from sudoku import certo


def test_certo():
  assert certo([[1, 2, 3, 4], [3, 4, 1, 2], [2, 3, 4, 1], [4, 1, 2, 3]])
  assert certo([[1, 3, 2, 4], [2, 4, 3, 1], [3, 1, 4, 2], [4, 2, 1, 3]])


def test_linhas_erradas():
  assert not certo([[3, 2, 3, 4], [1, 4, 1, 2], [2, 3, 4, 1], [4, 1, 2, 3]])


def test_colunas_erradas():
  assert not certo([[2, 1, 3, 4], [3, 4, 1, 2], [2, 3, 4, 1], [4, 1, 2, 3]])


def test_blocos_errados():
  assert not certo([[1, 2, 3, 4], [2, 3, 4, 1], [3, 4, 1, 2], [4, 1, 2, 3]])
```

Cada tabela errada falha num só dos três critérios. Na última, as linhas e as colunas têm todos os números, mas o primeiro bloco tem 1, 2, 2 e 3.

`[1, 1, 4, 4]` soma 10 e não tem o 2 nem o 3. Uma soma perde informação que o conjunto conserva.

</details>

</details>

### C. Dá vida a um conjunto de casas · 15 min

No Jogo da Vida, cada casa de um quadriculado sem fim está viva ou morta e tem oito vizinhas. Em cada passo, todas mudam ao mesmo tempo.

- Uma casa viva com duas ou três vizinhas vivas continua viva.
- Uma casa morta com exatamente três vizinhas vivas passa a viva.
- Todas as outras ficam mortas.

Guarda só as casas vivas, num conjunto de tuplos `(x, y)`. Em `vida.py`, escreve `vizinhas(casa)` e `passo(vivas)`. As duas devolvem conjuntos novos.

Desenha no papel três casas vivas em linha e calcula dois passos. Usa-os como teste. Que casas mortas precisas de verificar?

___

<details><summary>Consultar dica</summary>

Uma casa morta e longe de todas as vivas nunca pode nascer. Junta as vizinhas de cada casa viva num conjunto de candidatas, sem esqueceres as próprias vivas. O número de vizinhas vivas é o tamanho de uma interseção.

<details><summary>Ver solução</summary>

```python
def vizinhas(casa):
  """Devolve o conjunto das oito casas à volta."""
  x, y = casa
  resultado = set()
  for dx in [-1, 0, 1]:
    for dy in [-1, 0, 1]:
      resultado.add((x + dx, y + dy))
  return resultado - {casa}


def passo(vivas):
  """Devolve o conjunto das casas vivas no passo seguinte."""
  candidatas = set(vivas)
  for casa in vivas:
    candidatas.update(vizinhas(casa))
  seguintes = set()
  for casa in candidatas:
    quantas = len(vizinhas(casa) & vivas)
    if quantas == 3 or quantas == 2 and casa in vivas:
      seguintes.add(casa)
  return seguintes
```

```python
from vida import passo, vizinhas


def test_oito_vizinhas():
  esperado = {(4, 6), (5, 6), (6, 6), (4, 5), (6, 5), (4, 4), (5, 4), (6, 4)}
  assert vizinhas((5, 5)) == esperado


def test_tres_em_linha():
  deitadas = {(0, 0), (1, 0), (2, 0)}
  em_pe = {(1, -1), (1, 0), (1, 1)}
  assert passo(deitadas) == em_pe
  assert passo(em_pe) == deitadas


def test_quadrado_fica_igual():
  quadrado = {(0, 0), (0, 1), (1, 0), (1, 1)}
  assert passo(quadrado) == quadrado


def test_casa_sozinha():
  assert passo({(0, 0)}) == set()


def test_com_quatro_vizinhas():
  cruz = {(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)}
  assert (0, 0) not in passo(cruz)


def test_nao_altera():
  vivas = {(0, 0), (1, 0), (2, 0)}
  passo(vivas)
  assert vivas == {(0, 0), (1, 0), (2, 0)}
```

Só interessam as vizinhas das casas vivas, porque uma casa sem vizinhas vivas não nasce. As três em linha rodam e voltam ao início ao fim de dois passos.

O resultado vai para um conjunto novo. Se percorresses `vivas` e lhe retirasses casas no mesmo ciclo, aparecia `RuntimeError`, como num dicionário. Se percorresses `candidatas` e alterasses `vivas`, as casas seguintes contavam vizinhas do passo novo.

</details>

</details>
