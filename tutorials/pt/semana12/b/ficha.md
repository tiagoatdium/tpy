# 24 · Processamento de imagens e vetorização com NumPy

*Semana 12 · Aula B · 90 min*

Uma imagem a preto e branco é uma matriz de números. Se mudares os números, mudas a imagem. Hoje vais clarear, limpar e medir imagens sem percorrer os píxeis um a um. Também vais encontrar imagens que enganam os olhos e funções erradas que passam nos testes.

Clica em **Começar**. Abre os ficheiros desta aula em `semana12/b`. Com **F7**, confirma que tens o NumPy e o Matplotlib. Prevê sempre antes de executar. Escreve os testes de cada exercício no seu próprio ficheiro `test_*.py` e clica no código desse ficheiro antes de usares **Ctrl+T**.

## 1. Mostra uma seta · 5 min

`ax.imshow(a)` desenha uma matriz como imagem. Cada número é um **píxel**. Abre `seta.py`.

1. Prevê. A linha 0 fica em cima ou em baixo? ____ Para onde aponta a seta? ____
2. Executa. De que cor ficou o 255? ____ Junta `cmap="gray"` a `imshow`. E agora? ____
3. Que instrução põe um cinzento, 128, em x = 4 e y = 0? ____________
4. Faz a seta apontar para baixo, sem reescreveres a matriz. O que mostras? ____________

<details><summary>Consultar dica</summary>

Num gráfico normal, o y cresce para cima. Lê os números do eixo vertical desta figura, de cima para baixo. O x é a coluna. Para a última pergunta, que fatia inverte a ordem das linhas?

<details><summary>Ver solução</summary>

A linha 0 fica em cima e a seta aponta para cima, tal como a vês escrita no ficheiro.

Sem `cmap`, o 255 fica amarelo e o 0 roxo. O Matplotlib não sabe que a matriz é uma fotografia e usa as suas cores habituais. Com `cmap="gray"`, o 255 fica branco e o 0 preto.

```python
SETA[0, 4] = 128
```

A linha é o y e vem primeiro. O píxel cinzento aparece no canto superior direito.

```python
  ax.imshow(SETA[::-1], cmap="gray")
```

`SETA[::-1]` começa na última linha. O píxel cinzento também muda para baixo.

</details>

</details>

## 2. Prepara uma imagem para imprimir · 10 min

Uma impressora de recibos só imprime preto e branco. **Vetorizar** é escrever a conta para o array inteiro, sem ciclos. `np.where(mascara, x, y)` usa `x` onde há `True` e `y` nas outras posições. `np.zeros_like(a)` cria zeros com o `shape` e o `dtype` de `a`.

```python
>>> a = np.array([[0, 127, 128, 255]], dtype=np.uint8)
```

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `255 - a` | | |
| `np.where(a > 100, a, 0)` | | |
| `np.where(a > 100, 255, 0).dtype` | | |
| `np.zeros_like(a)` | | |

Completa `filtros.py` sem ciclos. As duas funções devolvem um array novo, com o `shape` e o `dtype` de `a`, que é `uint8`.

- `inverter(a)` troca cada valor `v` por `255 - v`.
- `aplicar_limiar(a, limite)` põe 255 onde o valor é maior ou igual a `limite` e 0 nos outros píxeis.

1. Junta testes a `test_filtros.py`. Que valor distingue `>=` de `>`? ____
2. Executa o programa com os limites 64 e 192. Quantas colunas ficam brancas em cada caso? ____ e ____

<details><summary>Consultar dica</summary>

Para o limiar, compara primeiro `a` com `limite`. A comparação já é uma máscara. Podes usá-la para escolher ou para atribuir. Se um teste falhar com os valores certos, vê a terceira linha da tabela.

<details><summary>Ver solução</summary>

```text
array([[255, 128, 127,   0]], dtype=uint8)
array([[  0, 127, 128, 255]], dtype=uint8)
dtype('int64')
array([[0, 0, 0, 0]], dtype=uint8)
```

```python
def inverter(a):
  """Devolve o negativo da imagem."""
  return 255 - a


def aplicar_limiar(a, limite):
  """Devolve a imagem só com preto e branco."""
  b = np.zeros_like(a)
  b[a >= limite] = 255
  return b
```

```python
def test_junto_do_limite():
  a = np.array([[0, 127], [128, 129]], dtype=np.uint8)
  np.testing.assert_array_equal(aplicar_limiar(a, 128), [[0, 0], [255, 255]])
  np.testing.assert_array_equal(a, [[0, 127], [128, 129]])


def test_limites_extremos():
  a = np.array([[0, 255]], dtype=np.uint8)
  np.testing.assert_array_equal(aplicar_limiar(a, 0), [[255, 255]])
  np.testing.assert_array_equal(aplicar_limiar(a, 256), [[0, 0]])


def test_inverter():
  a = np.array([[0, 127, 128]], dtype=np.uint8)
  b = inverter(a)
  np.testing.assert_array_equal(b, [[255, 128, 127]])
  assert b.dtype == np.uint8
  np.testing.assert_array_equal(a, [[0, 127, 128]])
```

