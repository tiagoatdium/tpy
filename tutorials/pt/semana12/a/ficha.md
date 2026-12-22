# 23 · Arrays e matrizes com NumPy

*Semana 12 · Aula A · 90 min*

Com listas, somar dois mil números a outros dois mil exige um ciclo. Com o NumPy basta escrever `a + b`. Os seus arrays parecem listas, mas comportam-se de outra forma. Muitos enganos não dão mensagem nenhuma e hoje vais provocá-los.

Clica em **Começar**. Abre os ficheiros desta aula em `semana12/a`. Com **F7**, confirma que tens o NumPy. Prevê sempre antes de executar. Escreve os testes de cada exercício no seu próprio ficheiro `test_*.py` e clica no código desse ficheiro antes de usares **Ctrl+T**.

## 1. Compara uma lista com um array · 5 min

Um **array** guarda valores todos do mesmo tipo. Escreve na consola.

```python
>>> import numpy as np
>>> lista = [3, 5, 8]
>>> a = np.array([3, 5, 8])
```

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `lista * 2` | | |
| `a * 2` | | |
| `lista + lista` | | |
| `a + a` | | |
| `np.array([1, 2.5])` | | |
| `np.array([1, "2"])` | | |

1. O que aconteceu ao inteiro 1 nas duas últimas linhas? ____________________
2. Executa `a[0] = 7.9` e consulta `a`. O que se perdeu? ____ Houve algum aviso? ____

<details><summary>Consultar dica</summary>

Numa lista, `*` e `+` juntam elementos. O que fazem a cada número de um array? Nas duas últimas linhas, procura um só tipo que sirva para os dois valores. No fim, pensa no tipo que `a` já tinha antes da atribuição.

<details><summary>Ver solução</summary>

```text
[3, 5, 8, 3, 5, 8]
array([ 6, 10, 16])
[3, 5, 8, 3, 5, 8]
array([ 6, 10, 16])
array([1. , 2.5])
array(['1', '2'], dtype='<U21')
```

A lista repete e junta. O array faz a conta em cada posição.

Um array tem um só tipo. Com 2.5, o 1 passou a decimal e aparece como `1.`. Com `"2"`, passou a texto. `<U21` quer dizer texto com 21 caracteres, no máximo. Já não podes fazer contas com ele.

`a` fica com `array([7, 5, 8])`. É um array de inteiros e a parte decimal perdeu-se sem aviso. O tipo decide-se quando crias o array e uma atribuição não o muda. Numa lista, `lista[0] = 7.9` guardava o 7.9.

</details>

</details>

## 2. Lê a profundidade de um lago · 5 min

Uma **matriz** é um array com linhas e colunas. `shape` é o par `(linhas, colunas)`. Em `mapa[1, 2]`, a linha vem primeiro. Um `:` sozinho escolhe todas. Executa `lago.py`.

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `mapa.shape` | | |
| `mapa[1, 2]` | | |
| `mapa[1][2]` | | |
| `mapa[:, 0]` | | |
| `mapa[1:3, 0:2]` | | |
| `mapa[1:3][0:2]` | | |

1. Um barco está em x = 3, y = 0, com x para a direita e y para baixo. Escreve a expressão que dá a profundidade. ____________
2. Por que diferem as duas últimas linhas?

___

<details><summary>Consultar dica</summary>

Lê `mapa[1:3][0:2]` em dois passos. Que matriz dá `mapa[1:3]`? O que escolhe depois `[0:2]` nessa matriz, linhas ou colunas? Para o barco, qual das duas coordenadas diz a linha?

<details><summary>Ver solução</summary>

```text
(3, 4)
np.int64(9)
np.int64(9)
array([0, 1, 0])
array([[1, 5],
       [0, 4]])
array([[1, 5, 9, 2],
       [0, 4, 6, 3]])
```

`np.int64(9)` é o inteiro 9, guardado num tipo do NumPy. Podes compará-lo com 9.

O barco está em `mapa[0, 3]`, com 1 metro de fundo. A linha é o y e vem primeiro.

`mapa[1:3]` dá uma matriz com as linhas 1 e 2. O segundo `[0:2]` volta a escolher linhas, as duas primeiras dessa matriz, e ficam todas as colunas. Para um só elemento, `mapa[1][2]` funciona, porque `mapa[1]` já é uma linha. Com fatias, usa sempre a vírgula.

</details>

</details>

## 3. Pinta um tabuleiro e testa-o · 10 min

`np.full((2, 3), 7)` cria uma matriz com 2 linhas e 3 colunas, cheia de 7. `np.zeros((2, 3), dtype=np.uint8)` cria-a com zeros. O `dtype` é o tipo dos valores e `np.uint8` guarda inteiros de 0 a 255.

