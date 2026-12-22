# 16 · Pesquisa linear e pesquisa binária

*Semana 08 · Aula B · 90 min*

Para encontrares uma palavra num dicionário de papel, não lês todas as páginas. Abres a meio e vês para que lado fica. Hoje vais programar essa ideia, contar o trabalho que poupa e descobrir quando dá respostas erradas sem avisar.

Clica em **Começar**. Abre os ficheiros desta aula em `semana08/b`. Vais precisar de papel e lápis. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**. Assim, um teste que não acaba não prende os dos outros exercícios.

## 1. Procura do princípio ao fim · 5 min

A **pesquisa linear** vê os valores um a um. Completa `linear(a, alvo)`, em `pesquisa.py`. Devolve a **posição** do alvo ou -1. Lê cada valor uma só vez, com `valor = a[i]`.

Em `test_pesquisa.py`, testa um valor repetido. Executa `pesquisa.py` e cria `a = [4, 9, 9]` na consola.

| Expressão | Previsão | Valor |
| --- | --- | --- |
| `linear(a, 9)` | | |
| `a[linear(a, 5)]` | | |
| `bool(linear(a, 4))` | | |
| `bool(linear(a, 5))` | | |

Com `linear`, que condição diz se `x` está em `a`? ____________________

<details><summary>Consultar dica</summary>

Quando podes ter a certeza de que o alvo falta? Na tabela, escreve primeiro a posição que `linear` devolve. Que elemento é `a[-1]`? Que números contam como falsos?

<details><summary>Ver solução</summary>

```python
def linear(a, alvo):
  """Devolve a posição do alvo ou -1 se ele faltar."""
  for i in range(len(a)):
    valor = a[i]
    if valor == alvo:
      return i
  return -1
```

```python
def test_linear_repetido():
  assert linear([4, 9, 9], 9) == 1
```

Os resultados são `1`, `9`, `False` e `True`. O 5 não existe e `a[-1]` é o último elemento. O programa continua com um valor que ninguém procurou. `if linear(a, x):` engana-se nos dois sentidos. A posição 0 conta como falsa e -1 conta como verdadeiro. A condição certa é esta.

```python
linear(a, x) != -1
```

Se só quiseres saber se `x` existe, `x in a` chega. A posição serve para ires buscar ou mudar o que lá está.

</details>

</details>

## 2. Abre a lista a meio · 5 min

A **pesquisa binária** precisa de uma lista por ordem crescente. `inicio` e `fim` são a primeira e a última posição onde o alvo ainda pode estar. Em cada volta, lê a posição `(inicio + fim) // 2`. Procura 27 no papel.

`[3, 8, 12, 15, 21, 27, 34, 40, 46]`

| inicio | fim | meio | Valor lido |
| --- | --- | --- | --- |
| 0 | 8 | | |
| | | | |
| | | | |

Procura agora 13. Que valores têm `inicio` e `fim` quando podes dizer que falta? ____________

Completa o invariante. Se o alvo existir, a sua posição está ______________________________

<details><summary>Consultar dica</summary>

Se leste 21 e procuras 27, que posições já não interessam? A que acabaste de ler ainda interessa? Quando já não sobra nenhuma posição, compara `inicio` com `fim`.

<details><summary>Ver solução</summary>

```text
0  8  4  21
5  8  6  34
5  5  5  27
```

Para o 13, lês 21, 8, 12 e 15. Acabas com `inicio` em 3 e `fim` em 2. Quando `inicio` passa `fim`, já não há posições por ver.

Se o alvo existir, a sua posição está entre `inicio` e `fim`, com os dois incluídos. Um valor lido que não é o alvo sai da zona. Por isso, a zona seguinte começa em `meio + 1` ou acaba em `meio - 1`.

</details>

</details>

## 3. Completa a pesquisa binária · 10 min

Os dois testes de `binaria` já passam e a função está por acabar. O que têm em comum? ____________________