Também podias devolver `np.where(a >= limite, 255, 0).astype(a.dtype)`. Sem o `astype`, os valores estavam certos e o tipo não, porque 255 e 0 são inteiros normais do Python. Com `np.where(a > 100, a, 0)`, o tipo vem de `a`.

O valor igual ao limite, aqui 128, distingue `>=` de `>`. Na imagem dos tons, a coluna 0 vale 0 e a coluna 255 vale 255. Com 64 ficam brancas 192 colunas e com 192 ficam 64. Quanto mais alto é o limite, menos branco há.

Em `255 - a`, o resultado nunca sai de 0 a 255. Por isso não há transbordo.

</details>

</details>

## 3. Clareia um prédio à noite · 10 min

Em `predio.py`, `clarear(a, valor)` devia somar a cada píxel um inteiro de -255 a 255. Um resultado acima de 255 fica 255 e um abaixo de 0 fica 0. Devolve um array novo, `uint8`. `np.clip(a, 0, 255)` limita os valores a esses extremos. Os testes de `test_predio.py` passam.

1. Executa. O que aconteceu às janelas acesas? ____________ Que valor têm agora? ____
2. Escreve um teste que falhe e corrige a função. Testa também um valor negativo.
3. `test_nunca_passa_de_255` podia falhar com a versão entregue? Porquê?

___

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `np.array([99.9, 254.6]).astype(np.uint8)` | | |
| `np.round(np.array([99.9, 254.6]))` | | |

Passar a `uint8` um decimal fora de 0 a 255 não tem resultado garantido. Limita-o antes.

4. Escreve e testa `multiplicar(a, fator)`. `fator` é um número não negativo, inteiro ou decimal. Arredonda cada produto com `np.round`, aplica os mesmos limites e devolve um array novo, `uint8`.

<details><summary>Consultar dica</summary>

`np.clip` só vê o resultado da soma. Que número recebe na posição de uma janela com 230? Põe por ordem quatro passos: limitar, somar, voltar a `uint8` e converter para um tipo maior. Em `multiplicar`, experimenta os fatores 2 e 2.0.

<details><summary>Ver solução</summary>

As janelas acesas ficaram quase pretas. 230 + 40 são 270 e, em `uint8`, 270 - 256 são 14.

```python
def clarear(a, valor):
  """Devolve a imagem com esse valor somado a cada píxel."""
  return np.clip(a.astype(int) + valor, 0, 255).astype(np.uint8)


def multiplicar(a, fator):
  """Devolve a imagem com cada píxel multiplicado por esse fator."""
  return np.clip(np.round(a.astype(int) * fator), 0, 255).astype(np.uint8)
```

Importa também `multiplicar` nos testes.

```python
def test_zonas_claras():
  a = np.array([[215, 216, 230]], dtype=np.uint8)
  np.testing.assert_array_equal(clarear(a, 40), [[255, 255, 255]])
  np.testing.assert_array_equal(clarear(a, 39), [[254, 255, 255]])


def test_escurecer():
  a = np.array([[0, 40, 41]], dtype=np.uint8)
  b = clarear(a, -40)
  np.testing.assert_array_equal(b, [[0, 0, 1]])
  assert b.dtype == np.uint8


def test_multiplicar():
  a = np.array([[0, 33, 101, 200]], dtype=np.uint8)
  b = multiplicar(a, 1.3)
  np.testing.assert_array_equal(b, [[0, 43, 131, 255]])
  assert b.dtype == np.uint8
  np.testing.assert_array_equal(multiplicar(a, 2), [[0, 66, 202, 255]])
  np.testing.assert_array_equal(a, [[0, 33, 101, 200]])
```

`np.clip` chegou tarde. A soma já tinha dado a volta e 14 está dentro dos limites. A ordem é converter, somar, limitar e voltar a `uint8`. Com um valor negativo, a versão entregue dava `OverflowError`, porque -40 não cabe em `uint8`.

`test_nunca_passa_de_255` não podia falhar. Nenhum array `uint8` tem valores acima de 255, certos ou errados. O teste repetia uma garantia do tipo e não verificava a função.

```text
array([ 99, 254], dtype=uint8)
array([100., 255.])
```

`astype` corta a parte decimal. `np.round` arredonda e o resultado continua decimal. Sem ele, 33 × 1.3, perto de 42.9, ficava 42.

Um fator decimal já dá um resultado decimal, sem transbordo. Com o fator 2, `a * 2` ficava em `uint8` e 200 passava a 144. Converter antes serve para os dois casos.

</details>

</details>

## 4. Compara duas radiografias · 5 min

`raiox.py` mostra duas radiografias inventadas.

1. Executa. Qual te parece mais clara? ____________ Quanto somou o programa à segunda? ____
2. Sem outra indicação, `imshow` pinta o menor valor de preto e o maior de branco. `vmin=0, vmax=255` fixa esses extremos. Junta-os e executa.
3. Testa em `test_raiox.py`. `ax.images[0].get_clim()` dá o par `(vmin, vmax)`.
4. Mostra uma imagem 4 × 4, toda com 200. De que cor fica com os extremos fixos? ____________ E sem eles? ____

<details><summary>Consultar dica</summary>

Compara o menor e o maior valor de `ESCURA` com os de `CLARA`. Que cor recebe cada um deles? Se todos os valores forem iguais, o primeiro também é o menor.