Cria `a = np.full((2, 3), 7)` na consola. Qual destas linhas dá erro e quais aceitam arrays diferentes?

| Linha | Previsão | Consola |
| --- | --- | --- |
| `a == a` | | |
| `assert a == a` | | |
| `np.array_equal(a, [[7, 7]])` | | |
| `np.testing.assert_array_equal(a, 7)` | | |
| `np.testing.assert_array_equal(a, np.full((2, 3), 7.0))` | | |

Se `assert_array_equal` não mostrar nada, um teste com ela passava.

Uma atribuição a uma fatia, como `a[0, :] = 5`, altera todas as suas posições. Em `tabuleiro.py`, um ficheiro novo, escreve `xadrez(linhas, colunas)`. Devolve uma matriz `uint8` com 0 e 1 alternados nas linhas e nas colunas. A posição `[0, 0]` tem 0. Os dois argumentos são inteiros positivos. Usa fatias com passo, sem ciclos.

Testa em `test_tabuleiro.py`. Que verificação tens de juntar a `assert_array_equal`? ____________________

<details><summary>Consultar dica</summary>

Um `assert` precisa de um só `True` ou `False`. Quantos dá `a == a`? Para o tabuleiro, desenha 3 linhas e 4 colunas. Que colunas têm 1 nas linhas 0 e 2? E na linha 1? Cada grupo de linhas pede uma atribuição.

<details><summary>Ver solução</summary>

`a == a` dá uma matriz de seis `True`. O `assert` dá `ValueError`, porque o Python não sabe resumir seis respostas numa só. O mesmo acontece com `if a == a`. `np.array_equal` dá `False`, porque os `shape` são diferentes.

Os dois últimos passam. `assert_array_equal` compara um número com todas as posições. Também não olha para o tipo, por isso 7 e 7.0 contam como iguais.

```python
import numpy as np


def xadrez(linhas, colunas):
  """Devolve uma matriz com 0 e 1 alternados. Começa em 0."""
  t = np.zeros((linhas, colunas), dtype=np.uint8)
  t[::2, 1::2] = 1
  t[1::2, ::2] = 1
  return t
```

```python
import numpy as np
from tabuleiro import xadrez


def test_tres_por_quatro():
  t = xadrez(3, 4)
  np.testing.assert_array_equal(t, [[0, 1, 0, 1], [1, 0, 1, 0], [0, 1, 0, 1]])
  assert t.dtype == np.uint8


def test_uma_posicao():
  np.testing.assert_array_equal(xadrez(1, 1), [[0]])
```

Junta sempre a verificação do `dtype`. Sem `dtype=np.uint8`, `np.zeros` cria decimais e só esse `assert` falha. Escreve o resultado esperado por extenso, com todas as linhas, e o `shape` também fica verificado. Se comparares com um só número, verifica o `shape` à parte.

</details>

</details>

## 4. Corrige um recorte · 10 min

`recortar(a, linha, coluna, altura, largura)` devia devolver uma matriz independente, com essa região e o mesmo `dtype`. A região cabe sempre em `a`. Os testes de `test_recorte.py` passam.

1. Executa `recorte.py`. Que `shape` devia ter o resultado? ____ E qual tem? ____
2. Escreve um teste que falhe e corrige a função. O que têm em comum os recortes dos testes entregues? ____________________
3. Escreve estas linhas na consola. Prevê `lista` ____________ e `a` ____________. Confirma.

```python
>>> lista = [1, 2, 3]
>>> parte = lista[0:2]
>>> parte[0] = 99
>>> a = np.array([1, 2, 3])
>>> vista = a[0:2]
>>> vista[0] = 99
```

Uma fatia de um array é uma **vista**, outra janela para os mesmos valores. `vista.copy()` cria um array independente. **Caixas** escreve os valores de cada array, mas não mostra que são partilhados.

4. Escreve um teste que altere o recorte e verifique o original. Vê-o falhar e corrige.

Na ficha 10, `lista[:]` copiava uma lista. `a[:]` também copia um array? Porquê?

___

<details><summary>Consultar dica</summary>

Para o primeiro erro, compara a função com a última linha da tabela do exercício 2. Que recortes não precisam da segunda fatia? Para o segundo, de quem são os valores que alteras no recorte?

<details><summary>Ver solução</summary>

O resultado devia ter `(3, 2)` e tem `(2, 4)`. A segunda fatia escolheu linhas. Os recortes entregues começam todos na coluna 0 e ocupam a largura inteira. Aí, a segunda fatia não tira nada e o erro não se vê.

`lista` continua `[1, 2, 3]`. `a` passa a `array([99,  2,  3])`.

```python
def recortar(a, linha, coluna, altura, largura):
  """Devolve uma matriz independente com essa região."""
  return a[linha:linha + altura, coluna:coluna + largura].copy()
```

