# 17 · Recursão e pilha de chamadas

*Semana 09 · Aula A · 90 min*

Uma pasta tem ficheiros e outras pastas, que também têm ficheiros e pastas. De quantos ciclos encaixados precisavas para os contar a todos? Hoje vais escrever funções que se chamam a si próprias e resolvem cada problema a partir de outro mais pequeno.

Clica em **Começar**. Abre os ficheiros desta aula em `semana09/a`. Vais precisar de papel e lápis. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Prevê quem acaba primeiro · 5 min

Uma função **recursiva** chama-se a si própria. Cada chamada tem as suas variáveis. As que ainda não acabaram formam a **pilha de chamadas**. A última a entrar é a primeira a sair (ficha 10).

Executa `descida.py`. Depois troca as linhas dentro do `if`.

| Primeira linha do `if` | Previsão | Saída |
| --- | --- | --- |
| `print(n)` | | |
| `descer(n - 1)` | | |

Na segunda versão, avança passo a passo até `n` valer 0. Em **Tabela**, clica nas chamadas em curso. Quantas são de `descer`? ____ Que valores tem `n`? ____

<details><summary>Consultar dica</summary>

Enquanto uma chamada não acaba, a linha a seguir a `descer(n - 1)` ainda não correu. Em que chamada corre primeiro um `print`, na segunda versão?

<details><summary>Ver solução</summary>

Na primeira versão aparecem 3, 2 e 1. Na segunda aparecem 1, 2 e 3.

Na pilha há 4 chamadas a `descer`, com `n` igual a 3, 2, 1 e 0. A última não faz nada e acaba. Só então a chamada com `n` igual a 1 chega ao seu `print`. A seguir acabam a do 2 e a do 3. Cada uma ainda tem o seu `n`, porque as chamadas seguintes criaram outros.

</details>

</details>

## 2. Confia na chamada mais pequena · 10 min

O **caso base** responde logo. O **caso recursivo** chama a função com um problema mais pequeno e usa a resposta.

```python
def somar_ate(n):
  if n == 0:
    return 0
  return somar_ate(n - 1) + n
```

Não sigas as chamadas todas. Completa antes esta frase. «Se eu já tivesse a resposta para o problema mais pequeno, como obtinha a minha?» Aqui, à soma até `n - 1` juntava `n`.

- `produto(numeros)` multiplica os números de uma lista.
- `milhares(texto)` recebe algarismos e separa-os em grupos de três, a contar da direita. `"1234567"` dá `"1 234 567"`.

Planeia as duas por palavras.

| Função | Caso base e resposta | Problema mais pequeno | Como obtenho a minha |
| --- | --- | --- | --- |
| `produto` | | | |
| `milhares` | | | |

Escreve-as sem ciclos em `pequenas.py`, um ficheiro novo, e testa-as em `test_pequenas.py`. Inclui os dois lados da fronteira do caso base.

Quanto dá `produto([2, 3])` se o caso base devolver 0? ____ E `milhares("123")` se o caso base for só o texto vazio? ____________

<details><summary>Consultar dica</summary>

`produto([5])` é 5 vezes `produto([])`. Quanto tem de valer `produto([])` para dar 5? Em `milhares`, `texto[-3:]` são os últimos três algarismos. A chamada mais pequena trata os outros. Que textos não precisam de nenhum espaço?

<details><summary>Ver solução</summary>

`produto` multiplica o primeiro número pelo produto dos restantes. `milhares` junta o último grupo aos outros, que já estão separados.

```python
def produto(numeros):
  """Devolve o produto dos números de uma lista."""
  if not numeros:
    return 1
  return numeros[0] * produto(numeros[1:])


def milhares(texto):
  """Devolve os algarismos em grupos de três, a contar da direita."""
  if len(texto) <= 3:
    return texto
  return milhares(texto[:-3]) + " " + texto[-3:]
```