<details><summary>Ver solução</summary>

Parecem iguais. A segunda tem mais 150 em cada píxel. Em cada zona, o menor valor ficou preto e o maior ficou branco.

```python
    ax.imshow(a, cmap="gray", vmin=0, vmax=255)
```

```python
import matplotlib.pyplot as plt
import numpy as np
from raiox import desenhar


def test_mesma_escala():
  a = np.array([[10, 60]], dtype=np.uint8)
  fig = desenhar(a, a + 150)
  for ax in fig.axes:
    assert ax.images[0].get_clim() == (0, 255)
  plt.close(fig)
```

Agora a primeira é quase preta, com o osso em cinzento-escuro. A segunda é clara.

A imagem com 200 fica cinzento-clara com os extremos fixos e preta sem eles. Um só valor não chega para fazer uma escala.

Esticar a escala ajuda a ver pormenores numa imagem muito escura, como a fissura do osso. Não serve para dizer se uma imagem é mais clara do que outra. Avisa sempre no título.

</details>

</details>

## 5. Repara um scanner · 10 min

No **broadcasting**, o NumPy repete um array para acompanhar outro. Compara os dois `shape` a partir da direita. Em cada posição, os números têm de ser iguais ou um deles tem de ser 1. Uma dimensão em falta conta como 1.

```python
>>> a = np.array([[10, 20, 30], [40, 50, 60]])
```

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `a + np.array([1, 2, 3])` | | |
| `a + np.array([[100], [200]])` | | |
| `a + np.array([1, 2])` | | |
| `a.mean(axis=1)` | | |
| `a.mean(axis=1, keepdims=True)` | | |

A lâmpada de um scanner falha e cada linha da folha apanha uma luz diferente. Em `scanner.py`, `nivelar(a)` devia tirar a cada píxel a média da **sua** linha. Os testes de `test_scanner.py` passam.

1. Executa. As quatro linhas do desenho são iguais. E as do resultado? ____
2. O que têm em comum as médias das linhas no primeiro teste? ____________________
3. Escreve um teste com o resultado por extenso, que falhe, e corrige a função. Testa também uma matriz que não seja quadrada.

Por que passa `test_media_zero`, se o resultado está errado?

___

<details><summary>Consultar dica</summary>

Que `shape` tem `a.mean(axis=1)` numa folha com 4 linhas? A partir da direita, esse número fica alinhado com as linhas ou com as colunas? Procura na tabela a expressão que dá um valor por linha com o `shape` certo.

<details><summary>Ver solução</summary>

```text
array([[11, 22, 33],
       [41, 52, 63]])
array([[110, 120, 130],
       [240, 250, 260]])
ValueError
array([20., 50.])
array([[20.],
       [50.]])
```

Três valores, com `shape` `(3,)`, acompanham as colunas. Para um valor por linha, precisas de `(2, 1)`. `(2,)` não serve, porque o 2 fica alinhado com as 3 colunas.

```python
def nivelar(a):
  """Tira a cada píxel a média da sua linha."""
  return a - a.mean(axis=1, keepdims=True)
```

```python
def test_luz_diferente_em_cada_linha():
  a = np.array([[10, 30], [100, 140]], dtype=np.uint8)
  np.testing.assert_array_equal(nivelar(a), [[-10, 10], [-20, 20]])


def test_mais_colunas_do_que_linhas():
  a = np.array([[1, 2, 6], [10, 10, 10]], dtype=np.uint8)
  np.testing.assert_array_equal(nivelar(a), [[-2, -1, 3], [0, 0, 0]])
```

As quatro linhas deviam ficar `[20, -20, -20, 20]` e saem todas diferentes. `a.mean(axis=1)` tem `shape` `(4,)`. O NumPy tirou a média da linha 0 à **coluna** 0, a da linha 1 à coluna 1, e assim por diante. Numa matriz quadrada os tamanhos batem certo e não há erro. Com 2 linhas e 3 colunas já dava `ValueError`.

No primeiro teste, todas as linhas têm média 2. Tirar a média da linha errada dá o mesmo. No segundo, cada média é tirada uma vez a cada linha, em colunas diferentes. A soma total desce o mesmo e a média geral fica 0 nos dois casos. Uma propriedade do resultado inteiro não diz se cada linha está certa.

`keepdims=True` mantém a dimensão que `mean` ia retirar, com tamanho 1. `sum`, `min` e `max` também o aceitam.

</details>

</details>

## 6. Mede o gelo com um histograma · 10 min

`gelo.py` cria uma fotografia de satélite, com gelo claro no mar escuro. Queres saber quantos quilómetros quadrados de gelo há.

1. Executa. Só pela imagem, a partir de que valor é gelo? ____

No mesmo ficheiro, escreve duas funções.

- `area(a, limite)` devolve quantos píxeis têm um valor maior ou igual a `limite`.
- `desenhar(a, limite)` devolve uma figura com o histograma de todos os píxeis, em classes de largura 16, de 0 a 256, e uma linha vertical em `limite`.

`a.ravel()` devolve todos os valores de uma matriz numa só dimensão, linha a linha.

2. Escreve os testes em `test_gelo.py`. Se passares `a` a `hist` sem `ravel`, que teste falha? ____________________
3. Mostra o histograma de `criar()` e completa.

