# 21 · Experiências aleatórias e estatística descritiva

*Semana 11 · Aula A · 90 min*

Quantas caixas de cereais tens de abrir para completares uma coleção de dinossauros? Podes comprá-las ou programar mil famílias que as compram por ti. Hoje vais simular o acaso, resumir muitos resultados em poucos números e testar programas cujo resultado depende da sorte.

Clica em **Começar**. Abre os ficheiros desta aula em `semana11/a`. Faz sempre a previsão antes de executar. Escreve os testes de cada exercício no seu próprio ficheiro `test_*.py` e clica no código desse ficheiro antes de usares **Ctrl+T**.

## 1. Repete o acaso · 5 min

`Random(5)` cria um **gerador** com a **semente** 5. `randrange(100)` escolhe um inteiro de 0 a 99. `randint(1, 6)` escolhe um inteiro de 1 a 6, com os dois incluídos.

Executa `sementes.py`, que cria os geradores `a` e `b`. Continua na consola, pela ordem.

| Expressão | Previsão | Valor |
| --- | --- | --- |
| `nove(a) == nove(b)` | | |
| `nove(a) == nove(a)` | | |
| `nove(a) == nove(b)` | | |
| `nove(Random(5)) == nove(Random(5))` | | |
| `max([a.randrange(6) for i in range(1000)])` | | |
| `max([a.randint(1, 6) for i in range(1000)])` | | |

Duas funções têm de receber os mesmos nove números. O que fazes?

___

<details><summary>Consultar dica</summary>

Imagina que cada semente é um livro com uma lista de números já escrita. O gerador é um marcador nesse livro. Em que página está cada marcador depois da segunda linha?

<details><summary>Ver solução</summary>

Os valores são `True`, `False`, `False`, `True`, `5` e `6`.

A semente decide a sequência toda. Na primeira linha, os dois geradores leem os primeiros nove números. Na segunda, `a` avança duas vezes. Na terceira, `b` ainda vai nos segundos nove e `a` já vai nos quartos. Dois geradores acabados de criar com a mesma semente voltam a dar o mesmo.

`randrange(6)` funciona como `range(6)` e nunca dá 6. `randint(1, 6)` inclui o 6.

O mais simples é guardar os nove números numa lista e dar essa lista às duas funções. Também podes criar um gerador para cada uma, com a mesma semente. Usar o mesmo gerador duas vezes dá números diferentes.

</details>

</details>

## 2. Faz uma rifa justa · 10 min

Um gerador tem também estes métodos.

- `choice(lista)` escolhe um elemento.
- `shuffle(lista)` baralha a própria lista.
- `sample(lista, k)` devolve uma lista nova com `k` elementos, de posições diferentes.

`rifa.py` corre sem mensagens de erro, mas nenhuma das três funções cumpre a sua docstring. Os nomes são todos diferentes e `quantos` nunca passa do número de nomes.

1. Executa. Que duas funções dão logo uma resposta errada? ____________________
2. A outra parece certa. Chama-a num teste com 100 geradores, de sementes 0 a 99. Que erro aparece? ____________ Com uma só semente, em quantas de cada cinco não davas por ele? ____
3. Corrige as três. Em `premiados`, chega criar o gerador antes do ciclo? ____ Porquê? ____________________
4. Em `test_rifa.py`, testa cada função com 100 sementes. Um teste não pode depender do nome que sai com uma certa semente.

<details><summary>Consultar dica</summary>

`shuffle` parece-se com o método `sort` das listas. O que devolve `sort`? Em `premiados`, quantas vezes recomeça a sequência? Para os testes, pensa no que é verdade seja qual for o sorteio. Que nomes podem sair? Quantos? Com repetições?

<details><summary>Ver solução</summary>

`ordem` dá `None` e `premiados` repete a mesma pessoa. `vencedor` dá `IndexError` com algumas sementes. `randint(0, 4)` pode dar 4 e a lista só vai até à posição 3. Acontece em uma de cada cinco vezes. Nas outras quatro, não davas por nada.

```python
from random import Random


def vencedor(nomes, gerador):
  """Devolve um dos nomes. Todos têm a mesma probabilidade."""
  return gerador.choice(nomes)


def ordem(nomes, gerador):
  """Devolve uma lista nova com os nomes por uma ordem ao acaso."""
  nova = nomes[:]
  gerador.shuffle(nova)
  return nova


def premiados(nomes, quantos, semente):
  """Devolve uma lista com pessoas premiadas, todas diferentes."""
  return Random(semente).sample(nomes, quantos)
```