```python
from pequenas import milhares, produto


def test_produto():
  assert produto([2, 3, 4]) == 24


def test_produto_vazio():
  assert produto([]) == 1


def test_sem_espacos():
  assert milhares("7") == "7"
  assert milhares("123") == "123"


def test_com_espacos():
  assert milhares("1234") == "1 234"
  assert milhares("1234567") == "1 234 567"
```

Com 0 no caso base, `produto([2, 3])` dá 0, e qualquer outra lista também. A resposta do caso base entra em todas as contas. Tem de ser um valor que não as altere, 0 numa soma e 1 num produto.

Se o caso base de `milhares` for só o texto vazio, `"123"` dá `" 123"`, com um espaço a mais.

</details>

</details>

## 3. Encontra quatro avarias · 15 min

Se a pilha de chamadas crescer demasiado, o Python desiste e dá `RecursionError`.

As quatro funções de `avarias.py` passam em `test_avarias.py` e estão todas erradas. Lê o código, escolhe uma chamada que corra mal e confirma na consola.

| Função | Chamada | Valor ou erro | O que está mal |
| --- | --- | --- | --- |
| `par` | | | |
| `soma_algarismos` | | | |
| `vogais` | | | |
| `positivos` | | | |

1. Junta um teste por cada avaria e vê-o falhar.
2. Corrige e repete todos os testes. Em `positivos`, retira o segundo parâmetro.
3. `soma_algarismos(27)` e `soma_algarismos(327)` falham de maneiras diferentes. Porquê?

___

O que dá `positivos([3])` se o caso base devolver `None`? ____________ E a tua nova versão de `par` com -4? ____________

<details><summary>Consultar dica</summary>

Para cada função, pergunta o que fica mais pequeno e se chega sempre ao caso base. Segue `par` com 1, 2 e 3. Em que ramo de `vogais` o texto não encolhe? Em `soma_algarismos`, para onde vai o resultado da soma? Chama `positivos` duas vezes e recorda a mesa da ficha 10.

<details><summary>Ver solução</summary>

Estas chamadas são possíveis.

```text
par(7)               RecursionError  salta de 1 para -1 e nunca é 0
soma_algarismos(27)  None            falta o return
vogais("sol")        RecursionError  repete a chamada com o mesmo texto
positivos([5])       [3, 4, 5]       lembra-se da chamada anterior
```

`positivos([5])` acerta se for a primeira chamada. Falha depois de `positivos([3, -1, 4])`. O Python cria a lista do valor por omissão uma só vez e todas as chamadas usam a mesma.

```python
def par(n):
  """Diz se n, um inteiro não negativo, é par."""
  if n == 0:
    return True
  if n == 1:
    return False
  return par(n - 2)


def soma_algarismos(n):
  """Devolve a soma dos algarismos de n, um inteiro não negativo."""
  if n < 10:
    return n
  return soma_algarismos(n // 10) + n % 10


def vogais(texto):
  """Devolve quantas vogais tem um texto em minúsculas e sem acentos."""
  if not texto:
    return 0
  if texto[0] in "aeiou":
    return 1 + vogais(texto[1:])
  return vogais(texto[1:])


def positivos(numeros):
  """Devolve uma lista nova com os números positivos."""
  if not numeros:
    return []
  if numeros[0] > 0:
    return [numeros[0]] + positivos(numeros[1:])
  return positivos(numeros[1:])
```

```python
def test_impar():
  assert not par(7)


def test_varios_algarismos():
  assert soma_algarismos(10) == 1
  assert soma_algarismos(27) == 9
  assert soma_algarismos(327) == 12


def test_consoantes():
  assert vogais("sol") == 1


def test_positivos_outra_vez():
  assert positivos([0, 1, 2]) == [1, 2]
```

Com 27, a chamada de dentro devolve 2. A função calcula 9, não o entrega e devolve `None`. Com 327, a chamada de dentro já devolve `None`, e `None + 7` dá `TypeError`.

Em `positivos`, cada chamada cria a sua lista e nada passa de umas para as outras. Se o caso base devolvesse `None`, `positivos([3])` dava `TypeError`.