1. Em `pesquisa.py`, troca o `break` pelas duas mudanças. Usa o invariante para decidires cada uma.
2. Escreve o invariante com um `assert`, no início do corpo do ciclo. O alvo não pode estar antes de `inicio` nem depois de `fim`.
3. Um só teste pode comparar `binaria` com `linear` em centenas de casos. Escreve-o para listas de 0 a 20 números diferentes. Em cada uma, procura todos os valores que lá estão, valores entre dois vizinhos e valores fora da lista.

Alguém escreveu em `binaria` apenas `return linear(a, alvo)`. O teste do passo 3 falha? ____ Que outros erros não consegue ver?

___

<details><summary>Consultar dica</summary>

No passo 2, usa duas fatias e `not in`. No passo 3, se a lista só tiver números pares, onde ficam os ímpares? Precisas de um ciclo para o tamanho e de outro para o alvo.

<details><summary>Ver solução</summary>

Os testes entregues só procuram à volta do meio. O 8 é encontrado na primeira visita. O 9 falta e a função, com o `break`, diz sempre que falta.

```python
def binaria(a, alvo):
  """Devolve a posição do alvo ou -1 se ele faltar."""
  inicio, fim = 0, len(a) - 1
  while inicio <= fim:
    assert alvo not in a[:inicio] and alvo not in a[fim + 1:]
    meio = (inicio + fim) // 2
    valor = a[meio]
    if valor == alvo:
      return meio
    if valor < alvo:
      inicio = meio + 1
    else:
      fim = meio - 1
  return -1
```

```python
def test_binaria_igual_a_linear():
  for n in range(21):
    pares = [2 * i for i in range(n)]
    for alvo in range(-1, 2 * n + 1):
      assert binaria(pares, alvo) == linear(pares, alvo)
```

Cada volta retira pelo menos a posição `meio`. A zona encolhe sempre e o ciclo acaba.

Com `return linear(a, alvo)` o teste passa. Ele só vê a resposta e não o trabalho. Também não vê um erro que esteja nas duas funções e não diz nada sobre listas por ordenar, valores repetidos ou listas com mais de 20 números.

</details>

</details>

## 4. Apanha um ciclo que não acaba · 10 min

As três funções de `tentativas.py` têm um erro cada e passam nos testes de `test_tentativas.py`. **Uma delas nunca acaba com alguns alvos.** Usa **Parar**.

1. A linha `binaria = binaria_a` escolhe a função. Junta o teste do exercício 3 e experimenta as três.
2. Na que não acaba, conta as voltas. Se passarem de `len(a)`, lança um `ValueError` com a lista e o alvo na mensagem. Assim, um ciclo sem fim passa a ser um teste que falha.
3. Para cada função, encontra a lista **mais curta** que mostra o erro. Depois corrige-as.

| Função | Lista | Alvo | Resultado | Causa |
| --- | --- | --- | --- | --- |
| a | | | | |
| b | | | | |
| c | | | | |

Os testes entregues só usam a lista `[1, 3, 5, 7, 9]`. Nessa lista, que alvos apanhavam as três?

___

<details><summary>Consultar dica</summary>

Começa pela lista vazia e pela lista com um só número. Em cada função, compara três coisas com a tua `binaria`. São os valores iniciais, a condição do ciclo e as duas mudanças. Numa lista com um número, quanto vale `meio`?

<details><summary>Ver solução</summary>

Estas listas são as mais curtas.

```text
a  [1]  2  não acaba     inicio = meio
b  [1]  1  -1            while inicio < fim
c  []   1  IndexError    inicio, fim = 0, len(a)
```

Em `binaria_a`, com um só número, `meio` é igual a `inicio` e nada muda. Em `binaria_b`, o ciclo para quando sobra uma posição por ver. Em `binaria_c`, `fim` fica fora da lista. A função acaba por ler `a[len(a)]` quando o alvo é maior do que todos ou quando a lista está vazia.

```python
def binaria_a(a, alvo):
  inicio, fim = 0, len(a) - 1
  voltas = 0
  while inicio <= fim:
    voltas += 1
    if voltas > len(a):
      raise ValueError(f"não acaba com {a} e {alvo}")
    meio = (inicio + fim) // 2
    if a[meio] == alvo:
      return meio
    if a[meio] < alvo:
      inicio = meio
    else:
      fim = meio - 1
  return -1
```