```python
def test_meio_da_matriz():
  b = recortar(A, 0, 1, 1, 2)
  np.testing.assert_array_equal(b, [[2, 3]])
  b = recortar(A, 1, 2, 2, 1)
  np.testing.assert_array_equal(b, [[6], [9]])


def test_independente():
  a = np.array([[1, 2], [3, 4]], dtype=np.uint8)
  b = recortar(a, 0, 0, 1, 2)
  b[0, 0] = 99
  np.testing.assert_array_equal(a, [[1, 2], [3, 4]])
```

Os recortes do primeiro teste não são quadrados. Um recorte quadrado podia esconder uma troca de altura com largura.

`a[:]` não copia. É uma vista de todos os valores e alterá-la muda `a`. Usa `.copy()`. O NumPy cria vistas para não copiar milhões de valores sem precisares. Também te permitem escrever `t[1::2, ::2] = 1`, como no exercício 3.

</details>

</details>

## 5. Passa do limite de 255 · 5 min

O tipo `uint8` só vai de 0 a 255. Quando uma conta sai destes limites, **transborda**. Depois do 255 volta ao 0 e antes do 0 vem o 255. `astype(int)` devolve um array novo com inteiros maiores.

```python
>>> a = np.array([200, 90], dtype=np.uint8)
>>> b = np.array([100, 20], dtype=np.uint8)
```

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `a + b` | | |
| `b - a` | | |
| `a + 100` | | |
| `a + 300` | | |
| `np.uint8(200) + np.uint8(100)` | | |
| `a.sum()` | | |
| `a.astype(int) + b` | | |

Que resultado errado apareceu com um aviso? ____________________ E quais apareceram sem nenhum? ____________________

<details><summary>Consultar dica</summary>

Há 256 valores, de 0 a 255. Quanto tens de tirar a 300 para voltares a esses limites? E quanto tens de somar a -100? Em `a + 300`, repara no próprio 300, antes de qualquer soma.

<details><summary>Ver solução</summary>

```text
array([ 44, 110], dtype=uint8)
array([156, 186], dtype=uint8)
array([ 44, 190], dtype=uint8)
OverflowError: Python integer 300 out of bounds for uint8
np.uint8(44)
np.uint64(290)
array([300, 110])
```

200 + 100 são 300 e 300 - 256 são 44. 100 - 200 são -100 e -100 + 256 são 156.

Só a soma de dois números soltos mostra um aviso, `RuntimeWarning: overflow encountered in scalar add`. Nos arrays, `a + b`, `b - a` e `a + 100` dão resultados errados em silêncio.

`a + 300` dá erro, porque o 300 não cabe em `uint8`. O 100 cabe e a conta avança. `a.sum()` não transborda aqui, porque o NumPy soma num tipo maior, `uint64`. `a.astype(int)` também passa a um tipo maior antes da conta.

</details>

</details>

## 6. Confere dois relógios · 10 min

Dois relógios medem a pulsação das mesmas pessoas, em batimentos por minuto. Em `relogios.py`, `media(a, b)` recebe dois arrays `uint8` com o mesmo `shape` e devolve a média de cada par. Os testes de `test_relogios.py` passam.

1. Executa. Que valor é impossível? ____ Quanto devia ser? ____
2. Qual é a menor soma de um par que dá uma média errada? ____ Escreve um teste com ela. Vê-o falhar e corrige a função.
3. Escreve `desacordo(a, b)`. Devolve, para cada par, quantos batimentos separam os dois relógios, sem sinal. `abs` aceita um array.
4. Testa `desacordo`. Que resultado dava `abs(a - b)` com 60 em `a` e 62 em `b`? ____

Um colega corrigiu a média com `(a + b).astype(int) / 2`. Resultou? Porquê?

___

<details><summary>Consultar dica</summary>

A média de 151 e 157 é um número pequeno, mas o computador precisa primeiro da soma. Onde a guarda? Em que momento tem de mudar o tipo, antes ou depois dessa conta? No `desacordo`, põe o valor maior ora em `a` ora em `b`.

<details><summary>Ver solução</summary>

O programa mostra `[ 61. 120.  26.  98.]`. A terceira pessoa devia ter 154. A soma, 308, transbordou para 52. A menor soma errada é 256, que passa a 0.

```python
def media(a, b):
  """Devolve a média das duas medições de cada pessoa."""
  return (a.astype(int) + b) / 2


def desacordo(a, b):
  """Devolve quantos batimentos separam as duas medições."""
  return abs(a.astype(int) - b)
```

Importa também `desacordo` nos testes.