| Limite | Área |
| --- | --- |
| 50 | |
| 65 | |
| 80 | |
| 128 | |

Que limite escolhes? Porquê?

___

<details><summary>Consultar dica</summary>

Uma máscara conta-se com `sum`. Para as classes, que `range` começa em 0 e acaba em 256? No teste da figura, usa uma imagem pequena e lê a altura das barras de `ax.patches`. Quantos píxeis têm de somar? No histograma, procura uma zona sem barras.

<details><summary>Ver solução</summary>

```python
def area(a, limite):
  """Devolve quantos píxeis têm pelo menos esse valor."""
  return (a >= limite).sum()


def desenhar(a, limite):
  """Devolve o histograma dos píxeis, com o limite marcado."""
  fig, ax = plt.subplots()
  ax.hist(a.ravel(), bins=range(0, 257, 16))
  ax.axvline(limite, color="red", label="Limite")
  ax.set_xlabel("Valor do píxel")
  ax.set_ylabel("Número de píxeis")
  ax.legend()
  return fig
```

No programa principal, junta `figura = desenhar(criar(), 80)` antes de `plt.show()`.

```python
import matplotlib.pyplot as plt
import numpy as np
from gelo import area, desenhar


def test_area():
  a = np.array([[79, 80, 81], [0, 255, 80]], dtype=np.uint8)
  assert area(a, 80) == 4
  assert area(a, 256) == 0


def test_histograma():
  a = np.array([[0, 15, 16], [255, 100, 0]], dtype=np.uint8)
  fig = desenhar(a, 80)
  ax = fig.axes[0]
  alturas = [barra.get_height() for barra in ax.patches]
  assert len(alturas) == 16
  assert (alturas[0], alturas[1], alturas[6], alturas[15]) == (3, 1, 1, 1)
  assert sum(alturas) == 6
  assert ax.lines[0].get_xdata()[0] == 80
  plt.close(fig)
```

As áreas são 463, 373, 373 e 188 km².

O histograma tem dois montes. O mar fica à esquerda e o gelo à direita, com uma falha entre 64 e 80. Qualquer limite dentro da falha separa os dois e a área não muda entre 65 e 80. Escolhe um deles.

O 128 fica no meio da escala e parece natural, mas corta o monte do gelo. Perdia quase metade da área. O 50 corta o monte do mar e conta água como gelo. O programa não avisa. Quando a área muda muito com uma pequena mudança do limite, desconfia.

Sem `ravel`, `hist` trata cada coluna da matriz como um conjunto separado. Desenha 16 barras para cada uma, de cores diferentes. O teste ao número de barras falha.

</details>

</details>

## 7. Limpa um grão de pó · 10 min

Um grão de pó deixou um ponto branco numa fotografia. Para o suavizar, cada píxel passa a ser a média do quadrado de 3 × 3 à sua volta, com ele incluído. Usa a divisão inteira por 9.

Imagina uma imagem de 4 × 4, toda a 0, com 90 em `[1, 1]`. Faz primeiro as contas no papel.

| Posição | No papel | Com `suavizar` | Depois da troca |
| --- | --- | --- | --- |
| `[1, 1]` | | | |
| `[1, 2]` | | | |
| `[2, 2]` | | | |

1. Em `suave.py`, um ficheiro novo, escreve `suavizar(a)` com dois ciclos. Recebe uma imagem `uint8` e devolve outra, nova, com o mesmo `shape` e `dtype`. Na primeira e na última linha, e na primeira e na última coluna, os valores ficam iguais aos de `a`.
2. Testa em `test_suave.py`. Junta uma imagem com menos de três linhas.
3. Troca a origem das contas. Em vez de leres de `a`, lê do resultado que estás a preencher. Copia os valores para a tabela. Os teus testes falham? ____ Se não, escreve um que falhe. Desfaz a troca.

Por que não chega testar uma imagem de 3 × 3?

___

<details><summary>Consultar dica</summary>

Começa com uma cópia de `a`. As margens já ficam certas. Que índices têm as linhas do meio, numa imagem com `n` linhas? O quadrado à volta de `[i, j]` é uma fatia com duas partes. Lembra-te de que o fim da fatia não entra.

<details><summary>Ver solução</summary>

```python
import numpy as np


def suavizar(a):
  """Devolve a imagem com a média de 3 × 3. As margens ficam iguais."""
  linhas, colunas = a.shape
  b = a.copy()
  for i in range(1, linhas - 1):
    for j in range(1, colunas - 1):
      b[i, j] = a[i - 1:i + 2, j - 1:j + 2].sum() // 9
  return b
```

```python
import numpy as np
from suave import suavizar


def test_grao_de_po():
  a = np.zeros((4, 4), dtype=np.uint8)
  a[1, 1] = 90
  b = suavizar(a)
  esperado = np.zeros((4, 4))
  esperado[1:3, 1:3] = 10
  np.testing.assert_array_equal(b, esperado)
  assert b.dtype == np.uint8
  assert (a[1, 1], a.sum()) == (90, 90)


def test_margens():
  a = np.array([[9, 1, 2, 3], [4, 5, 6, 7], [8, 9, 1, 11]], dtype=np.uint8)
  esperado = [[9, 1, 2, 3], [4, 5, 5, 7], [8, 9, 1, 11]]
  np.testing.assert_array_equal(suavizar(a), esperado)


def test_imagem_baixa():
  a = np.array([[10, 20, 30], [40, 50, 60]], dtype=np.uint8)
  np.testing.assert_array_equal(suavizar(a), a)


def test_toda_branca():
  a = np.full((3, 5), 255, dtype=np.uint8)
  np.testing.assert_array_equal(suavizar(a), a)
```