O limite `len(a)` é seguro, porque uma pesquisa certa nunca lê a mesma posição duas vezes. As correções são `inicio = meio + 1`, `inicio <= fim` e `len(a) - 1`, por esta ordem.

Os testes entregues procuravam o valor do meio, o primeiro e um menor do que todos. Faltava ir para a direita até ao fim. O alvo 9, que é o último, apanha as funções a e b. O alvo 10 apanha a e c. Nenhum alvo apanha as três sozinho.

</details>

</details>

## 5. Conta as posições visitadas · 10 min

O programa de `pesquisa.py` procura `n` nos números de 0 a `n - 1`, onde ele falta. Retira o `assert`, que percorre a lista. Com **Contar**, vê quantas vezes corre `valor = a[i]` e quantas corre `valor = a[meio]`. Prevê as duas últimas linhas.

| n | Linear | Binária |
| --- | --- | --- |
| 8 | | |
| 16 | | |
| 32 | | |
| 1000000 | | |
| 2000000 | | |

1. Com 32 números, quantos ficam por ver depois de cada visita da binária? Escreve-os até 0. ______________________________
2. `math.log2(n)` diz quantas vezes tens de dobrar o 1 para chegar a `n`. `math.log2(8)` dá 3.0. Escreve uma expressão com o número máximo de visitas da binária para qualquer `n` positivo. ____________________

Um custo que cresce assim é `O(log n)`. Que alvo encontra cada pesquisa logo na primeira visita, com `n = 32`? ____________________

<details><summary>Consultar dica</summary>

Dobrar 1 até chegar a 32 são os mesmos passos que dividir 32 por 2 até chegar a 1. Depois ainda falta ver esse último. Quando `n` não é uma potência de 2, `log2` não dá um número inteiro. Que parte interessa?

<details><summary>Ver solução</summary>

A linear faz `n` visitas. A binária faz 4, 5, 6, 20 e 21. Duplicar `n` duplica o trabalho da linear, que é `O(n)`. Na binária acrescenta uma visita.

Ficam por ver 16, 8, 4, 2, 1 e 0 números. São seis visitas. Cinco divisões levam o 32 ao 1 e a sexta visita vê esse último.

```python
int(math.log2(n)) + 1
```

Com 1000 números, `log2` dá cerca de 9.97 e bastam 10 visitas. O resultado é também o número de algarismos de `n` em binário. Na ficha 8, cada divisão por 2 dava um deles.

A linear encontra logo o 0 e a binária o 15. A linear só precisa de menos visitas para os primeiros números da lista.

</details>

</details>

## 6. Desconfia da ordem · 5 min

Uma **precondição** é uma condição que deve ser verdadeira antes da chamada. Em `binaria`, a lista tem de estar por ordem crescente. Executa `pesquisa.py` e experimenta.

| Chamada | Previsão | Resultado |
| --- | --- | --- |
| `binaria([7, 2, 9], 7)` | | |
| `binaria(["9", "10", "11"], "9")` | | |
| `binaria(["Ana", "bia", "Caio"], "Caio")` | | |
| `binaria([9, 10, 11], "9")` | | |

Qual é o resultado menos perigoso? ____________

Alguém começou `binaria` com `if a != sorted(a):` e um `raise ValueError`. O que ganhou e o que perdeu?

___

<details><summary>Consultar dica</summary>

Segue cada chamada no papel. Como compara o Python `"10"` com `"9"`? E uma maiúscula com uma minúscula? Na pergunta, quantos elementos lê `sorted`?

<details><summary>Ver solução</summary>

Os três primeiros resultados são `-1`, apesar de o alvo estar na lista. O último é `TypeError`, o menos perigoso, porque o programa para e avisa.

Os textos comparam-se caráter a caráter. `"10"` vem antes de `"9"` e as maiúsculas vêm antes das minúsculas. As listas parecem ordenadas a quem lê, mas não ao Python. Converte os números com `int`. Passa os nomes e o alvo para minúsculas. Depois ordena com `sorted` e só então procura.