```python
def test_soma_no_limite():
  a = np.array([127, 128, 220], dtype=np.uint8)
  b = np.array([128, 128, 210], dtype=np.uint8)
  np.testing.assert_array_equal(media(a, b), [127.5, 128, 215])


def test_desacordo():
  a = np.array([60, 62, 70, 255], dtype=np.uint8)
  b = np.array([62, 60, 70, 0], dtype=np.uint8)
  np.testing.assert_array_equal(desacordo(a, b), [2, 2, 0, 255])
```

`abs(a - b)` dava 254. A subtração já tinha dado a volta e `abs` recebia um número positivo.

A correção do colega não resulta. `a + b` faz-se primeiro, ainda em `uint8`. Converter depois guarda o resultado errado num tipo maior. Basta converter um dos arrays, desde que seja antes da conta.

Os testes entregues usavam pessoas paradas ou a caminhar. Nenhuma soma chegava a 256. Quem corre passa facilmente desse limite. Quando há um tipo com limites, testa junto deles.

</details>

</details>

## 7. Encontra a hora mais cheia · 10 min

`escalada.py` guarda as pessoas num ginásio de escalada, com uma linha por dia e uma coluna por hora. `sum()` soma tudo. `sum(axis=0)` dá um valor por **coluna** e `sum(axis=1)` um por **linha**. `mean`, `max` e `argmax`, a posição do maior, também aceitam `axis`. Executa o programa.

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `SEMANA.sum(axis=0)` | | |
| `SEMANA.mean(axis=1)` | | |
| `SEMANA.argmax(axis=1)` | | |
| `SEMANA.argmax()` | | |

1. Que hora mostra o programa? ____ Qual é a certa? ____
2. Os dois testes passam. O que têm em comum as matrizes deles? ____________________ Escreve um que falhe e corrige a função. Num empate, vale a primeira hora.
3. Escreve e testa `dias_cheios(a, lotacao)`, que devolve quantos dias tiveram pelo menos uma hora com `lotacao` pessoas ou mais. `(a > 5).sum()` conta os `True`.

Por que não basta experimentar uma matriz quadrada quando usas `axis`?

___

<details><summary>Consultar dica</summary>

Quantos valores esperas, um por dia ou um por hora? Compara esse número com o tamanho do resultado. Para `dias_cheios`, reduz primeiro cada dia a um só número. Que número do dia chega para saber se alguma hora encheu?

<details><summary>Ver solução</summary>

```text
array([ 34,  96, 128,  70])
array([25., 30., 27.])
array([2, 2, 1])
np.int64(6)
```

Sem `axis`, `argmax` conta as posições todas de seguida, linha a linha. O 50 é a sexta, a contar de 0.

O programa mostra 1 e a hora certa é a 2. `axis=1` somou cada dia e a função devolveu o dia mais cheio. O 1 também existe como hora e por isso parece certo.

```python
def hora_cheia(a):
  """Devolve a posição da hora com mais pessoas, somando todos os dias."""
  return a.sum(axis=0).argmax()


def dias_cheios(a, lotacao):
  """Devolve quantos dias tiveram uma hora com essa lotação ou mais."""
  return (a.max(axis=1) >= lotacao).sum()
```

Importa também `dias_cheios` nos testes.

```python
def test_mais_horas_do_que_dias():
  assert hora_cheia(np.array([[1, 2, 9], [5, 5, 5]])) == 2


def test_empate():
  assert hora_cheia(np.array([[1, 4, 0], [3, 0, 4]])) == 0


def test_dias_cheios():
  a = np.array([[10, 30, 5], [30, 31, 0], [29, 0, 1], [0, 30, 0]])
  assert dias_cheios(a, 30) == 3
  assert dias_cheios(a, 32) == 0
```

As matrizes dos testes entregues são quadradas, e nelas o dia mais cheio tem o mesmo número que a hora mais cheia. Numa matriz quadrada, os dois eixos dão resultados do mesmo tamanho. A troca só se nota se os valores forem diferentes. Com 2 dias e 3 horas, a resposta 2 nem sequer podia ser um dia.

</details>

</details>

## 8. Ignora as sondas avariadas · 10 min

`aquarios.py` tem as temperaturas `T`, com uma linha por aquário. Um 0 diz que a sonda falhou. `T > 28` é uma **máscara**, uma matriz de `True` e `False`. `T[T > 28]` escolhe os valores onde a máscara tem `True`. Combina máscaras com `&` (e), `|` (ou) e `~` (não). Põe cada comparação entre parênteses.

Executa o ficheiro.

| Expressão | Previsão | Consola |
| --- | --- | --- |
| `T[T > 28]` | | |
| `(T == 0).sum()` | | |
| `T[(T > 0) & (T < 24)]` | | |
| `(T > 0) and (T < 24)` | | |
| `T[~(T > 0)]` | | |

No mesmo ficheiro, escreve duas funções para arrays de decimais.