```python
from random import Random

from rifa import ordem, premiados, vencedor

NOMES = ["Ana", "Rui", "Eva", "Gil"]


def test_vencedor():
  saidos = [vencedor(NOMES, Random(semente)) for semente in range(100)]
  assert set(saidos) == set(NOMES)


def test_ordem():
  nomes = NOMES[:]
  ordens = [ordem(nomes, Random(semente)) for semente in range(100)]
  assert nomes == NOMES
  for nova in ordens:
    assert sorted(nova) == sorted(NOMES)
  assert any(nova != NOMES for nova in ordens)


def test_premiados():
  for semente in range(100):
    lista = premiados(NOMES, 3, semente)
    assert len(lista) == 3
    assert len(set(lista)) == 3
    assert set(lista) <= set(NOMES)
    assert lista == premiados(NOMES, 3, semente)
  primeiros = [premiados(NOMES, 1, semente)[0] for semente in range(100)]
  assert set(primeiros) == set(NOMES)
```

Dentro do ciclo, cada `Random(semente)` recomeça a sequência no mesmo ponto e `choice` escolhe sempre o mesmo. Antes do ciclo, os sorteios já são diferentes, mas o mesmo nome pode sair duas vezes. `sample` não repete posições.

`return gerador.choice(nomes)` nunca sai da lista. `nomes[gerador.randrange(len(nomes))]` também está certo.

O último `assert` do primeiro teste exige que saiam todos os nomes. Com `randint(0, len(nomes) - 2)`, nunca havia erro e o Gil nunca ganhava.

</details>

</details>

## 3. Descobre os dados viciados · 10 min

Num jogo de tabuleiro, o peão avança a soma de dois dados. Os três testes de `test_avanco.py` passam. Executa `avanco.py`, que mostra um `#` por cada vez que saiu uma soma.

1. Há 36 pares possíveis, de `(1, 1)` a `(6, 6)`, todos com a mesma probabilidade. Quantos somam 2? ____ E 7? ____
2. O que está errado no desenho? ____________________
3. No mesmo ficheiro, escreve `pares()`. Percorre os 36 casos e devolve um dicionário, de cada soma para o número de pares.
4. Escreve um teste que falhe. Faz 6000 lançamentos com uma semente à tua escolha. Compara a **fração** de somas iguais a 7 com o valor exato, que sai de `pares()`. Usa `pytest.approx` com `abs=0.03`.
5. Corrige `avanco`.

Com a soma 4 em vez de 7, o teste apanhava este erro? ____ Porquê?

___

<details><summary>Consultar dica</summary>

Para contares os 36 casos, precisas de dois ciclos encaixados. No passo 4, a fração é o número de setes a dividir por 6000. Na última pergunta, quantas somas diferentes há de 2 a 12? Se todas saíssem o mesmo número de vezes, que fração tinha cada uma? Compara com a fração certa do 4.

<details><summary>Ver solução</summary>

Só um par soma 2 e seis pares somam 7. O 7 devia sair seis vezes mais do que o 2. No desenho, as linhas têm todas comprimentos parecidos. Falta a subida até ao 7 e a descida até ao 12.

```python
def avanco(gerador):
  """Devolve a soma de dois dados de seis faces."""
  return gerador.randint(1, 6) + gerador.randint(1, 6)


def pares():
  """Devolve, para cada soma, quantos dos 36 pares a dão."""
  contagens = {}
  for a in range(1, 7):
    for b in range(1, 7):
      contagens[a + b] = contagens.get(a + b, 0) + 1
  return contagens
```

Junta estes testes aos que já tinhas. Precisas de `import pytest` e de importar também `pares`.

```python
def test_pares():
  contagens = pares()
  assert sum(contagens.values()) == 36
  assert (contagens[2], contagens[7], contagens[12]) == (1, 6, 1)


def test_fracao_de_setes():
  gerador = Random(1)
  somas = [avanco(gerador) for i in range(6000)]
  assert somas.count(7) / 6000 == pytest.approx(pares()[7] / 36, abs=0.03)
```

`randint(2, 12)` dá as 11 somas com a mesma probabilidade, 1/11, perto de 0.09. O valor certo para o 7 é 6/36, perto de 0.17.

Com a soma 4, o teste passava. O valor certo é 3/36, perto de 0.083. A versão errada dá quase o mesmo e a diferença cabe na tolerância. Escolhe o caso em que o erro que receias mais se nota.

Os três testes entregues só perguntavam que somas saem. Não perguntavam quantas vezes. Uma simulação pode ter todos os valores dentro dos limites e estar errada.

</details>

</details>

## 4. Mede o centro e a dispersão · 10 min

A **mediana** é o valor do meio, depois de ordenares. Se houver dois no meio, é a média deles. O **desvio padrão** diz se os valores estão perto ou longe da média. Eleva ao quadrado a distância de cada valor à média, faz a média desses quadrados e calcula a raiz quadrada.

| Lista | Média | Mediana | Desvio padrão |
| --- | --- | --- | --- |
| `[10, 2, 4, 4]` | | | |
| `[6, 6, 6]` | | | |
| `[7]` | | | |

Em `resumo.py`, escreve `mediana(valores)` e `desvio(valores)`. Sem valores, devolvem `None`. Nenhuma altera a lista.