Com essa verificação, uma lista desordenada dá um erro em vez de uma resposta errada. Mas `sorted` lê a lista inteira em cada chamada e perdes a vantagem da pesquisa binária. Verifica ou ordena uma só vez, quando recebes os dados, e escreve a precondição na docstring. O `assert` do exercício 3 também apanhava as três primeiras chamadas, mas percorria a lista em cada volta.

</details>

</details>

## 7. Descobre onde entra um valor · 10 min

Com valores repetidos, `binaria` devolve uma posição qualquer. O que dá `binaria([5, 5, 5, 8, 8], 5)`? ____ E `linear`? ____

Num ficheiro novo, `lugar.py`, escreve `posicao(a, x)`. Devolve a posição do **primeiro** valor maior ou igual a `x` ou `len(a)`, se não houver nenhum. É aí que `x` entra sem estragar a ordem.

O invariante é outro. Antes de `inicio`, todos os valores são menores do que `x`. De `fim` em diante, nenhum é menor. Deduz dele os valores iniciais, a condição do ciclo e as duas mudanças. **O teu ciclo pode não acabar.**

Testa muitas listas com repetições. Que referência simples dá o valor esperado? ____________________

Duas linhas erradas do exercício 4 estão certas aqui. Quais e porquê?

___

Com duas chamadas a `posicao`, conta os inteiros de 5 a 8, inclusive, de uma lista `a`. ____________________

<details><summary>Consultar dica</summary>

Antes da primeira volta não sabes nada sobre nenhum valor. Que `inicio` e que `fim` dizem isso? Se `a[meio]` não for menor do que `x`, pode ser ele a resposta. O ciclo acaba quando não há valores por classificar. Para a referência, quantos valores ficam antes da posição certa?

<details><summary>Ver solução</summary>

`binaria` dá 2 e `linear` dá 0.

```python
def posicao(a, x):
  """Devolve a posição do primeiro valor >= x ou len(a). A lista está por ordem."""
  inicio, fim = 0, len(a)
  while inicio < fim:
    meio = (inicio + fim) // 2
    if a[meio] < x:
      inicio = meio + 1
    else:
      fim = meio
  return inicio
```

```python
from lugar import posicao


def test_igual_a_contar_os_menores():
  for n in range(20):
    a = [i // 3 * 2 for i in range(n)]
    for x in range(-1, 16):
      assert posicao(a, x) == len([v for v in a if v < x])
```

A lista tem três 0, três 2, três 4 e assim por diante. Os ímpares não existem.

`fim` começa em `len(a)` e a condição é `inicio < fim`. As duas estão certas, porque `fim` já não é uma posição por ver. A partir dela, nenhum valor é menor do que `x`. `meio` é sempre menor do que `fim`. Por isso, `fim = meio` encolhe a zona e o ciclo acaba. Com `fim = meio - 1`, perdias a resposta em `posicao([3, 5], 5)`. Uma linha só está certa ou errada em relação ao invariante.

```python
posicao(a, 9) - posicao(a, 5)
```

`a.insert(posicao(a, x), x)` junta `x` no lugar certo. Encontrar o lugar é `O(log n)`, mas `insert` empurra os seguintes e é `O(n)`.

Também podias usar `binaria` e recuar até ao primeiro repetido. Com todos os valores iguais, recuavas metade da lista.

</details>

</details>

## 8. Conta as rendas entre dois limites · 10 min

O módulo `bisect` já traz a tua função. `bisect_left(a, x)` dá o mesmo que `posicao(a, x)`. `bisect_right(a, x)` dá a posição do primeiro valor **maior** do que `x`.

```python
>>> from bisect import bisect_left, bisect_right
>>> a = [12, 15, 15, 15, 18]
```

| Expressão | Previsão | Valor |
| --- | --- | --- |
| `bisect_left(a, 15)` | | |
| `bisect_right(a, 15)` | | |
| `bisect_right(a, 16)` | | |
| `bisect_left(a, 99)` | | |