Com esta versão, `par(-4)` afasta-se de 0 e dá `RecursionError`. A docstring exclui os negativos. Se juntares os dois casos base em `n < 2` e devolveres `n == 0`, `par(-4)` dá `False`. É pior, porque ninguém repara.

</details>

</details>

## 4. Conta os ficheiros de uma pasta · 10 min

Uma pasta é uma lista e um ficheiro é um texto. Dentro de uma pasta pode haver outras.

```python
raiz = ["a", ["b", []]]
```

`isinstance(no, str)` diz se `no` é um texto.

1. Desenha as chamadas de `contar(raiz)`. Faz uma caixa por ficheiro e uma por pasta, com o valor que devolve. Quantas são? ____ Quais estão na pilha enquanto corre a da pasta vazia? ____________________
2. Completa `contar`, em `pastas.py`. Avança passo a passo com **Chamadas** à vista e compara com o desenho. As que estão na pilha ficam a azul. O tpy abrevia as listas de dentro com `[...]`.
3. `len(raiz)` também dá 2. Em `test_pastas.py`, escreve um teste com três níveis em que `len` dê outro valor.
4. Prevê o efeito de cada alteração. Experimenta e repõe.

| Alteração | `contar(raiz)` | Testes que falham |
| --- | --- | --- |
| `return total` dentro do ciclo | | |
| `print(contar(filho))` em vez da soma | | |

<details><summary>Consultar dica</summary>

Se já soubesses quantos ficheiros há em cada filho, como obtinhas o total da pasta? Um filho pode ser um ficheiro ou uma pasta. A função já sabe tratar os dois. No passo 4, pergunta que valor recebe quem chamou.

<details><summary>Ver solução</summary>

São 5 chamadas. As de `"a"` e `"b"` devolvem 1 e a de `[]` devolve 0. Enquanto esta corre, estão na pilha a de `raiz`, a de `["b", []]` e a própria. As de `"a"` e `"b"` já acabaram. `contar(["b", []])` recebe o 0 e devolve 1. A de `raiz` devolve 2.

```python
def contar(no):
  """Devolve quantos ficheiros há em no, uma pasta ou um ficheiro."""
  if isinstance(no, str):
    return 1
  total = 0
  for filho in no:
    total += contar(filho)
  return total
```

```python
def test_varias_pastas():
  assert contar([["a"], ["b", ["c", "d"]]]) == 4
```

Aqui, `len` dá 2. O teste também apanha quem conte só o primeiro filho e quem use `len(filho)` nas pastas de dentro. `test_niveis` tem quatro níveis, mas em cada um há um só filho, e não apanha nenhum dos dois.

Com o `return` dentro do ciclo, `contar(raiz)` dá 1, porque a função acaba no primeiro filho. Falham `test_varias_pastas` e `test_pasta_vazia`. Numa pasta vazia, o ciclo não dá voltas e a função devolve `None`.

Com `print`, aparecem números no ecrã, mas `contar(raiz)` devolve 0. Falham `test_varias_pastas` e `test_niveis`. Mostrar um valor não o entrega a quem chamou.

</details>

</details>

## 5. Apanha duas procuras erradas · 10 min

Queres saber se há um ficheiro com um certo nome, em qualquer nível. As duas versões de `procuras.py` passam em `test_procuras.py`. `tem_a` tem dois erros e `tem_b` tem um. Encontra a pasta mais curta que mostra cada erro.

| Versão | Pasta | Nome | Certo | Obtido |
| --- | --- | --- | --- | --- |
| a | | | | |
| a | | | | |
| b | | | | |

1. Junta os três casos a `confirmar`. As duas versões têm de falhar.
2. Escreve a tua, `tem(no, nome)`, com um caso para o ficheiro e outro para a pasta, como `contar`. Usa `confirmar` para a testares.

Um dos testes entregues já tinha uma pasta dentro de outra. O que faltava?

___

<details><summary>Consultar dica</summary>