O módulo `statistics` já traz `mean`, `median` e `pstdev`, por esta ordem a média, a mediana e o desvio padrão. Num teste, compara as tuas funções com as dele em 200 listas ao acaso, de 1 a 20 números.

Esse módulo tem também `stdev`, que divide por `n - 1` em vez de `n`. Usa-se para estimar o desvio de um conjunto maior a partir de uma amostra. Aqui descreves os valores que tens e por isso usas `pstdev`.

Se somares as distâncias à média com o seu sinal, sem o quadrado, quanto dá sempre? ____

<details><summary>Consultar dica</summary>

Calcula primeiro o caso de quatro valores no papel. As distâncias à média são 5, -3, -1 e -1. Na mediana, que posições ficam no meio com 4 valores? E com 5? A raiz quadrada está no módulo `math`.

<details><summary>Ver solução</summary>

```text
[10, 2, 4, 4]   5   4   3
[6, 6, 6]       6   6   0
[7]             7   7   0
```

Na primeira lista, os quadrados são 25, 9, 1 e 1. A média deles é 9 e a raiz é 3.

```python
import math


def media(valores):
  """Devolve a média ou None se não houver valores."""
  if not valores:
    return None
  return sum(valores) / len(valores)


def mediana(valores):
  """Devolve o valor do meio, depois de ordenar, ou None."""
  if not valores:
    return None
  ordenados = sorted(valores)
  meio = len(ordenados) // 2
  if len(ordenados) % 2 == 1:
    return ordenados[meio]
  return (ordenados[meio - 1] + ordenados[meio]) / 2


def desvio(valores):
  """Devolve o desvio padrão ou None se não houver valores."""
  if not valores:
    return None
  centro = media(valores)
  return math.sqrt(media([(valor - centro) ** 2 for valor in valores]))
```

```python
from random import Random
from statistics import median, pstdev

import pytest
from resumo import desvio, media, mediana


def test_quatro_valores():
  valores = [10, 2, 4, 4]
  assert mediana(valores) == 4
  assert desvio(valores) == 3
  assert valores == [10, 2, 4, 4]


def test_sem_valores():
  assert media([]) is None
  assert mediana([]) is None
  assert desvio([]) is None


def test_igual_ao_modulo():
  gerador = Random(1)
  for i in range(200):
    n = gerador.randint(1, 20)
    valores = [gerador.randint(-50, 50) for j in range(n)]
    assert mediana(valores) == median(valores)
    assert desvio(valores) == pytest.approx(pstdev(valores))
```

A soma das distâncias com sinal dá sempre 0, sem contar com os arredondamentos. As que ficam acima da média compensam as que ficam abaixo. O quadrado torna-as todas positivas.

Os testes ao acaso chegam aos casos par, ímpar e com um só valor. A lista vazia precisa de um teste à parte, porque `median` e `pstdev` dão um erro com ela. `stdev` também dá erro com um só valor, porque `n - 1` é 0.

</details>

</details>

## 5. Escolhe a medida que responde · 5 min

`respostas` tem os tempos de seis pedidos a um jogo em rede, em milissegundos. `premios` tem os prémios de 100 raspadinhas de 1 €. A **amplitude** é o maior valor menos o menor.

```python
>>> from statistics import mean, median
>>> respostas = [12, 14, 13, 12, 15, 300]
>>> premios = [0] * 99 + [50]
```

| Medida | `respostas` | `premios` |
| --- | --- | --- |
| Média | | |
| Mediana | | |
| Amplitude | | |

1. Que medida descreve um pedido típico? ____________ O que esconde? ____________________
2. Que medida diz se quem vende raspadinhas ganha dinheiro? ____________

Um colega apagou o 300 «porque estragava a média». Que lhe perguntas?

___

<details><summary>Consultar dica</summary>

Muda o 300 para 3000 e vê que medidas mudam. Quantos pedidos demoraram mais do que a média? Para a segunda pergunta, quanto paga quem vende, no total, pelas 100 raspadinhas? Que medida permite calcular um total?

<details><summary>Ver solução</summary>

Em `respostas`, a média é 61, a mediana é 13.5 e a amplitude é 288. Em `premios` são 0.5, 0 e 50.

Só um pedido passou da média. Um **valor extremo** puxou-a para um tempo que nenhum pedido teve. A mediana, 13.5, descreve melhor um pedido típico. Mas esconde que um em cada seis demorou muito, e quem joga nota essa pausa.

Quem vende usa a média. Recebe 1 € e paga em média 0.50 €. A mediana, 0, diz que a maioria não ganha nada. Esconde o prémio que se tem de pagar.

Pergunta-lhe se o 300 é um erro de medição ou um pedido que demorou mesmo. Um erro confirmado pode sair, desde que o escrevas no relatório. Um valor verdadeiro fica. Se incomoda, mostra a mediana e o máximo.

</details>

</details>

## 6. Decide quantas vezes chega · 10 min