Escreve a expressão que diz quantas vezes `x` aparece em `a`. ____________________

1. `quantas`, em `rendas.py`, conta as rendas entre dois limites, inclusive. Os três testes de `test_rendas.py` passam e a função está errada. Descobre um caso, escreve o teste e corrige a função.
2. No mesmo ficheiro, escreve `a_partir_de(rendas, minimo)`, que devolve a renda mais baixa que não fica abaixo do mínimo ou `None`. Usa `bisect_left`. Que teste dá `IndexError` se te esqueceres de um caso? ____________________

<details><summary>Consultar dica</summary>

Na função entregue, para que serve o `+ 1`? Que rendas podem existir entre `maximo` e `maximo + 1`? No passo 2, a posição que `bisect_left` devolve existe sempre na lista?

<details><summary>Ver solução</summary>

Os valores são `1`, `4`, `4` e `5`. Se `x` não existir, as duas funções dão a mesma posição e a diferença é 0.

```python
bisect_right(a, x) - bisect_left(a, x)
```

`maximo + 1` só serve para inteiros. Com uma renda de 620.5 e um máximo de 620, a função contava-a. Os testes entregues só tinham rendas sem cêntimos.

```python
from bisect import bisect_left, bisect_right


def quantas(rendas, minimo, maximo):
  """Conta as rendas de minimo a maximo, inclusive. A lista está por ordem."""
  return bisect_right(rendas, maximo) - bisect_left(rendas, minimo)


def a_partir_de(rendas, minimo):
  """Devolve a renda mais baixa a partir de minimo ou None. A lista está por ordem."""
  i = bisect_left(rendas, minimo)
  if i == len(rendas):
    return None
  return rendas[i]
```

No ficheiro de testes, importa também `a_partir_de`.

```python
def test_renda_com_centimos():
  assert quantas([500, 620, 620.5], 500, 620) == 2


def test_a_partir_de():
  assert a_partir_de([450, 620], 450) == 450
  assert a_partir_de([450, 620], 451) == 620


def test_nenhuma_a_partir_de():
  assert a_partir_de([450, 620], 621) is None
  assert a_partir_de([], 0) is None
```

Sem o `if`, um mínimo maior do que todas as rendas dá `IndexError`, tal como uma lista vazia.

</details>

</details>

## 9. Decide se compensa ordenar · 5 min

No pior caso, `sorted` faz perto de `n * math.log2(n)` comparações, ou seja, `O(n log n)`. Com 1000 números são cerca de 10000. Uma pesquisa linear faz até 1000 visitas e uma binária até 10.

| Procuras | Só linear | Ordenar e usar a binária |
| --- | --- | --- |
| 1 | | |
| 100 | | |

A partir de quantas procuras compensa ordenar? ____

Escolhe a melhor estrutura.

| Pergunta | Conjunto ou lista ordenada |
| --- | --- |
| Este código existe? | |
| Que código vem a seguir? | |
| Quantos há entre 2000 e 3000? | |

<details><summary>Consultar dica</summary>

Com `k` procuras, uma forma custa `1000 * k`. A outra paga a ordenação uma só vez. Um conjunto diz quase sem trabalho se um valor existe, mas não tem posições. Consegue dizer quem é o vizinho de um valor?

<details><summary>Ver solução</summary>

Só com a linear são 1000 e 100000. A ordenar primeiro são 10010 e 11000. Com 10 procuras ainda ganha a linear, 10000 contra 10100. Compensa a partir de 11.

Se ordenasses com a seleção da ficha 15, pagavas 499500 comparações e só compensava a partir de 505 procuras.

A primeira pergunta pede um conjunto. As outras duas pedem a lista ordenada. Um dicionário também encontra uma chave depressa mas, tal como o conjunto, não sabe qual é a seguinte. Para responder, tinhas de ver todos os valores.

</details>

</details>

## 10. Analisa os pedidos a um servidor · 20 min

Um servidor regista o segundo do dia em que chega cada pedido. Os números já vêm por ordem e podem repetir-se. Com os pedidos 35990, 36000, 36590, 36600, 36600, 39599 e 39600, o programa mostra isto.