O que faz `in` quando `filho` é um texto? E quando é uma pasta que tem outra dentro? Em `tem_b`, há dois `return` dentro do ciclo. Algum deles desiste cedo demais, como na procura da ficha 7?

<details><summary>Ver solução</summary>

```text
a  ["ab"]     "a"  devia dar False e dá True
a  [[["a"]]]  "a"  devia dar True e dá False
b  [[], "a"]  "a"  devia dar True e dá False
```

Entre textos, `in` procura uma parte, e `"a"` faz parte de `"ab"`. Numa lista, só vê os elementos dessa lista. `tem_a` desce um nível e fica por aí.

`tem_b` devolve logo a resposta da primeira pasta que encontra, mesmo que seja `False`. Tudo o que vem depois fica por ver. Só podes parar mais cedo quando a resposta é `True`.

```python
def tem(no, nome):
  """Diz se há um ficheiro com esse nome em no, uma pasta ou um ficheiro."""
  if isinstance(no, str):
    return no == nome
  for filho in no:
    if tem(filho, nome):
      return True
  return False
```

```python
from procuras import tem


def confirmar(procura):
  """Experimenta uma das versões com sete pastas."""
  assert procura(["a", "b"], "b")
  assert procura(["a", ["b", "c"]], "c")
  assert not procura([["a"], "b"], "x")
  assert not procura([], "a")
  assert not procura(["ab"], "a")
  assert procura([[["a"]]], "a")
  assert procura([[], "a"], "a")


def test_tem():
  confirmar(tem)
```

Em vez do ciclo e do último `return`, também podes escrever `return any(tem(filho, nome) for filho in no)`.

Faltavam uma pasta com mais níveis, um nome que fizesse parte de outro e um ficheiro **depois** de uma pasta onde ele não está. Com dados encaixados, testa sempre três níveis e vários filhos.

</details>

</details>

## 6. Escolhe entre ciclo e recursão · 5 min

Executa `pequenas.py`. Na consola, o que dá `produto([1] * 5000)`? ____________________

1. Escreve `produto_ciclo(numeros)` com um `for`. Num teste, compara as duas funções com várias listas curtas.
2. `contar(["a"] * 5000)` faz 5001 chamadas e não dá erro. Quantas estão na pilha ao mesmo tempo, no máximo? ____

Em qual das duas funções preferes o ciclo e em qual preferes a recursão? Porquê?

___

<details><summary>Consultar dica</summary>

Em `produto`, a primeira chamada só acaba depois de todas as outras. Em `contar`, o que acontece à chamada do primeiro ficheiro antes de começar a do segundo?

<details><summary>Ver solução</summary>

Dá `RecursionError`. O código está certo, mas a pilha cresce uma chamada por número.

```python
def produto_ciclo(numeros):
  """Devolve o produto dos números de uma lista."""
  total = 1
  for numero in numeros:
    total = total * numero
  return total
```

```python
from pequenas import produto, produto_ciclo


def test_iguais():
  for n in range(10):
    numeros = list(range(1, n + 1))
    assert produto_ciclo(numeros) == produto(numeros)


def test_lista_comprida():
  assert produto_ciclo([1] * 5000) == 1
```

Em `contar`, a chamada de cada ficheiro acaba antes de começar a seguinte. Há no máximo 2 na pilha, a da pasta e a de um ficheiro. A pilha cresce com os níveis e não com os ficheiros.

Para `produto`, prefere o ciclo. Não enche a pilha e não copia uma fatia em cada volta. Para `contar`, prefere a recursão. Com ciclos encaixados, precisavas de um por nível e não sabes quantos níveis há. A pilha de chamadas lembra-se das pastas que ficaram a meio.

</details>

</details>

## 7. Conta as maneiras de subir uma escada · 15 min

Sobes uma escada com passos de um ou de dois degraus. Para 3 degraus há três maneiras, 1 + 1 + 1, 1 + 2 e 2 + 1. Para 0 degraus há uma, não dar nenhum passo.