As três posições dão 10, porque o quadrado de cada uma inclui o 90. Depois da troca, dão 10, 1 e 1.

A posição `[1, 1]` é a primeira e ainda lê valores originais. Passa de 90 a 10. A seguir, `[1, 2]` já encontra o 10 no lugar do 90 e a média dá 1. Cada conta usa resultados das anteriores. O original continua intacto e o tipo está certo, por isso esses testes não dão por nada.

Uma imagem de 3 × 3 só tem uma posição no meio. Não há segunda conta que possa ler um valor já mudado. A imagem toda branca também não apanha a troca.

`sum` soma `uint8` num tipo maior e não transborda. O ponto ficou mais fraco, mas espalhou-se pelos vizinhos. Suavizar também tira nitidez.

</details>

</details>

## 8. Suaviza sem ciclos · 10 min

Se `b` tiver as linhas 0 a 4, `b[:-2]` tem as linhas 0 a 2, `b[1:-1]` as linhas 1 a 3 e `b[2:]` as linhas 2 a 4. A soma das três fatias junta cada linha com as duas seguintes.

Seja `a` uma imagem com `shape` `(5, 7)`. Escreve os `shape` antes de programares.

| Array | `shape` |
| --- | --- |
| `a[:-2]` | |
| `tres`, a soma das três fatias de linhas | |
| `nove`, a mesma ideia com as colunas de `tres` | |
| `a[1:-1, 1:-1]` | |

1. Em `suave.py`, escreve `suavizar_rapido(a)`, sem ciclos. Tem a mesma especificação de `suavizar`.
2. Num teste, compara as duas funções em quatro imagens, com `shape` e valores diferentes. Inclui uma toda branca e uma com duas linhas.
3. Executa `comparar.py`. Quantas vezes é mais rápida? ____

As duas funções dão sempre o mesmo. Isso prova que estão certas? Porquê?

___

<details><summary>Consultar dica</summary>

Em que posição do resultado entra `nove[0, 0]`, que soma as linhas 0 a 2 e as colunas 0 a 2? Compara o `shape` de `nove` com o da última linha da tabela. Quanto somam nove píxeis brancos? E que tipo têm as fatias de `a`?

<details><summary>Ver solução</summary>

Os `shape` são `(3, 7)`, `(3, 7)`, `(3, 5)` e `(3, 5)`.

```python
def suavizar_rapido(a):
  """Faz o mesmo que suavizar, sem ciclos."""
  b = a.astype(int)
  tres = b[:-2] + b[1:-1] + b[2:]
  nove = tres[:, :-2] + tres[:, 1:-1] + tres[:, 2:]
  resultado = a.copy()
  resultado[1:-1, 1:-1] = nove // 9
  return resultado
```

Importa também `suavizar_rapido` nos testes.

```python
def test_duas_versoes():
  x = np.arange(7)
  y = np.array([[0], [1], [2], [3], [4]])
  riscas = (37 * x + 61 * y) % 256
  branca = np.full((4, 3), 255)
  for a in [riscas, branca, riscas[:2], riscas[:, :1]]:
    a = a.astype(np.uint8)
    original = a.copy()
    b = suavizar_rapido(a)
    np.testing.assert_array_equal(b, suavizar(a))
    assert b.dtype == np.uint8
    np.testing.assert_array_equal(a, original)
```

`nove[0, 0]` é a soma à volta de `[1, 1]`. Por isso `nove` entra em `resultado[1:-1, 1:-1]`, sem as margens.

Nove píxeis brancos somam 2295. Sem `astype(int)`, as somas transbordavam e a imagem branca ficava com o meio quase preto, a 27. Aqui não usas `sum`, que muda para um tipo maior. O `+` entre dois `uint8` fica em `uint8`.

Os tempos mudam de computador para computador. Numa imagem de 200 × 200, a versão sem ciclos costuma ser mais de cem vezes mais rápida.

Duas funções iguais podem estar erradas da mesma forma. Se ambas dividissem por 8, o teste passava. Os testes do exercício 7, com resultados feitos no papel, continuam a fazer falta. A função lenta e simples serve para confirmar a rápida em imagens que não consegues calcular à mão.

`suavizar_rapido` não tem a armadilha do exercício anterior. As somas ficam prontas antes de o resultado mudar.

</details>

</details>

## 9. Conta as estrelas · 20 min

`ceu.py` tem uma fotografia do céu, em `CEU`. As luzes da cidade clareiam as linhas de baixo. No mesmo ficheiro, escreve três funções sem ciclos sobre os píxeis. Nenhuma altera o que recebe e todas as imagens são `uint8`.