Lançar os dados 100 vezes dá uma **estimativa** da fração de setes. Outra semente dá outra. Vais medir quanto variam.

Em `repetir.py`, um ficheiro novo, importa o teu `avanco` e escreve duas funções.

- `estimativa(n, gerador)` devolve a fração de somas iguais a 7 em `n` lançamentos.
- `estimativas(n, quantas, semente)` devolve uma lista com `quantas` estimativas de `n` lançamentos.

Testa-as em `test_repetir.py`. Depois, na consola, calcula a média e o `pstdev` de `estimativas(n, 200, 1)`. O valor exato é 6/36, perto de 0.1667.

| `n` | Média | Desvio padrão |
| --- | --- | --- |
| 100 | | |
| 400 | | |
| 1600 | | |

1. Quando `n` fica quatro vezes maior, o que acontece ao desvio? ____________________
2. Queres um desvio dez vezes menor. Quantas vezes mais lançamentos fazes? ____
3. Um colega obteve um desvio de 0.0 nas três linhas. Que erro procuras no código? ____________________

No exercício 3, usaste 6000 lançamentos e uma tolerância de 0.03. Com 100 lançamentos, essa tolerância servia? Porquê?

___

<details><summary>Consultar dica</summary>

Quantos geradores precisas de criar em `estimativas`? Para a segunda pergunta, começa por ver que `n` corta o desvio ao meio. E por quatro? Para a última, compara 0.03 com o desvio da primeira linha da tabela.

<details><summary>Ver solução</summary>

```python
from random import Random

from avanco import avanco


def estimativa(n, gerador):
  """Devolve a fração de somas iguais a 7 em n lançamentos."""
  somas = [avanco(gerador) for i in range(n)]
  return somas.count(7) / n


def estimativas(n, quantas, semente):
  """Devolve uma lista de estimativas, todas com n lançamentos."""
  gerador = Random(semente)
  return [estimativa(n, gerador) for i in range(quantas)]
```

```python
from random import Random

import pytest
from repetir import estimativa, estimativas


def test_estimativa():
  gerador = Random(1)
  assert estimativa(6000, gerador) == pytest.approx(6 / 36, abs=0.03)
  assert estimativa(1, gerador) in [0, 1]


def test_estimativas():
  lista = estimativas(100, 20, 1)
  assert len(lista) == 20
  assert lista == estimativas(100, 20, 1)
  assert len(set(lista)) > 1
```

As médias ficam todas perto de 0.167. O desvio anda perto de 0.037, 0.019 e 0.009. Quando `n` fica quatro vezes maior, o desvio passa para perto de metade. Para o dividires por 10, precisas de 100 vezes mais lançamentos. Uma casa decimal a mais sai cara.

Um desvio de 0.0 diz que as 200 estimativas são iguais. O colega criou o gerador dentro do ciclo e repetiu 200 vezes a mesma experiência.

Com 6000 lançamentos, o desvio é perto de 0.005. A tolerância de 0.03 vale seis desvios e um programa certo quase nunca sai dela. Com 100, o desvio é maior do que 0.03. Um programa certo falhava com perto de quatro em cada dez sementes. Escolhe primeiro o número de repetições e só depois a tolerância.

</details>

</details>

## 7. Prepara um dado falso · 10 min

Noutro jogo, cada jogada começa com um dado. Se sair 6, somas 6 pontos e lanças outra vez. Se sair outro número, somas esse número e a jogada acaba. Ao terceiro 6 seguido, a jogada acaba com 0 pontos.

Em `jogada.py`, um ficheiro novo, escreve `pontos(gerador)`, que faz uma jogada com `gerador.randint(1, 6)` e devolve os pontos.

Três 6 seguidos só saem uma vez em 216. Para testares esse caso, não esperes por ele. `pontos` aceita qualquer objeto com um método `randint`. Em `test_jogada.py`, escreve a classe `Falso`. `Falso([6, 2])` recebe os valores preparados e cada chamada a `randint(a, b)` devolve o seguinte.

| Valores preparados | Pontos |
| --- | --- |
| `[4]` | |
| `[6, 2]` | |
| `[6, 6, 5]` | |
| `[6, 6, 6]` | |

Testa os quatro casos. Alguém escreveu `randint(1, 5)` em `pontos`. Esses testes falham? ____ Porquê? ____________________

Escreve com `Random` um teste que apanhe esse erro.

<details><summary>Consultar dica</summary>

Quantos lançamentos pode ter uma jogada, no máximo? Em `Falso`, guarda a lista num atributo. Que método das listas retira e devolve o primeiro? Para o último teste, faz muitas jogadas e junta os resultados num conjunto. Que pontos são possíveis? E que pontos nunca aparecem?

<details><summary>Ver solução</summary>

Os pontos são 4, 8, 17 e 0.

```python
def pontos(gerador):
  """Faz uma jogada e devolve os pontos. Três 6 seguidos valem 0."""
  soma = 0
  for i in range(3):
    dado = gerador.randint(1, 6)
    soma += dado
    if dado != 6:
      return soma
  return 0
```