- `media_valida(t)` devolve a média dos valores diferentes de 0. Se não houver nenhum, devolve `None`.
- `sem_falhas(t, valor)` devolve um array novo, com `valor` em vez de cada 0. `b[mascara] = 5` altera só as posições com `True`.

Escreve os testes em `test_aquarios.py`. Que erro só se vê num teste ao array original? ____________________

Por que motivo `and` não serve para máscaras?

___

<details><summary>Consultar dica</summary>

Uma máscara pode não escolher nada. Como sabes quantos valores escolheu, antes de fazeres a média? Em `sem_falhas`, que array estás a alterar? Para a última pergunta, recorda o `assert a == a` do exercício 3.

<details><summary>Ver solução</summary>

```text
array([28.5, 29. , 30. ])
np.int64(3)
array([21.5, 23. ])
ValueError
array([0., 0., 0.])
```

O resultado de `T[T > 28]` tem uma só dimensão. Os valores escolhidos não formam um retângulo.

```python
def media_valida(t):
  """Devolve a média dos valores diferentes de 0, ou None."""
  validos = t[t != 0]
  if len(validos) == 0:
    return None
  return validos.mean()


def sem_falhas(t, valor):
  """Devolve um array novo com esse valor em vez de cada 0."""
  b = t.copy()
  b[b == 0] = valor
  return b
```

```python
import numpy as np
from aquarios import media_valida, sem_falhas


def test_media_valida():
  assert media_valida(np.array([[20.0, 0.0], [0.0, 25.0]])) == 22.5
  assert media_valida(np.array([24.0, 26.0])) == 25


def test_nenhuma_valida():
  assert media_valida(np.array([0.0, 0.0])) is None


def test_sem_falhas():
  t = np.array([[20.0, 0.0, 21.0], [0.0, 25.0, 22.0]])
  b = sem_falhas(t, 23.5)
  np.testing.assert_array_equal(b, [[20, 23.5, 21], [23.5, 25, 22]])
  np.testing.assert_array_equal(t, [[20, 0, 21], [0, 25, 22]])
```

Sem `.copy()`, `b` é outro nome para `t` e as falhas desaparecem também no original. O resultado está certo e só a última linha dos testes apanha o erro.

Sem valores válidos, `mean()` mostra um aviso e devolve `nan`. O `if` evita-o. `if not validos` não servia. Dá `ValueError` com um array vazio e também com vários valores.

`and` precisa que cada lado seja um só verdadeiro ou falso. Uma máscara tem muitos e o NumPy recusa escolher por ti. `&` combina as máscaras posição a posição. Sem os parênteses, o `&` fazia-se antes das comparações e aqui dava `TypeError`.

</details>

</details>

## 9. Mede se vale a pena · 5 min

`np.arange(n)` cria um array com os inteiros de 0 a `n - 1`. `tempos.py` duplica `n` números de três formas. Executa e copia os tempos.

| Forma | 5 números | 100000 números |
| --- | --- | --- |
| Ciclo na lista | | |
| Array inteiro | | |
| Ciclo no array | | |

1. Quem ganha com 5 números? ____________ E com 100000? ____________
2. Um colega trocou as listas por arrays e manteve os ciclos. O programa ficou mais rápido? ____

Quando compensa usar o NumPy?

___

<details><summary>Consultar dica</summary>

Uma operação do NumPy tem um custo para começar, mesmo com poucos números. Com quantos elementos deixa esse custo de se notar? Na última linha da tabela, quem percorre os elementos, o NumPy ou o Python?

<details><summary>Ver solução</summary>

Os tempos mudam de computador para computador. Olha para a ordem. Com 5 números costuma ganhar o ciclo na lista. Com 100000, o array inteiro ganha por muito, dezenas de vezes mais rápido.

O programa do colega ficou mais lento. O ciclo no array é mais lento do que o ciclo na lista. Em cada volta, o Python tem de criar um objeto do NumPy para um só número.

Compensa quando tens muitos números e fazes a mesma conta com todos, sem ciclos. O trabalho repetido passa para código já compilado, que percorre valores do mesmo tipo guardados lado a lado. Com meia dúzia de números, uma lista chega. Todas as formas são `O(n)`. Muda o custo de cada passo.

</details>

</details>

## 10. Descobre que zona do vulcão aqueceu · 20 min

Um aparelho mediu duas vezes a temperatura do chão de um vulcão. `vulcao.py` tem as matrizes `ANTES` e `DEPOIS`, em graus e em `uint8`. No mesmo ficheiro, escreve três funções que não alterem o que recebem.