- `sem_fundo(a)` tira a cada píxel o menor valor da sua linha. Devolve uma imagem `uint8`.
- `estrelas(a, limite)` devolve uma máscara com o `shape` de `a`. Há `True` onde o valor é maior ou igual a `limite` e maior do que cada um dos quatro vizinhos, em cima, em baixo, à esquerda e à direita. Nas margens da imagem é sempre `False`.
- `desenhar(a, mascara)` devolve uma figura com duas zonas, lado a lado, em cinzento e com a escala de 0 a 255. A primeira mostra `a`. A segunda mostra as estrelas da máscara a branco, em fundo preto.

O programa principal procura estrelas em `sem_fundo(CEU)`, com o limite 40. Mostra quantas encontrou e abre a figura, com `CEU` na primeira zona.

Planeia os testes e escreve-os em `test_ceu.py`. `ax.images[0].get_array()` dá os valores de uma imagem desenhada.

| Caso de teste | Erro que revela |
| --- | --- |
| | |
| | |
| | |

1. Quantas estrelas encontraste? ____ E em `CEU`, sem tirar o fundo? ____
2. `sem_fundo` precisa de converter para `int`? Porquê? ____________________
3. Procura na primeira zona estrelas que faltem na segunda. Quais são? Porquê?

___

- [ ] Testei uma estrela na margem e dois vizinhos iguais.

<details><summary>Consultar dica</summary>

Para o fundo, precisas de um valor por linha, com o `shape` certo. Para os vizinhos, volta às fatias do exercício 8. Se `a[1:-1, 1:-1]` for o centro, que fatia do mesmo tamanho tem os vizinhos de cima? Cada comparação dá uma máscara. Começa o resultado todo a `False` e preenche só o meio.

<details><summary>Ver solução</summary>

Este é um módulo possível. `CEU` fica como estava, a seguir aos `import`.

```python
import matplotlib.pyplot as plt
import numpy as np


def sem_fundo(a):
  """Tira a cada píxel o menor valor da sua linha."""
  return a - a.min(axis=1, keepdims=True)


def estrelas(a, limite):
  """Devolve True em cada píxel claro que ganha aos quatro vizinhos."""
  centro = a[1:-1, 1:-1]
  cima = a[:-2, 1:-1]
  baixo = a[2:, 1:-1]
  esquerda = a[1:-1, :-2]
  direita = a[1:-1, 2:]
  mascara = np.zeros(a.shape, dtype=bool)
  mascara[1:-1, 1:-1] = (
    (centro >= limite)
    & (centro > cima) & (centro > baixo)
    & (centro > esquerda) & (centro > direita)
  )
  return mascara


def desenhar(a, mascara):
  """Devolve uma figura com a imagem e as estrelas encontradas."""
  fig, eixos = plt.subplots(1, 2)
  for ax, imagem in zip(eixos, [a, np.where(mascara, 255, 0)]):
    ax.imshow(imagem, cmap="gray", vmin=0, vmax=255)
  eixos[0].set_title("Céu")
  eixos[1].set_title("Estrelas")
  return fig


if __name__ == "__main__":
  mascara = estrelas(sem_fundo(CEU), 40)
  print("Estrelas", mascara.sum())
  figura = desenhar(CEU, mascara)
  plt.show()
```

Estes são os testes, em `test_ceu.py`.

```python
import matplotlib.pyplot as plt
import numpy as np
from ceu import desenhar, estrelas, sem_fundo


def test_sem_fundo():
  a = np.array([[10, 60, 20], [200, 180, 255]], dtype=np.uint8)
  b = sem_fundo(a)
  np.testing.assert_array_equal(b, [[0, 50, 10], [20, 0, 75]])
  assert b.dtype == np.uint8
  np.testing.assert_array_equal(a, [[10, 60, 20], [200, 180, 255]])


def test_limite():
  a = np.zeros((3, 4), dtype=np.uint8)
  a[1, 2] = 40
  esperado = np.zeros((3, 4), dtype=bool)
  assert estrelas(a, 40).dtype == bool
  np.testing.assert_array_equal(estrelas(a, 41), esperado)
  esperado[1, 2] = True
  np.testing.assert_array_equal(estrelas(a, 40), esperado)


def test_um_vizinho_igual_ou_maior():
  for linha, coluna in [(0, 1), (2, 1), (1, 0), (1, 2)]:
    for vizinho, conta in [(89, 1), (90, 0), (91, 0)]:
      a = np.zeros((3, 3), dtype=np.uint8)
      a[1, 1] = 90
      a[linha, coluna] = vizinho
      assert estrelas(a, 40).sum() == conta


def test_diagonal_nao_conta():
  a = np.array([[200, 0, 0], [0, 90, 0], [0, 0, 0]], dtype=np.uint8)
  m = estrelas(a, 40)
  assert m[1, 1]
  assert m.sum() == 1


def test_margens():
  for forma in [(1, 1), (1, 5), (2, 5), (5, 2)]:
    a = np.zeros(forma, dtype=np.uint8)
    a[0, 0] = 200
    m = estrelas(a, 40)
    assert m.shape == forma
    assert m.sum() == 0


def test_figura():
  a = np.array([[5, 90, 7]], dtype=np.uint8)
  fig = desenhar(a, np.array([[False, True, False]]))
  for ax, esperado in zip(fig.axes, [a, [[0, 255, 0]]]):
    np.testing.assert_array_equal(ax.images[0].get_array(), esperado)
    assert ax.images[0].get_clim() == (0, 255)
  plt.close(fig)
```