```python
from random import Random

from jogada import pontos


class Falso:
  """Um gerador que devolve valores preparados."""

  def __init__(self, valores):
    self.valores = valores[:]

  def randint(self, a, b):
    return self.valores.pop(0)


def test_casos_preparados():
  casos = [([4], 4), ([6, 2], 8), ([6, 6, 5], 17), ([6, 6, 6], 0)]
  for valores, esperado in casos:
    falso = Falso(valores)
    assert pontos(falso) == esperado
    assert falso.valores == []


def test_pontos_possiveis():
  gerador = Random(1)
  saidos = {pontos(gerador) for i in range(5000)}
  assert saidos == {0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17}
```

Com `randint(1, 5)`, os testes com `Falso` passam todos. O dado falso ignora os limites que recebe. Verifica o que a função faz com cada valor e não que valores ela pede. O teste com `Random` vê que nunca saem mais de 5 pontos.

Cada tipo de teste apanha erros que o outro não vê. Se `pontos` criasse o seu próprio gerador lá dentro, não podias dar-lhe o falso. É por isso que as funções desta ficha o recebem como argumento.

`falso.valores == []` confirma que não ficaram lançamentos por fazer. Se `pontos` fizesse um a mais, `pop(0)` dava `IndexError`.

O 6 e o 12 nunca aparecem. Depois de um 6 há sempre outro lançamento.

</details>

</details>

## 8. Compara as duas pesquisas · 10 min

`visitas.py` tem as pesquisas linear e binária da ficha 16. Aqui, devolvem quantas posições leram. Calcula no papel o resultado de `medianas(4, [0, 3])`. ____________

Em `experiencia.py`, escreve as duas funções.

- `consultas(n, quantidade, semente)` devolve uma lista com essa quantidade de alvos ao acaso, de 0 a `n - 1`.
- `medianas(n, alvos)` procura cada alvo nos números de 0 a `n - 1`, com as duas pesquisas. Devolve um par com a mediana das visitas da linear e a da binária. `alvos` nunca está vazia.

`test_consultas` já passa com o código entregue. Que erro deixa escapar? ____________________ Melhora-o e junta o caso que calculaste.

Executa `experiencia.py`. O programa grava `medidas.csv`, que vais usar na ficha 22.

| `n = 256` | Linear | Binária |
| --- | --- | --- |
| 101 alvos ao acaso | | |
| Todos os alvos, `range(256)` | | |

1. Explica o primeiro número da linear a quem não sabe o que é uma mediana. ____________________
2. Alguém sorteou uns alvos para a linear e outros para a binária. O que se estraga na comparação?

___

<details><summary>Consultar dica</summary>

Numa das funções, o gerador nasce uma só vez. Na outra, constrói duas listas de contagens a partir da mesma lista de alvos. Para melhorares o teste, olha para os valores que o código entregue devolve.

<details><summary>Ver solução</summary>

Para 0 e 3, a linear lê 1 e 4 posições e a binária lê 2 e 3. O resultado é `(2.5, 2.5)`.

```python
def consultas(n, quantidade, semente):
  """Devolve uma lista de alvos ao acaso, de 0 a n - 1."""
  gerador = Random(semente)
  return [gerador.randrange(n) for i in range(quantidade)]


def medianas(n, alvos):
  """Devolve as medianas das visitas da linear e da binária."""
  dados = list(range(n))
  a = [linear(dados, alvo) for alvo in alvos]
  b = [binaria(dados, alvo) for alvo in alvos]
  return median(a), median(b)
```

```python
def test_dois_alvos():
  assert medianas(4, [0, 3]) == (2.5, 2.5)


def test_saem_todos_os_alvos():
  alvos = consultas(8, 1000, 42)
  assert set(alvos) == set(range(8))
```

O teste entregue aceitava alvos todos iguais. O teste novo falha com eles. Falha também com `randint(0, n)`, que pode dar 8, e com um gerador criado dentro do ciclo.

Com todos os alvos, as medianas são 128.5 e 8. São os valores exatos. Com 101 alvos ao acaso, a linear fica quase sempre entre 100 e 155, conforme a semente. A binária dá 7 ou 8.

Uma explicação possível é «em metade das procuras, a linear leu no máximo este número de posições». A mediana não diz nada sobre as piores, que leem 256.

Viste que os alvos bastam para mudar a mediana da linear de 100 para 155. Com alvos diferentes, parte da diferença vinha deles e não dos algoritmos. Com os mesmos, só muda a pesquisa.

</details>

</details>

## 9. Completa a coleção de dinossauros · 20 min

Cada caixa de cereais traz um de `n` dinossauros, ao acaso. Quantas caixas abre uma família até os ter todos?

Em `colecao.py`, um ficheiro novo, escreve quatro funções.