1. Em `escada.py`, um ficheiro novo, escreve `maneiras(n)`, recursiva e sem ciclos. Completa primeiro a frase do exercício 2. Em `test_escada.py`, testa de 0 a 4 degraus.
2. No programa principal, mostra `maneiras(5)`. Executa com **Chamadas** à vista. Quantas vezes aparece `maneiras(2)`? ____
3. A linha do primeiro `if` corre uma vez por chamada. Muda o número de degraus e preenche a segunda coluna com **Contar**. **Sem memo, não passes de 25.** Com 40, **Contar** demorava vários minutos.

| n | Chamadas sem memo | Chamadas com memo |
| --- | --- | --- |
| 5 | | |
| 10 | | |
| 20 | | |
| 25 | | |

4. Um **memo** é um dicionário com as respostas já calculadas. Acrescenta o parâmetro `memo=None`. Se `n` já estiver no memo, devolve essa resposta. Se não, calcula-a e guarda-a. Repete os testes e as contagens. Se o ganho se confirmar, experimenta 100 degraus.

Obtiveste **números de Fibonacci**. Cada um é a soma dos dois anteriores.

Sem memo, quantas chamadas prevês para 30 degraus? ____________

Alguém criou o memo, mas não o passou às chamadas de dentro. Os resultados estão certos. Como se descobre o erro?

___

<details><summary>Consultar dica</summary>

O último passo foi de um degrau ou de dois. Quantos degraus já tinhas subido em cada caso? Segue também `maneiras(1)`, para veres se um caso base chega. No passo 4, só a primeira chamada cria o dicionário. As outras têm de receber **o mesmo**.

<details><summary>Ver solução</summary>

Se o último passo foi de um degrau, faltava subir `n - 1`. Se foi de dois, faltava `n - 2`. O total é a soma dos dois casos.

```python
def maneiras(n):
  """Devolve de quantas maneiras se sobem n degraus."""
  if n <= 1:
    return 1
  return maneiras(n - 1) + maneiras(n - 2)
```

Só com o caso base 0, `maneiras(1)` chamava `maneiras(-1)`, saltava o caso base e dava `RecursionError`.

Com 5 degraus, `maneiras(2)` aparece 3 vezes. Estas são as contagens.

```text
5   15      9
10  177     19
20  21891   39
25  242785  49
```

Sem memo, mais cinco degraus multiplicam as chamadas por perto de 11. Para 30 são 2692537. Com memo, cada resposta nova faz só duas chamadas. São `2 * n - 1`, ou seja, `O(n)`.

```python
def maneiras(n, memo=None):
  """Devolve de quantas maneiras se sobem n degraus."""
  if memo is None:
    memo = {}
  if n <= 1:
    return 1
  if n not in memo:
    memo[n] = maneiras(n - 1, memo) + maneiras(n - 2, memo)
  return memo[n]
```

```python
from escada import maneiras


def test_poucos_degraus():
  assert [maneiras(n) for n in range(5)] == [1, 1, 2, 3, 5]


def test_memo_guarda_respostas():
  memo = {}
  assert maneiras(10, memo) == 89
  assert memo[5] == 8


def test_memo_usa_respostas():
  assert maneiras(6, {4: 10, 5: 100}) == 110
```

O último teste dá ao memo duas respostas falsas. Se aparecerem no resultado, a função foi mesmo buscá-las.

Para 100 degraus, 199 chamadas chegam para obter 573147844013817084101. Sem memo, a mil milhões de chamadas por segundo, demorava mais de 30 mil anos.

Se não passares o memo, cada chamada cria o seu e nada se aproveita. Os resultados não mudam. Só a contagem ou um teste ao memo mostram o erro. Aqui falham os dois últimos.

Com `memo={}` no `def`, o memo ficava de umas chamadas para as outras. Aqui dava respostas certas, porque a resposta para `n` nunca muda. Se juntasses um parâmetro com o maior passo permitido, recebias respostas de outra pergunta.

</details>

</details>

## 8. Programa um treino com séries · 20 min