- `subida(antes, depois)` devolve quantos graus subiu cada posição. O valor é negativo onde arrefeceu. Se as matrizes não tiverem o mesmo `shape`, dá `ValueError`.
- `alerta(antes, depois, limite)` devolve uma máscara, com `True` onde a temperatura subiu `limite` graus ou mais. Recusa os mesmos casos.
- `zona(mascara)` devolve o tuplo `(linha, coluna, altura, largura)` do menor retângulo que contém todos os `True`. Se não houver nenhum, devolve `None`.

O programa principal usa o limite 5. Mostra a maior subida, o tuplo da zona e essa parte de `DEPOIS`, com o teu `recortar`. Sem zona, mostra `Sem alertas`.

Planeia os testes antes de programares e escreve-os em `test_vulcao.py`.

| Caso de teste | Erro que revela |
| --- | --- |
| | |
| | |
| | |
| | |

1. Quantas posições da zona estão em alerta? ____ E quantas tem a zona? ____
2. Alguém subtraiu em `uint8`. Que zona obteve com estes dados? ____________ Porquê?

___

3. Sem a verificação do `shape`, o que devolve `subida` com uma matriz de 2 linhas e outra de 1 linha, ambas com 3 colunas? ____________________

- [ ] Um dos meus testes tem uma posição que arrefeceu e outro usa uma máscara que não é quadrada.

<details><summary>Consultar dica</summary>

Resolve `zona` primeiro no papel. Quantos `True` há em cada linha? E em cada coluna? As linhas que interessam são as que têm pelo menos um. Dessas, precisas da primeira e da última. `enumerate` dá-te as posições. Quantas linhas há de 1 a 3, com as duas incluídas?

<details><summary>Ver solução</summary>

Este é um módulo possível. `ANTES` e `DEPOIS` ficam como estavam, a seguir aos `import`.

```python
import numpy as np
from recorte import recortar


def subida(antes, depois):
  """Devolve quantos graus subiu cada posição."""
  if antes.shape != depois.shape:
    raise ValueError("as matrizes têm tamanhos diferentes")
  return depois.astype(int) - antes


def alerta(antes, depois, limite):
  """Devolve True em cada posição que subiu pelo menos esse limite."""
  return subida(antes, depois) >= limite


def zona(mascara):
  """Devolve linha, coluna, altura e largura da zona com True, ou None."""
  linhas = [i for i, n in enumerate(mascara.sum(axis=1)) if n > 0]
  colunas = [i for i, n in enumerate(mascara.sum(axis=0)) if n > 0]
  if not linhas:
    return None
  altura = linhas[-1] - linhas[0] + 1
  largura = colunas[-1] - colunas[0] + 1
  return linhas[0], colunas[0], altura, largura


if __name__ == "__main__":
  print("Maior subida", subida(ANTES, DEPOIS).max())
  z = zona(alerta(ANTES, DEPOIS, 5))
  if z is None:
    print("Sem alertas")
  else:
    linha, coluna, altura, largura = z
    print("Zona", z)
    print(recortar(DEPOIS, linha, coluna, altura, largura))
```

Estes são os testes, em `test_vulcao.py`.

```python
import numpy as np
import pytest
from vulcao import alerta, subida, zona


def test_subida():
  antes = np.array([[40, 50, 0], [90, 30, 255]], dtype=np.uint8)
  depois = np.array([[45, 48, 255], [90, 31, 0]], dtype=np.uint8)
  s = subida(antes, depois)
  np.testing.assert_array_equal(s, [[5, -2, 255], [0, 1, -255]])
  np.testing.assert_array_equal(antes, [[40, 50, 0], [90, 30, 255]])
  np.testing.assert_array_equal(depois, [[45, 48, 255], [90, 31, 0]])


def test_tamanhos_diferentes():
  a = np.zeros((2, 3), dtype=np.uint8)
  for forma in [(1, 3), (2, 1), (3, 2)]:
    b = np.zeros(forma, dtype=np.uint8)
    with pytest.raises(ValueError):
      subida(a, b)
    with pytest.raises(ValueError):
      alerta(b, a, 5)


def test_alerta_no_limite():
  antes = np.array([[40, 40, 40, 40]], dtype=np.uint8)
  depois = np.array([[44, 45, 46, 30]], dtype=np.uint8)
  m = alerta(antes, depois, 5)
  np.testing.assert_array_equal(m, [[False, True, True, False]])
  assert m.dtype == bool


def test_zona():
  m = np.zeros((4, 6), dtype=bool)
  assert zona(m) is None
  m[2, 3] = True
  assert zona(m) == (2, 3, 1, 1)
  m[1, 5] = True
  assert zona(m) == (1, 3, 2, 3)
  m[3, 0] = True
  assert zona(m) == (1, 0, 3, 6)
```

O programa mostra isto.

```text
Maior subida 15
Zona (1, 2, 3, 3)
[[73 63 43]
 [99 95 58]
 [82 64 41]]
```