O programa encontra 8 estrelas. Em `CEU`, sem tirar o fundo, a mesma função dá 11. As três a mais são píxeis da linha 10, onde a luz da cidade já passa de 40. Uma pequena diferença para os vizinhos chega para parecerem estrelas.

`sem_fundo` não precisa de `int`. O menor valor da linha nunca é maior do que o píxel. A diferença fica sempre entre 0 e 255. Converte quando a conta pode sair dos limites, e não por hábito.

Na segunda zona faltam uma estrela na margem esquerda, em `[4, 0]`, e uma estrela de dois píxeis iguais, em `[6, 7]` e `[6, 8]`. A primeira não tem os quatro vizinhos. Na segunda, nenhum dos dois píxeis é maior do que o outro. A função cumpre a especificação e o céu tem pelo menos 10 estrelas. Quem mostrar o número 8 tem de dizer o que ficou de fora.

Sem `keepdims=True`, a matriz de 12 × 16 dava `ValueError`. Num céu quadrado, o erro ficava escondido, como no scanner.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Fotocopia um cartaz a cores · 15 min

Uma imagem a cores tem `shape` `(linhas, colunas, 3)`. Os três valores de cada píxel são o vermelho, o verde e o azul, de 0 a 255. `cartaz.py` tem um cartaz com três riscas, em `CARTAZ`.

1. Mostra-o com `imshow`, sem `cmap`. Que valor tem `CARTAZ[0, 0]`? ____________
2. Prevê o `shape` de `CARTAZ[:, :, 0]` ____________ e de `CARTAZ.sum(axis=2)` ____________.
3. Transforma o cartaz em cinzento com a média das três cores. O que acontece às riscas? ____________________
4. O olho nota mais o verde e menos o azul. Escreve `cinzento(a)`. Multiplica o vermelho por 3, o verde por 6 e o azul por 1. Soma os três e faz a divisão inteira por 10. Devolve uma imagem `uint8` com `shape` `(linhas, colunas)`. Usa *broadcasting*, sem ciclos, e testa.

Que duas cores diferentes continuam iguais em cinzento? Dá um exemplo.

___

<details><summary>Consultar dica</summary>

Um array com os três pesos tem `shape` `(3,)`. Com que dimensão da imagem fica alinhado? Que `axis` desaparece quando somas as três cores? No fim, falta voltar ao tipo das imagens.

<details><summary>Ver solução</summary>

`CARTAZ[0, 0]` é `array([255, 0, 0], dtype=uint8)`, vermelho puro. Os dois `shape` são `(6, 9)`.

Com `CARTAZ.mean(axis=2)`, as três riscas têm 85 e o cartaz fica todo da mesma cor. O desenho desaparece.

```python
def cinzento(a):
  """Devolve a imagem em cinzento, com mais peso para o verde."""
  pesos = np.array([3, 6, 1])
  return ((a * pesos).sum(axis=2) // 10).astype(np.uint8)
```

Põe os testes em `test_cartaz.py`.

```python
import numpy as np
from cartaz import CARTAZ, cinzento


def test_riscas():
  b = cinzento(CARTAZ)
  assert b.shape == (6, 9)
  assert b.dtype == np.uint8
  np.testing.assert_array_equal(b[0], [76, 76, 76, 153, 153, 153, 25, 25, 25])


def test_branco_e_mistura():
  a = np.array([[[255, 255, 255], [10, 20, 30]]], dtype=np.uint8)
  np.testing.assert_array_equal(cinzento(a), [[255, 18]])
```

`(6, 9, 3)` e `(3,)` ficam alinhados pela cor. Cada peso repete-se em todos os píxeis.

Aqui não precisas de `astype(int)` antes da conta. `pesos` é um array de `int64` e o resultado fica nesse tipo. Um número solto, como em `a * 3`, não muda o tipo e transbordava.

Há muitos pares iguais. Um vermelho `[200, 0, 0]` e um verde `[0, 100, 0]` dão ambos 60. Três números passaram a um e alguma informação tem de se perder.

</details>

</details>

### B. Esconde um desenho noutra imagem · 10 min

Mudar um píxel de 140 para 141 não se nota. Em `segredo.py`, um ficheiro novo, usa isso para esconder um desenho.

- `esconder(a, segredo)` recebe uma imagem `uint8` e uma matriz `uint8` só com 0 e 1. Devolve uma imagem nova, `uint8`. Onde `segredo` tem 0, cada píxel passa ao par mais próximo que não seja maior do que ele. Onde tem 1, passa a esse par mais 1. Com `shape` diferentes, dá `ValueError`.
- `revelar(a)` devolve a matriz `uint8` de 0 e 1.

1. Esconde a seta do exercício 1 numa imagem 5 × 5 à tua escolha. Mostra a imagem antes, a imagem depois e o desenho revelado.
2. Quanto pode mudar um píxel, no máximo? ____

Alguém clareia a imagem com `clarear(a, 1)`. O que mostra `revelar`? E depois de `suavizar`?

___

<details><summary>Consultar dica</summary>