Um treino é uma lista de pares `(vezes, parte)`. Uma parte é um exercício, em texto, ou outro treino.

```python
SALTOS = [(10, "saltar"), (1, "descansar")]
TREINO = [(1, "aquecer"), (3, [(1, "correr"), (2, SALTOS)]), (1, "alongar")]
SEGUNDOS = {"aquecer": 300, "correr": 240, "saltar": 3, "descansar": 35, "alongar": 180}
```

O programa mostra o treino por extenso, quantas vezes se faz cada exercício e a duração total.

```text
1 x aquecer, 3 x (1 x correr, 2 x (10 x saltar, 1 x descansar)), 1 x alongar
alongar 1
aquecer 1
correr 3
descansar 6
saltar 60
Duração = 26 min 30 s
```

- `SEGUNDOS` diz quanto demora cada exercício, feito uma vez. Não falta nenhum.
- `vezes` é um inteiro positivo.
- O mesmo exercício pode aparecer em várias partes e em vários níveis.
- Os exercícios aparecem por ordem alfabética.

Escreve uma função recursiva para cada um dos três resultados. Só o programa principal usa `print`. Escolhe os nomes e planeia.

| Função e parâmetros | Caso base e resposta | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Usa treinos teus, com um, dois e três níveis.

Para contar um exercício que está dentro de uma série, alguém somou as duas `vezes` em vez de as multiplicar. Com que números não se nota? ____________________

Com que chamada obténs os totais de quatro treinos seguidos, sem mudares as funções? ____________________

- [ ] Testei um treino vazio e um exercício que aparece em dois níveis.

<details><summary>Consultar dica</summary>

Se já tivesses os totais de **uma** série, o que mudava com três séries? E como os juntavas aos totais que já tens, exercício a exercício? Começa pela duração, que só junta números. No texto por extenso, quem precisa de parênteses?

<details><summary>Ver solução</summary>

Este é um programa possível, em `treino.py`.

```python
SALTOS = [(10, "saltar"), (1, "descansar")]
TREINO = [(1, "aquecer"), (3, [(1, "correr"), (2, SALTOS)]), (1, "alongar")]
SEGUNDOS = {"aquecer": 300, "correr": 240, "saltar": 3, "descansar": 35, "alongar": 180}


def duracao(parte, segundos):
  """Devolve os segundos de um exercício ou de um treino."""
  if isinstance(parte, str):
    return segundos[parte]
  total = 0
  for vezes, dentro in parte:
    total += vezes * duracao(dentro, segundos)
  return total


def totais(parte):
  """Devolve, para cada exercício, quantas vezes se faz."""
  if isinstance(parte, str):
    return {parte: 1}
  resultado = {}
  for vezes, dentro in parte:
    for nome, n in totais(dentro).items():
      resultado[nome] = resultado.get(nome, 0) + vezes * n
  return resultado


def por_extenso(treino):
  """Devolve o treino num texto, com os treinos de dentro entre parênteses."""
  partes = []
  for vezes, dentro in treino:
    if isinstance(dentro, str):
      partes.append(f"{vezes} x {dentro}")
    else:
      partes.append(f"{vezes} x ({por_extenso(dentro)})")
  return ", ".join(partes)


if __name__ == "__main__":
  print(por_extenso(TREINO))
  for nome, n in sorted(totais(TREINO).items()):
    print(nome, n)
  minutos, segundos = divmod(duracao(TREINO, SEGUNDOS), 60)
  print(f"Duração = {minutos} min {segundos} s")
```

Estes são os testes, em `test_treino.py`.