A zona tem 9 posições e só 4 estão em alerta. O retângulo contém todas as que aqueceram, mas também outras. Uma sonda avariada num canto bastava para o esticar até lá. Olha também para a máscara antes de tirares conclusões.

Em `uint8`, uma descida de 1 grau dá 255 e parece a maior subida de todas. Há posições que arrefeceram junto às quatro margens e a zona passa a ser `(0, 0, 4, 6)`, a matriz inteira.

Sem a verificação, o NumPy repete a única linha da segunda matriz e devolve 2 linhas com 3 colunas. Não dá erro e metade das contas usa medições de outro sítio. Com 2 e 3 linhas já dava `ValueError`. Vais usar essa repetição de propósito na ficha 24.

Dois `True` em cantos opostos testam melhor do que uma mancha cheia. O tuplo `(1, 3, 2, 3)` revela uma troca de linhas com colunas e um `+ 1` esquecido.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Conta as minas à volta · 15 min

Em `minas.py`, cada 1 de `CAMPO` é uma mina. Escreve `vizinhas(campo)`. Recebe uma matriz `uint8` só com 0 e 1 e devolve outra com o mesmo `shape`. Cada posição diz quantas minas há nas posições à volta, até 8, contando as diagonais. Não conta a própria posição. O campo recebido fica igual.

1. Na consola, experimenta `CAMPO[2:9, 3:9]` e `CAMPO[-1:2, 0:2]`. Que limite da fatia tens de corrigir, o de baixo ou o de cima? ____________
2. Testa um campo de uma só posição e um com uma mina em cada canto.

Sem corrigires esse limite, em que linha e em que coluna podem aparecer erros? Porquê?

___

<details><summary>Consultar dica</summary>

Para cada posição, a vizinhança é uma fatia com 3 linhas e 3 colunas, menos o que cai fora. Uma fatia que passa do fim corta-se sozinha. O que significa -1 numa fatia? No fim, falta descontar uma posição.

<details><summary>Ver solução</summary>

`CAMPO[2:9, 3:9]` dá as duas linhas e duas colunas que existem. `CAMPO[-1:2, 0:2]` dá uma matriz sem linhas, porque -1 é a última linha e a fatia já começa depois do fim. Só o limite de baixo precisa de correção.

```python
def vizinhas(campo):
  """Devolve quantas minas há à volta de cada posição."""
  linhas, colunas = campo.shape
  contas = np.zeros((linhas, colunas), dtype=int)
  for i in range(linhas):
    for j in range(colunas):
      volta = campo[max(0, i - 1):i + 2, max(0, j - 1):j + 2]
      contas[i, j] = volta.sum() - campo[i, j]
  return contas
```

```python
import numpy as np
from minas import vizinhas


def test_uma_posicao():
  np.testing.assert_array_equal(vizinhas(np.array([[1]], dtype=np.uint8)), [[0]])


def test_cantos():
  campo = np.array([[1, 0, 1], [0, 0, 0], [1, 0, 1]], dtype=np.uint8)
  np.testing.assert_array_equal(vizinhas(campo), [[0, 2, 0], [2, 4, 2], [0, 2, 0]])
  np.testing.assert_array_equal(campo, [[1, 0, 1], [0, 0, 0], [1, 0, 1]])


def test_duas_linhas():
  campo = np.array([[1, 1, 0, 0], [0, 1, 0, 1]], dtype=np.uint8)
  np.testing.assert_array_equal(vizinhas(campo), [[2, 2, 3, 1], [3, 2, 3, 0]])
```

Sem `max(0, ...)`, os erros aparecem na linha 0 e na coluna 0. Só aí `i - 1` ou `j - 1` dá -1. As outras posições ficam certas. O teste com uma só posição passa, porque aí a última linha é também a primeira. Os outros dois falham.

Se houver uma mina na margem, como em `CAMPO`, a fatia vazia soma 0 e falta tirar 1. O tipo do resultado não tem negativos. A conta dá a volta, para um número enorme, e o programa para com `OverflowError`.

Aqui há dois ciclos em Python, um por posição. Para um campo de jogo chega.

</details>

</details>

### B. Roda uma peça · 10 min

Num jogo de encaixar peças, cada peça é uma matriz de 0 e 1. `a.T` troca as linhas com as colunas.

Em `peca.py`, um ficheiro novo, escreve `rodar(peca)`. Devolve uma matriz independente, com a peça rodada um quarto de volta para a direita, no sentido dos ponteiros do relógio. A primeira linha passa a ser a última coluna. O `dtype` mantém-se. Não uses `np.rot90`.

1. Desenha no papel a peça `[[1, 1, 1], [1, 0, 0]]` e a sua rotação.
2. Testa essa peça. Testa também uma propriedade que valha para qualquer peça.