```text
Pedidos na hora 10 = 5
Mais perto de 36200 = 36000
Pico = 3 em 60 s, a partir de 36590
```

- A hora 10 vai de 36000 a 39599. O pedido 39600 já pertence à hora 11.
- O pedido mais perto de um instante pode vir antes ou depois dele. Num empate, ganha o mais antigo.
- O pico é a janela com mais pedidos. Uma janela de 60 s que começa em 100 acaba em 159. Experimenta só as que começam num pedido. Num empate, ganha a primeira.
- Sem pedidos, as duas últimas funções devolvem `None` e o programa mostra `Sem pedidos`.

Escreve três funções, uma por linha da saída. Só o programa principal usa `print`. Usa `bisect_left` em todas. As duas primeiras têm de ser `O(log n)`.

| Função e parâmetros | Referência simples | Casos de fronteira |
| --- | --- | --- |
| | | |
| | | |
| | | |

Escreve primeiro os testes. Compara cada função com a sua referência, que pode percorrer a lista toda, em muitas listas com repetições. `abs(a - b)` dá a distância entre dois números.

Uma janela que não começa num pedido pode ter mais pedidos do que todas as outras? Porquê?

___

- [ ] Experimentei uma lista vazia, um só pedido e instantes antes do primeiro e depois do último.

<details><summary>Consultar dica</summary>

Uma hora tem 3600 segundos. Que duas posições limitam os pedidos dessa hora? `bisect_left` dá o primeiro pedido que não vem antes do instante. O outro candidato está ao lado, se existir. No pico, uma janela que começa no pedido da posição `i` acaba antes de que valor?

<details><summary>Ver solução</summary>

Este é um módulo possível, em `servidor.py`.

```python
from bisect import bisect_left


def na_hora(pedidos, hora):
  """Devolve quantos pedidos chegaram nessa hora. A lista está por ordem."""
  return bisect_left(pedidos, (hora + 1) * 3600) - bisect_left(pedidos, hora * 3600)


def mais_perto(pedidos, instante):
  """Devolve o pedido mais perto do instante ou None. A lista está por ordem."""
  if not pedidos:
    return None
  i = bisect_left(pedidos, instante)
  if i == 0:
    return pedidos[0]
  if i == len(pedidos):
    return pedidos[-1]
  if instante - pedidos[i - 1] <= pedidos[i] - instante:
    return pedidos[i - 1]
  return pedidos[i]


def pico(pedidos, largura):
  """Devolve (início, quantos) da janela com mais pedidos ou None."""
  melhor = None
  maximo = 0
  for i, inicio in enumerate(pedidos):
    quantos = bisect_left(pedidos, inicio + largura) - i
    if quantos > maximo:
      melhor = (inicio, quantos)
      maximo = quantos
  return melhor


if __name__ == "__main__":
  pedidos = [35990, 36000, 36590, 36600, 36600, 39599, 39600]
  if pedidos:
    print("Pedidos na hora 10 =", na_hora(pedidos, 10))
    print("Mais perto de 36200 =", mais_perto(pedidos, 36200))
    inicio, quantos = pico(pedidos, 60)
    print(f"Pico = {quantos} em 60 s, a partir de {inicio}")
  else:
    print("Sem pedidos")
```

Estes são os testes, em `test_servidor.py`.