- `caixas(n, gerador)` devolve quantas caixas se abriram até haver `n` dinossauros diferentes. Cada caixa traz `gerador.randrange(n)`. Se `n` for menor do que 1, dá `ValueError`.
- `simular(n, vezes, semente)` devolve uma lista com os resultados de `vezes` coleções, todas com o mesmo gerador.
- `chegam(resultados, percentagem)` devolve o menor número de caixas que chegou para, pelo menos, essa percentagem das coleções. A lista nunca está vazia. A percentagem é um inteiro de 1 a 100. Com `[9, 3, 4, 4]`, 25 dá 3, 26 dá 4 e 76 dá 9.
- `gravar(caminho, resultados)` grava um CSV com as colunas `caixas,vezes`. Tem uma linha por cada resultado diferente, por ordem crescente. Sem resultados, grava só o cabeçalho.

Escreve os testes em `test_colecao.py`. Usa um gerador falso, `tmp_path` e uma comparação com a média exata, `n * (1 + 1/2 + ... + 1/n)`. Para `n = 3` é 5.5. Justifica a tolerância.

___

Simula 1000 coleções de 6 dinossauros.

| Média | Mediana | `chegam(r, 90)` | Média exata |
| --- | --- | --- | --- |
| | | | |

Uma família quer completar a coleção e pergunta quantas caixas deve comprar. Que número lhe dás? Porquê?

___

- [ ] Nenhum dos meus testes pode falhar com outra semente.

<details><summary>Consultar dica</summary>

Que estrutura ignora os repetidos? Em `chegam`, ordena. Depois de veres `k` resultados, que percentagem já cobriste? Compara sem dividir, para não dependeres de arredondamentos. Em `gravar`, uma ferramenta da ficha 11 faz a contagem. Para a tolerância, calcula a média com várias sementes e vê até onde se afasta de 5.5.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `colecao.py`.

```python
import csv
from collections import Counter
from random import Random


def caixas(n, gerador):
  """Abre caixas até ter n dinossauros diferentes e diz quantas abriu."""
  if n < 1:
    raise ValueError("falta pelo menos um dinossauro")
  vistos = set()
  abertas = 0
  while len(vistos) < n:
    vistos.add(gerador.randrange(n))
    abertas += 1
  return abertas


def simular(n, vezes, semente):
  """Devolve quantas caixas abriu cada uma das famílias."""
  gerador = Random(semente)
  return [caixas(n, gerador) for i in range(vezes)]


def chegam(resultados, percentagem):
  """Devolve quantas caixas chegaram para essa percentagem das coleções."""
  for vistos, abertas in enumerate(sorted(resultados), start=1):
    if vistos * 100 >= percentagem * len(resultados):
      return abertas


def gravar(caminho, resultados):
  """Grava num CSV quantas vezes saiu cada resultado, por ordem."""
  with caminho.open("w", encoding="utf-8", newline="") as f:
    tabela = csv.writer(f)
    tabela.writerow(["caixas", "vezes"])
    for abertas, vezes in sorted(Counter(resultados).items()):
      tabela.writerow([abertas, vezes])
```

Estes são os testes, em `test_colecao.py`.

```python
import csv
from random import Random
from statistics import mean

import pytest
from colecao import caixas, chegam, gravar, simular


class Falso:
  """Um gerador que devolve valores preparados."""

  def __init__(self, valores):
    self.valores = valores[:]

  def randrange(self, n):
    return self.valores.pop(0)


def ler(caminho):
  """Devolve as linhas de um CSV, como listas de textos."""
  with caminho.open(encoding="utf-8", newline="") as f:
    return list(csv.reader(f))


def test_caixas_preparadas():
  assert caixas(3, Falso([0, 1, 2])) == 3
  assert caixas(3, Falso([2, 2, 0, 2, 0, 1])) == 6
  assert caixas(1, Falso([0])) == 1


def test_sem_dinossauros():
  for n in [0, -1]:
    with pytest.raises(ValueError):
      caixas(n, Random(1))


def test_simular():
  resultados = simular(3, 2000, 1)
  assert len(resultados) == 2000
  assert resultados == simular(3, 2000, 1)
  assert min(resultados) == 3
  assert mean(resultados) == pytest.approx(5.5, abs=0.4)


def test_chegam():
  resultados = [9, 3, 4, 4]
  casos = [(1, 3), (25, 3), (26, 4), (75, 4), (76, 9), (100, 9)]
  for percentagem, esperado in casos:
    assert chegam(resultados, percentagem) == esperado
  assert resultados == [9, 3, 4, 4]
  assert chegam([5], 1) == 5


def test_gravar(tmp_path):
  caminho = tmp_path / "caixas.csv"
  gravar(caminho, [10, 3, 4, 3])
  assert ler(caminho) == [["caixas", "vezes"], ["3", "2"], ["4", "1"], ["10", "1"]]
  gravar(caminho, [])
  assert ler(caminho) == [["caixas", "vezes"]]
```