Por que é mau teste um quadrado cheio?

___

<details><summary>Consultar dica</summary>

Experimenta `a.T` com a peça. O que falta para ficar igual ao teu desenho? Uma fatia com passo -1 inverte uma ordem. Tens de inverter as linhas antes de `.T` ou depois? Para a propriedade, quantas rotações voltam ao início?

<details><summary>Ver solução</summary>

```python
def rodar(peca):
  """Devolve a peça rodada um quarto de volta para a direita."""
  return peca[::-1].T.copy()
```

```python
import numpy as np
from peca import rodar

PECA = np.array([[1, 1, 1], [1, 0, 0]], dtype=np.uint8)


def test_para_a_direita():
  b = rodar(PECA)
  np.testing.assert_array_equal(b, [[1, 1], [0, 1], [0, 1]])
  assert b.dtype == PECA.dtype


def test_quatro_vezes():
  b = PECA
  for i in range(4):
    b = rodar(b)
  np.testing.assert_array_equal(b, PECA)


def test_independente():
  a = PECA.copy()
  b = rodar(a)
  b[0, 0] = 0
  np.testing.assert_array_equal(a, PECA)
```

`peca[::-1]` põe a última linha em cima e `.T` transforma as linhas em colunas. As duas operações dão vistas. Sem `.copy()`, mudar a peça rodada mudava a original.

Quatro rotações para a esquerda também voltam ao início. Essa propriedade não apanha o sentido trocado e o primeiro teste é preciso.

Um quadrado cheio fica igual depois de qualquer rotação. Até uma função que devolvesse uma cópia da peça passava.

</details>

</details>

### C. Confirma um quadrado mágico · 10 min

Num quadrado mágico, todas as linhas, todas as colunas e as duas diagonais têm a mesma soma. Em `magico.py`, um ficheiro novo, escreve `magico(a)`. Recebe uma matriz `uint8` com pelo menos uma posição e devolve `True` ou `False`. Uma matriz com um número de linhas diferente do de colunas não é mágica. Os números podem repetir-se.

1. Testa `[[2, 7, 6], [9, 5, 1], [4, 3, 8]]`. Troca duas linhas e testa outra vez. O que muda?

___

2. Soma 100 a todos os números e testa. Tens a mesma resposta?

Escreve um teste em que só uma das diagonais esteja errada.

<details><summary>Consultar dica</summary>

`a[i, i]` está numa das diagonais. Que coluna tem a outra, na linha `i`? Se juntares todas as somas num conjunto, quantos elementos deve ele ter? Cuidado com a função `sum` do Python, que soma os números soltos um a um. De que tipo é cada um?

<details><summary>Ver solução</summary>

```python
def magico(a):
  """Diz se linhas, colunas e diagonais têm todas a mesma soma."""
  linhas, colunas = a.shape
  if linhas != colunas:
    return False
  b = a.astype(int)
  somas = set(b.sum(axis=0)) | set(b.sum(axis=1))
  somas.add(sum([b[i, i] for i in range(linhas)]))
  somas.add(sum([b[i, linhas - 1 - i] for i in range(linhas)]))
  return len(somas) == 1
```

```python
import numpy as np
from magico import magico

A = np.array([[2, 7, 6], [9, 5, 1], [4, 3, 8]], dtype=np.uint8)


def test_magico():
  assert magico(A)
  assert magico(A + 100)
  assert magico(np.array([[7]], dtype=np.uint8))


def test_linhas_trocadas():
  assert not magico(np.array([[9, 5, 1], [2, 7, 6], [4, 3, 8]], dtype=np.uint8))


def test_uma_diagonal():
  a = np.array([[0, 1, 2], [1, 2, 0], [2, 0, 1]], dtype=np.uint8)
  assert not magico(a)
  assert not magico(a[::-1])


def test_nao_quadrada():
  assert not magico(np.array([[5, 5, 5], [5, 5, 5]], dtype=np.uint8))
  assert not magico(np.zeros((2, 3), dtype=np.uint8))
```

Ao trocar linhas, as somas das linhas e das colunas ficam iguais. Só mudam as diagonais. Sem as verificar, a função aceitava o quadrado trocado.

Em `test_uma_diagonal`, `a` só tem uma diagonal errada. Com as linhas ao contrário, `a[::-1]`, o erro passa para a outra.

Com mais 100, cada soma é 315. `a.sum(axis=0)` não transborda, mas `sum` do Python soma `uint8` com `uint8` e dá a volta. Sem `astype(int)`, as diagonais davam 59 e a resposta passava a `False`.

A matriz de zeros é o caso que exige a comparação de linhas com colunas. Todas as somas são 0 e, sem ela, a função respondia `True`.

</details>

</details>