```python
from treino import duracao, por_extenso, totais

TRES_NIVEIS = [(2, [(3, [(5, "a")]), (1, "b")]), (4, "a")]


def test_um_nivel():
  treino = [(2, "a"), (3, "b")]
  assert duracao(treino, {"a": 10, "b": 1}) == 23
  assert totais(treino) == {"a": 2, "b": 3}
  assert por_extenso(treino) == "2 x a, 3 x b"


def test_dois_niveis():
  treino = [(2, [(3, "a")])]
  assert duracao(treino, {"a": 10}) == 60
  assert totais(treino) == {"a": 6}
  assert por_extenso(treino) == "2 x (3 x a)"


def test_tres_niveis():
  assert duracao(TRES_NIVEIS, {"a": 10, "b": 1}) == 342
  assert totais(TRES_NIVEIS) == {"a": 34, "b": 2}
  assert por_extenso(TRES_NIVEIS) == "2 x (3 x (5 x a), 1 x b), 4 x a"


def test_treino_vazio():
  assert duracao([], {}) == 0
  assert totais([]) == {}
  assert por_extenso([]) == ""
```

Em `test_tres_niveis`, o exercício `a` aparece em dois níveis. São 2 × 3 × 5 vezes, mais 4.

O erro não se nota com 2 séries de 2, porque 2 + 2 e 2 × 2 dão o mesmo. O 1 também esconde erros. Multiplicar por 1 não muda nada e quem se esquecer de o fazer acerta na mesma. Nos testes, usa números diferentes, como 2 e 3.

`totais([(4, TREINO)])` dá os totais de quatro treinos. Uma parte pode ser um treino inteiro.

Em `por_extenso`, o caso base está dentro do ciclo. Não precisa de estar na primeira linha, desde que alguma parte se resolva sem outra chamada.

Também podias calcular a duração a partir de `totais(treino)`. Esse dicionário já não tem níveis e basta um ciclo.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Retira as pastas vazias · 10 min

Em `limpeza.py`, um ficheiro novo, escreve `sem_vazias(pasta)`, que devolve uma pasta **nova** sem pastas vazias, em nenhum nível. `["a", [], ["b", [[]]]]` dá `["a", ["b"]]`. A raiz fica sempre, mesmo que não sobre nada.

Escreve os testes. Um deles confirma que a pasta recebida não muda.

Alguém verificou se cada pasta estava vazia **antes** de a limpar. Qual é a pasta mais curta que mostra o erro? ____________________

<details><summary>Consultar dica</summary>

Uma pasta que só tem pastas vazias também fica vazia. Confia na chamada mais pequena para limpar um filho. Que pergunta fazes ao resultado antes de o juntares?

<details><summary>Ver solução</summary>

```python
def sem_vazias(pasta):
  """Devolve uma pasta nova sem pastas vazias, em nenhum nível."""
  nova = []
  for filho in pasta:
    if isinstance(filho, str):
      nova.append(filho)
    else:
      limpa = sem_vazias(filho)
      if limpa:
        nova.append(limpa)
  return nova
```

```python
from limpeza import sem_vazias


def test_exemplo():
  assert sem_vazias(["a", [], ["b", [[]]]]) == ["a", ["b"]]


def test_so_pastas_vazias():
  assert sem_vazias([[[]]]) == []


def test_nao_altera():
  pasta = [["a", []], []]
  assert sem_vazias(pasta) == [["a"]]
  assert pasta == [["a", []], []]
```

Com `[[[]]]`, a pasta de dentro ainda tem uma pasta quando alguém pergunta. Depois de limpa fica vazia, e o resultado errado é `[[]]`.

Se retirasses pastas da lista recebida dentro do `for`, o ciclo saltava elementos, como na ficha 9, e estragavas os dados de quem chamou.

</details>

</details>

### B. Muda uma torre de sítio · 10 min

Uma torre de discos está na estaca `A`, com o maior em baixo e o mais pequeno em cima. Queres levá-la para a `C`. Só moves um disco de cada vez, o de cima, e nunca o pões sobre um mais pequeno. A estaca `B` ajuda.

Em `torre.py`, um ficheiro novo, escreve `mover(n, origem, destino, livre)`, que devolve a lista das jogadas para `n` discos. `mover(1, "A", "C", "B")` dá `[("A", "C")]`. Resolve 2 discos no papel e usa-os num teste.

Quantas jogadas são precisas para 3 discos? ____ E para 10? ____ Não passes de 20.