`csv.reader` faz a leitura que corresponde a `csv.writer` e dá cada linha como uma lista. Também podias ler com `DictReader`. Os números voltam como texto, por isso o teste compara com `"3"`. O 10 depois do 4 mostra que a ordem é a dos números. Em texto, `"10"` vinha antes de `"3"`.

Com 2000 coleções de 3 dinossauros, o desvio da média é perto de 0.06. A tolerância de 0.4 vale mais de seis desvios. Um programa certo não falha e um erro de uma caixa é apanhado.

Com 6 dinossauros, a média exata é 14.7. A mediana fica perto de 13 ou 14, abaixo da média, porque algumas famílias têm muito azar e puxam a média para cima. Para 90 % das famílias são precisas perto de 23 caixas.

A média é uma má resposta para quem quer mesmo completar a coleção. Com 14 caixas, perto de quatro em cada dez famílias não a completam. Dá-lhe o resultado de `chegam(r, 90)` e diz que uma em cada dez ainda pode ficar sem um dinossauro. A média serve à marca, que quer prever quantas caixas vende.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Conta as maneiras de baralhar · 15 min

`baralhada`, em `baralhar.py`, troca cada posição com outra ao acaso. Os testes de `test_baralhar.py` passam. Executa o programa, que baralha 6000 vezes três letras. Quantas vezes devia sair cada ordem? ____ O que vês? ____________________

1. Em cada chamada há três sorteios, de 0 a 2. Quantas sequências de sorteios existem? ____ Quantas ordens têm três letras? ____ Por que motivo a função não pode ser justa? ____________________
2. Escreve um teste exato, sem acaso. Com um gerador falso, passa por todas as sequências e conta quantas dão cada ordem.
3. Corrige a função sem usares `shuffle`. Na posição `i`, sorteia só entre as posições de 0 a `i`. Quantas sequências há agora? ____ Muda o teste para as percorrer e para confirmar os limites que a função pede ao gerador.

<details><summary>Consultar dica</summary>

Se 27 maneiras se dividirem por 6 ordens, quanto cabe a cada uma? O gerador falso é o do exercício 7, com `randrange`. No teste, três ciclos encaixados dão os três sorteios. Depois da correção, o primeiro sorteio só pode dar 0. E o segundo?

<details><summary>Ver solução</summary>

Cada ordem devia sair perto de 1000 vezes. Três delas saem perto de 1110 e as outras três perto de 890. Há 27 sequências e 6 ordens. 27 não é divisível por 6, por isso alguma ordem tem de sair mais vezes. Nesta função, três ordens saem de 5 sequências e as outras três de 4.

```python
def baralhada(lista, gerador):
  """Devolve uma lista nova com os mesmos elementos, por uma ordem ao acaso."""
  nova = lista[:]
  for i in range(len(nova)):
    j = gerador.randrange(i + 1)
    nova[i], nova[j] = nova[j], nova[i]
  return nova
```

Junta este teste e a classe `Falso` aos testes entregues. Importa também `Counter`.

```python
class Falso:
  """Um gerador que devolve valores preparados e guarda os limites pedidos."""

  def __init__(self, valores):
    self.valores = valores[:]
    self.limites = []

  def randrange(self, n):
    self.limites.append(n)
    return self.valores.pop(0)


def test_todas_as_ordens_saem_o_mesmo():
  ordens = []
  for a in range(1):
    for b in range(2):
      for c in range(3):
        falso = Falso([a, b, c])
        ordens.append("".join(baralhada(["a", "b", "c"], falso)))
        assert falso.limites == [1, 2, 3]
  contagens = Counter(ordens)
  assert len(contagens) == 6
  assert set(contagens.values()) == {1}
```

Para a versão entregue, os três ciclos usam `range(3)` e as contagens são 5, 5, 5, 4, 4 e 4.

Agora há 1 × 2 × 3 = 6 sequências e cada uma dá uma ordem diferente. Todas têm a mesma probabilidade. O teste conta todos os casos e não precisa de tolerância.

Sem confirmar os limites, a versão entregue passava neste teste. O gerador falso só lhe dava estas 6 sequências, e ela também as transforma em 6 ordens diferentes. As outras 21 ficavam por experimentar.

O erro passa facilmente despercebido, porque todas as ordens saem e nenhum elemento se perde. Nos teus programas usa `shuffle`, que baralha da forma certa.

</details>

</details>

### B. Compara com o mesmo azar · 10 min

Num prédio com andares de 0 a 9, o elevador espera sempre no mesmo andar. As chamadas vêm de qualquer andar, com a mesma probabilidade. `diferenca(a, b, semente)`, em `elevador.py`, diz quanto anda a mais, em média, o elevador que espera no andar `a`. Devia usar as mesmas 100 chamadas para os dois.