O resto da divisão por 2 diz se um número é par. O que tens de tirar a 141 para chegares a 140? E a 140? O que somas depois? Para a última pergunta, o que acontece a um par quando lhe somas 1?

<details><summary>Ver solução</summary>

```python
import numpy as np


def esconder(a, segredo):
  """Devolve a imagem com o segredo guardado em pares e ímpares."""
  if a.shape != segredo.shape:
    raise ValueError("a imagem e o segredo têm tamanhos diferentes")
  return a - a % 2 + segredo


def revelar(a):
  """Devolve 1 em cada píxel ímpar e 0 em cada píxel par."""
  return a % 2
```

```python
import numpy as np
import pytest
from segredo import esconder, revelar


def test_pares_e_impares():
  a = np.array([[140, 141, 140, 141], [0, 255, 0, 255]], dtype=np.uint8)
  segredo = np.array([[0, 0, 1, 1], [0, 0, 1, 1]], dtype=np.uint8)
  b = esconder(a, segredo)
  np.testing.assert_array_equal(b, [[140, 140, 141, 141], [0, 254, 1, 255]])
  assert b.dtype == np.uint8
  np.testing.assert_array_equal(revelar(b), segredo)
  np.testing.assert_array_equal(a, [[140, 141, 140, 141], [0, 255, 0, 255]])


def test_tamanhos_diferentes():
  a = np.zeros((2, 3), dtype=np.uint8)
  for forma in [(1, 3), (3, 2)]:
    with pytest.raises(ValueError):
      esconder(a, np.zeros(forma, dtype=np.uint8))
```

Para a seta, `np.where(SETA == 255, 1, 0).astype(np.uint8)` dá a matriz de 0 e 1. Mostra o desenho revelado com `vmin=0, vmax=1`. Com 255 no máximo, o 1 fica quase preto.

Um píxel muda 1, no máximo. As duas imagens parecem iguais. Não há transbordo, porque o maior par é 254 e 254 + 1 ainda cabe.

Com `clarear(a, 1)`, os pares passam a ímpares e os ímpares a pares. O desenho aparece ao contrário, com 0 no lugar de 1. Só um 255 fica como estava. Depois de `suavizar`, cada píxel do meio é uma média nova e o desenho perde-se aí. Só as margens se mantêm.

Sem a verificação, um segredo com uma só linha repetia-se em todas as linhas da imagem, sem nenhum erro.

</details>

</details>

### C. Tira o nevoeiro de uma fotografia · 10 min

Numa fotografia com nevoeiro, os valores estão todos muito próximos. Em `nevoeiro.py`, um ficheiro novo, escreve `esticar(a)`. Recebe uma imagem `uint8` com pelo menos um píxel. O menor valor passa a 0, o maior a 255 e os outros mantêm a proporção, com a divisão inteira `(v - menor) * 255 // (maior - menor)`. Devolve uma imagem nova, `uint8`. Se todos os píxeis forem iguais, devolve uma cópia.

1. Faz à mão `[[100, 110, 150]]`: ____________. Escreve os testes.
2. Desenha `a` com `imshow`, sem `vmin` nem `vmax`. Ao lado, desenha `esticar(a)` com os extremos fixos em 0 e 255. O que notas? ____________________

Um único píxel preto e um único píxel branco estragam este filtro. Porquê?

___

<details><summary>Consultar dica</summary>

Quanto dá 50 × 255? Cabe em `uint8`? Decide onde convertes. Que divisão falha numa imagem toda igual? Para a última pergunta, calcula o menor e o maior valor de uma imagem com esses dois píxeis.

<details><summary>Ver solução</summary>

O resultado é `[[0, 51, 255]]`.

```python
import numpy as np


def esticar(a):
  """Devolve a imagem com os valores esticados de 0 a 255."""
  menor = a.min()
  maior = a.max()
  if menor == maior:
    return a.copy()
  return ((a.astype(int) - menor) * 255 // (maior - menor)).astype(np.uint8)
```

```python
import numpy as np
from nevoeiro import esticar


def test_esticar():
  a = np.array([[100, 110, 150]], dtype=np.uint8)
  b = esticar(a)
  np.testing.assert_array_equal(b, [[0, 51, 255]])
  assert b.dtype == np.uint8
  np.testing.assert_array_equal(a, [[100, 110, 150]])


def test_ja_esticada():
  a = np.array([[0, 7], [200, 255]], dtype=np.uint8)
  np.testing.assert_array_equal(esticar(a), a)


def test_toda_igual():
  a = np.full((2, 3), 90, dtype=np.uint8)
  b = esticar(a)
  np.testing.assert_array_equal(b, a)
  b[0, 0] = 1
  assert a[0, 0] == 90
```

As duas imagens parecem iguais. É esta conta que `imshow` faz por ti quando não fixas os extremos. No exercício 4 enganava-te e aqui é o que pretendes. A diferença é que agora foste tu a escolher.

Sem converter, `(a - menor) * 255` transbordava. 50 × 255 são 12750.

Com um píxel a 0 e outro a 255, o menor e o maior já são os extremos. A conta não muda nada e o nevoeiro fica. Dois píxeis avariados bastam. É o problema dos valores extremos da ficha 21.

</details>

</details>