<details><summary>Consultar dica</summary>

Se já soubesses mover os `n - 1` discos de cima para qualquer estaca, como chegavas ao maior? Para onde os levas primeiro? O que fazes depois de o maior estar no destino?

<details><summary>Ver solução</summary>

```python
def mover(n, origem, destino, livre):
  """Devolve as jogadas que levam n discos da origem para o destino."""
  if n == 0:
    return []
  antes = mover(n - 1, origem, livre, destino)
  depois = mover(n - 1, livre, destino, origem)
  return antes + [(origem, destino)] + depois
```

```python
from torre import mover


def test_dois_discos():
  assert mover(2, "A", "C", "B") == [("A", "B"), ("A", "C"), ("B", "C")]


def test_cumpre_as_regras():
  estacas = {"A": [4, 3, 2, 1], "B": [], "C": []}
  for origem, destino in mover(4, "A", "C", "B"):
    disco = estacas[origem].pop()
    assert not estacas[destino] or disco < estacas[destino][-1]
    estacas[destino].append(disco)
  assert estacas == {"A": [], "B": [], "C": [4, 3, 2, 1]}
```

Primeiro levas os `n - 1` discos para a estaca livre. Depois moves o maior. No fim, voltas a pôr os outros por cima dele.

São 7 jogadas para 3 discos e 1023 para 10. Cada disco a mais duplica o número e soma 1. Para `n` discos são `2 ** n - 1`. Aqui, um memo não reduz as jogadas, porque tens mesmo de as fazer todas.

O segundo teste usa três pilhas, como na ficha 10, e verifica cada jogada.

</details>

</details>

### C. Inventa todas as pizzas · 15 min

Uma pizza leva nenhum, alguns ou todos os ingredientes. Com 3 ingredientes há 8 pizzas. Em `ementa.py`, todas as chamadas partilham a lista `escolha`.

1. Executa. O número de pizzas está certo. O que está errado? ____________________ Corrige só uma linha.
2. No mesmo ficheiro, escreve `pizzas(ingredientes)`, que devolve a lista das pizzas. Não alteres listas que venham de outra chamada. Em `test_ementa.py`, compara as duas funções.
3. Quantas pizzas prevês para 10 ingredientes? ____ Não passes de 15.

O que devolvia `pizzas` se o caso base fosse uma lista sem pizzas? Porquê?

___

<details><summary>Consultar dica</summary>

Quantas listas `escolha` existem durante o programa? O que lhe acontece depois de entrar em `pizzas`? No passo 2, separa o primeiro ingrediente. Se já tivesses as pizzas feitas só com os outros, que pizzas faltavam?

<details><summary>Ver solução</summary>

Aparecem 8 pizzas sem nada. Todas são a mesma lista, que fica vazia no fim por causa dos `pop`. Guarda uma cópia.

```python
pizzas.append(escolha[:])
```

A outra função não partilha nada.

```python
def pizzas(ingredientes):
  """Devolve todas as pizzas que se podem fazer com os ingredientes."""
  if not ingredientes:
    return [[]]
  sem = pizzas(ingredientes[1:])
  com = [[ingredientes[0]] + pizza for pizza in sem]
  return sem + com
```

```python
from ementa import juntar, pizzas


def test_dois_ingredientes():
  assert pizzas(["atum", "milho"]) == [[], ["milho"], ["atum"], ["atum", "milho"]]


def test_iguais():
  for n in range(6):
    ingredientes = list("abcde")[:n]
    ementa = []
    juntar(ingredientes, [], ementa)
    assert ementa == pizzas(ingredientes)
```

Se já tens as pizzas sem o primeiro ingrediente, faltam essas mesmas pizzas com ele. Por isso, cada ingrediente duplica o número. São 1024 para 10.

Sem ingredientes há **uma** pizza, a que não leva nada. O caso base é `[[]]`. Com `[]` não havia nenhuma pizza a que juntar o primeiro ingrediente, e a função devolvia sempre `[]`.

</details>

</details>