1. Que resultado devia dar `diferenca(4, 4, 1)`? ____ Executa na consola. Que resultado dá? ____________
2. Escreve um teste com esse caso. Corrige a função.
3. Calcula no papel a distância média exata a partir do andar 3 e do andar 4. ____________________ Qual é o melhor?
4. Com 200 sementes, conta quantas vezes `diferenca(3, 4, semente)` dá a vitória ao andar errado. Faz a conta antes e depois da correção.

| | Vezes em 200 |
| --- | --- |
| Antes | |
| Depois | |

<details><summary>Consultar dica</summary>

Comparar uma coisa com ela própria é um bom teste. O que recebe a segunda chamada a `distancias` depois de a primeira ter usado o gerador? O exercício 1 tem duas formas de dar os mesmos números a duas funções. O andar errado vence quando a diferença é negativa.

<details><summary>Ver solução</summary>

Devia dar 0. Dá outro número, porque o segundo elevador recebeu outras chamadas.

```python
def diferenca(a, b, semente):
  """Distância média de quem espera no andar a menos a de quem espera em b."""
  return mean(distancias(a, Random(semente))) - mean(distancias(b, Random(semente)))
```

```python
import pytest
from elevador import diferenca


def test_consigo_proprio():
  for semente in range(50):
    assert diferenca(4, 4, semente) == 0


def test_simetria():
  for semente in range(50):
    assert diferenca(3, 4, semente) == pytest.approx(-diferenca(4, 3, semente))
```

A partir do andar 3, a distância média é 27/10, ou seja, 2.7. A partir do 4 é 25/10, ou seja, 2.5. O 4 é melhor, tal como o 5.

```python
>>> len([s for s in range(200) if diferenca(3, 4, s) < 0])
```

Antes da correção, o andar errado vence perto de 35 vezes em 200. Depois, só perto de 3. Com chamadas diferentes, a sorte de um dos elevadores mistura-se com a diferença entre os andares. Com as mesmas, a sorte é igual para os dois.

O programa entregue mostrava números razoáveis. Só a comparação de um andar com ele próprio torna o erro evidente.

</details>

</details>

### C. Procura dois aniversários iguais · 10 min

Quantas pessoas são precisas para ser mais provável haver dois aniversários no mesmo dia do que não haver? Palpite: ____

Em `aniversarios.py`, um ficheiro novo, escreve três funções. Um ano tem 365 dias, todos com a mesma probabilidade.

- `ha_repetidos(pessoas, gerador)` sorteia um dia para cada pessoa e diz se algum se repete.
- `fracao(pessoas, vezes, semente)` devolve a fração de grupos com repetidos.
- `exata(pessoas)` devolve a probabilidade exata. Com três pessoas, nenhum dia se repete com probabilidade `365/365 * 364/365 * 363/365`.

Testa `exata` com 1, 2 e 366 pessoas. Compara-a com `fracao`. Qual é o grupo mais pequeno em que `exata` passa de 0.5? ____

Com 100 grupos simulados, conseguias distinguir esse grupo do que tem menos uma pessoa? Porquê?

___

<details><summary>Consultar dica</summary>

Um conjunto diz se houve repetidos. Em `exata`, calcula primeiro a probabilidade de não haver nenhum, com um ciclo e um produto. Para a última pergunta, compara a diferença entre os dois valores exatos com o desvio que viste no exercício 6 com 100 repetições.

<details><summary>Ver solução</summary>

```python
from random import Random

DIAS = 365


def ha_repetidos(pessoas, gerador):
  """Sorteia os aniversários e diz se há dois no mesmo dia."""
  dias = [gerador.randrange(DIAS) for i in range(pessoas)]
  return len(set(dias)) < len(dias)


def fracao(pessoas, vezes, semente):
  """Devolve a fração de grupos com aniversários repetidos."""
  gerador = Random(semente)
  grupos = [ha_repetidos(pessoas, gerador) for i in range(vezes)]
  return grupos.count(True) / vezes


def exata(pessoas):
  """Devolve a probabilidade exata de haver repetidos."""
  sem_repetidos = 1
  for i in range(pessoas):
    sem_repetidos = sem_repetidos * (DIAS - i) / DIAS
  return 1 - sem_repetidos
```

```python
import pytest
from aniversarios import exata, fracao


def test_exata():
  assert exata(1) == 0
  assert exata(2) == pytest.approx(1 / 365)
  assert exata(366) == 1


def test_simulacao():
  assert fracao(1, 100, 1) == 0
  assert fracao(366, 100, 1) == 1
  assert fracao(30, 2000, 1) == pytest.approx(exata(30), abs=0.07)
```

Bastam 23 pessoas. A probabilidade é perto de 0.507. Com 22, é perto de 0.476. O que conta são os pares de pessoas e em 23 há 253.

Com 100 grupos, não conseguias. A diferença entre os dois valores é perto de 0.03 e o desvio de uma estimativa é perto de 0.05. Uma simulação dá uma ideia depressa. Para separar valores tão próximos, precisas de muitos mais grupos ou do cálculo exato.

</details>

</details>