```python
from servidor import mais_perto, na_hora, pico


def listas():
  """Devolve listas ordenadas, de 0 a 14 números, com repetições."""
  return [sorted([i * i % 23 for i in range(n)]) for n in range(15)]


def test_limites_da_hora():
  pedidos = [3599, 3600, 3600, 7199, 7200]
  assert na_hora(pedidos, 0) == 1
  assert na_hora(pedidos, 1) == 3
  assert na_hora(pedidos, 2) == 1


def test_na_hora_igual_a_referencia():
  for lista in listas():
    pedidos = [900 * x for x in lista]
    for hora in range(24):
      certos = [p for p in pedidos if hora * 3600 <= p < (hora + 1) * 3600]
      assert na_hora(pedidos, hora) == len(certos)


def test_mais_perto_igual_a_referencia():
  for pedidos in listas()[1:]:
    for instante in range(-2, 26):
      esperado = min(pedidos, key=lambda p: abs(p - instante))
      assert mais_perto(pedidos, instante) == esperado


def test_pico_igual_a_referencia():
  for pedidos in listas()[1:]:
    for largura in range(1, 26):
      contagens = [len([p for p in pedidos if t <= p < t + largura]) for t in range(23)]
      inicio, quantos = pico(pedidos, largura)
      assert quantos == max(contagens)
      assert inicio == min(p for p in pedidos if contagens[p] == quantos)


def test_sem_pedidos():
  assert na_hora([], 10) == 0
  assert mais_perto([], 10) is None
  assert pico([], 60) is None
```

`min` com `key` dá o primeiro dos empatados, que é o mais antigo, porque a lista está por ordem.

Sem `if i == 0`, a função lia `pedidos[-1]`. Um instante antes de todos os pedidos dava o último do dia, sem nenhum erro.

Não pode. Se uma janela não começar num pedido, podes atrasar o início até ao primeiro que ela contém. Não perdes nenhum e podes ganhar outros no fim. `pico` faz uma pesquisa binária por pedido e custa `O(n log n)`. A referência do teste experimenta todos os segundos.

Se os pedidos chegassem fora de ordem, ordenavas uma só vez, no programa principal. Dentro de cada função, pagavas a ordenação em todas as chamadas.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Escolhe o escalão certo · 10 min

Um museu inventado cobra pela idade. Até aos 3 anos não se paga. Dos 4 aos 17 são 3 €, dos 18 aos 64 são 8 € e a partir dos 65 são 5 €.

Em `museu.py`, escreve `preco(idade)` sem cadeias de `if`. Usa duas constantes, `LIMITES = [4, 18, 65]` e `PRECOS = [0, 3, 8, 5]`, e uma função de `bisect`. Uma idade negativa lança `ValueError`.

Num teste, compara todas as idades de 0 a 120 com uma referência escrita com `if`.

1. Escolheste `bisect_left` ou `bisect_right`? ____________ Com a outra, que idades pagam o preço errado? ____________
2. Por que há mais um preço do que limites? ____________________

<details><summary>Consultar dica</summary>

Para uma pessoa com 4 anos, que posição de `PRECOS` queres? Que dá cada uma das funções com `LIMITES` e 4?

<details><summary>Ver solução</summary>

```python
from bisect import bisect_right

LIMITES = [4, 18, 65]
PRECOS = [0, 3, 8, 5]


def preco(idade):
  """Devolve o preço do bilhete para uma idade."""
  if idade < 0:
    raise ValueError(f"{idade} não é uma idade")
  return PRECOS[bisect_right(LIMITES, idade)]
```

```python
import pytest
from museu import preco


def referencia(idade):
  if idade < 4:
    return 0
  if idade < 18:
    return 3
  if idade < 65:
    return 8
  return 5


def test_igual_a_referencia():
  for idade in range(121):
    assert preco(idade) == referencia(idade)


def test_idade_negativa():
  with pytest.raises(ValueError, match="-1 não é uma idade"):
    preco(-1)
```

`bisect_right` conta os limites que a pessoa já atingiu, incluindo o que é igual à idade. Com `bisect_left`, só quem tem exatamente 4, 18 ou 65 anos paga mal. Um teste com 10, 30 e 70 anos não dava por nada.

Três limites cortam as idades em quatro partes. Para mudar os preços, mudas os dados e não o código.

</details>

</details>

### B. Encontra a versão que estragou o programa · 10 min

Um programa tem 1000 versões, numeradas a partir de 1. Uma delas trouxe um erro que ficou em todas as seguintes. Cada teste demora 10 minutos. Quanto demoras, no pior caso, a testar por ordem? ____ E a cortar ao meio? ____

Em `falhas.py`, escreve `primeira_falha(n, falha)`. O segundo parâmetro é uma função. `falha(v)` diz se a versão `v` falha. Se nenhuma falhar, devolve `None`.

Testa todas as posições do erro em programas com 0 a 30 versões. Num teste à parte, conta as chamadas a `falha` com 1000 versões.

O que devolve a tua função se a versão 40 falhar, a 41 funcionar e as seguintes falharem?

___

<details><summary>Consultar dica</summary>

É a função `posicao` do exercício 7, mas sem lista. Em vez de leres `a[meio]`, chamas `falha(meio)`. Para o teste, cria a função com uma `lambda`. Para contar, usa uma função que acrescente cada versão a uma lista.

<details><summary>Ver solução</summary>

```python
def primeira_falha(n, falha):
  """Devolve a primeira versão, de 1 a n, que falha ou None."""
  inicio, fim = 1, n + 1
  while inicio < fim:
    meio = (inicio + fim) // 2
    if falha(meio):
      fim = meio
    else:
      inicio = meio + 1
  if inicio > n:
    return None
  return inicio
```

```python
from falhas import primeira_falha


def test_todas_as_posicoes():
  for n in range(31):
    for m in range(1, n + 1):
      assert primeira_falha(n, lambda v: m <= v <= n) == m
    assert primeira_falha(n, lambda v: False) is None


testadas = []


def falha_sempre(v):
  testadas.append(v)
  return True


def test_poucas_chamadas():
  assert primeira_falha(1000, falha_sempre) == 1
  assert len(testadas) == 10
```

Por ordem, no pior caso são 1000 testes, quase sete dias. A cortar ao meio bastam 10, menos de duas horas.

Se a versão 41 funcionar, a precondição é falsa. A função dá 40 ou 42, conforme as versões que calhar testar. Com 1000 versões dá 40, porque nunca chega a ver a 41.

</details>

</details>

### C. Procura o início de um registo circular · 15 min

Uma campainha guarda a hora dos últimos toques. Quando a lista enche, escreve por cima do mais antigo. `[50, 60, 10, 20, 30, 40]` está por ordem se começares no 10. Todos os valores são diferentes.

Em `campainha.py`, escreve `mais_antigo(a)`, que devolve a **posição** do menor valor em `O(log n)`. A lista tem pelo menos um valor.

1. Escreve primeiro o invariante. ______________________________
2. Testa todas as rotações de listas com 1 a 20 valores. Que referência usas? ____________________

Alguém comparou `a[meio]` com `a[inicio]` em vez de `a[fim]`. Que listas o enganam? Porquê?

___

<details><summary>Consultar dica</summary>

Se `a[meio]` for maior do que `a[fim]`, a lista deu a volta entre os dois. De que lado fica o menor? E se for menor, pode o próprio `meio` ser a resposta? Para criares uma rotação, junta duas fatias.

<details><summary>Ver solução</summary>

O menor valor está entre `inicio` e `fim`, com os dois incluídos.

```python
def mais_antigo(a):
  """Devolve a posição do menor valor de uma lista ordenada que deu a volta."""
  inicio, fim = 0, len(a) - 1
  while inicio < fim:
    meio = (inicio + fim) // 2
    if a[meio] > a[fim]:
      inicio = meio + 1
    else:
      fim = meio
  return inicio
```

```python
from campainha import mais_antigo


def test_todas_as_rotacoes():
  for n in range(1, 21):
    ordenada = [10 * i for i in range(n)]
    for k in range(n):
      a = ordenada[k:] + ordenada[:k]
      assert mais_antigo(a) == a.index(min(a))
```

Aqui `inicio < fim` está certo com `fim` incluído. Quando sobra uma posição, ela é a resposta e não precisas de a ler. Na pesquisa binária ainda faltava saber se o último valor era o alvo.

Com `a[inicio]`, há listas que enganam a função, como `[10, 20, 30]`, que não deu a volta. Aí, `a[meio]` é maior do que `a[inicio]`, tal como em `[20, 30, 10]`. O menor está no início num caso e no fim no outro. A comparação com `a[fim]` distingue-os.

</details>

</details>
