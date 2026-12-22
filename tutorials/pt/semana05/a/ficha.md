# 09 · Listas e compreensões de listas

*Semana 05 · Aula A · 90 min*

Um texto só guarda caracteres e nunca muda. Uma lista guarda valores de qualquer tipo e pode crescer, encolher e mudar. Hoje vais guardar, limpar e resumir muitos dados de uma vez.

Clica em **Começar**. Abre os ficheiros desta aula em `semana05/a`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Guarda valores por ordem · 5 min

Uma **lista** escreve-se entre `[` e `]`. `[]` é a lista vazia. Os índices, as fatias, `len` e `in` funcionam como nos textos. `append(x)` acrescenta `x` no fim.

```python
>>> pontos = [14, 9, 17]
```

Prevê e executa pela ordem.

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `pontos[0] = pontos[0] + 1` | | |
| `pontos[0] + pontos[-1]` | | |
| `9 in pontos[2:]` | | |
| `pontos[3] = 12` | | |
| `pontos.append([12, 10])` | | |
| `len(pontos)` | | |

Repõe `pontos = [14, 9, 17]`. Com `+`, que junta duas listas, acrescenta 12 e 10 como dois valores. ____________________

<details><summary>Consultar dica</summary>

Num texto não podias atribuir um valor a um índice. Numa lista podes, mas essa posição já existe? Antes da última linha, escreve só `pontos` na consola e conta os elementos.

<details><summary>Ver solução</summary>

A primeira e a quinta linhas não mostram nada. As outras dão `32`, `False`, `IndexError` e `4`.

Uma atribuição só troca um valor que já existe. A posição 3 ainda não existia. Para a lista crescer, usa `append`, que acrescenta sempre **um** elemento. Aqui, esse elemento é uma lista e `pontos` fica `[15, 9, 17, [12, 10]]`.

```python
pontos = pontos + [12, 10]
```

O resultado é `[14, 9, 17, 12, 10]`.

</details>

</details>

## 2. Retira por valor ou posição · 5 min

`remove(x)` retira a primeira ocorrência do **valor** `x`. `del lista[i]` e `pop(i)` retiram a **posição** `i`. Só `pop` devolve o que retirou. `insert(i, x)` põe `x` na posição `i`. `index(x)` dá a posição de `x`.

```python
>>> senhas = [2, 3, 1, 3]
```

Escreve a lista após cada linha.

| Instrução | Previsão | Resultado |
| --- | --- | --- |
| `senhas.remove(3)` | | |
| `senhas.insert(1, 4)` | | |
| `del senhas[senhas.index(1)]` | | |
| `senhas.remove(1)` | | |
| `senhas.pop(1)` | | |

Por que só uma das duas últimas dá erro?

___

<details><summary>Consultar dica</summary>

Em cada linha, pergunta se o número é uma senha ou um lugar na lista. Quando chegas à quarta linha, que senhas restam? E que posições existem?

<details><summary>Ver solução</summary>

Este é o resultado de cada linha.

```text
[2, 1, 3]
[2, 4, 1, 3]
[2, 4, 3]
ValueError
[2, 3]
```

`remove(3)` só retira o primeiro 3. A terceira linha procura a posição da senha 1 e retira essa posição. Depois disso já não existe o **valor** 1, e `remove(1)` dá `ValueError`. Mas existe a **posição** 1, e `pop(1)` retira e devolve a senha 4.

Para evitar o erro, pergunta antes `if 1 in senhas:`. `pop()`, sem índice, retira o último elemento.

</details>

</details>

## 3. Limpa e numera um histórico · 10 min

Para construir uma lista num ciclo, começa com `[]` e usa `append`. `enumerate` dá a posição e o elemento em cada volta.

```python
for numero, nome in enumerate(["Eva", "Rui"], start=1):
  print(numero, nome)
```

Nesta ficha, as funções devolvem uma lista **nova** e não alteram a que recebem. Completa as duas de `comandos.py`.

- `limpar(linhas)` devolve os textos sem espaços nas pontas. Deixa de fora as linhas sem texto e conserva as repetições.
- `posicoes(historico, alvo)` devolve os números, a partir de 1, de todas as linhas iguais a `alvo`.

1. Em `test_comandos.py`, junta testes com uma lista vazia, um comando repetido e outro ausente. Confirma também que `limpar` não altera a lista recebida.
2. Alguém escreveu `return [historico.index(alvo) + 1]` em `posicoes`. O teste entregue passa. Quais dos teus falham e porquê?

___

<details><summary>Consultar dica</summary>

Retira os espaços antes de decidires se a linha tem texto. Na ficha 5, que valor dava `bool("")`? Para o teste da lista recebida, guarda-a numa variável, chama a função e compara a variável com o valor inicial.

<details><summary>Ver solução</summary>

```python
def limpar(linhas):
  """Devolve as linhas com texto, sem espaços nas pontas."""
  resultado = []
  for linha in linhas:
    comando = linha.strip()
    if comando:
      resultado.append(comando)
  return resultado


def posicoes(historico, alvo):
  """Devolve os números, a partir de 1, das linhas iguais ao alvo."""
  resultado = []
  for numero, comando in enumerate(historico, start=1):
    if comando == alvo:
      resultado.append(numero)
  return resultado
```

```python
def test_lista_vazia():
  assert limpar([]) == []


def test_repeticoes_ficam():
  assert limpar(["abrir", " abrir"]) == ["abrir", "abrir"]


def test_lista_recebida_fica_igual():
  linhas = [" abrir ", ""]
  limpar(linhas)
  assert linhas == [" abrir ", ""]


def test_comando_repetido():
  assert posicoes(["abrir", "sair", "abrir"], "abrir") == [1, 3]


def test_comando_ausente():
  assert posicoes(["abrir"], "sair") == []
```

`index` só encontra a primeira ocorrência. Com o comando repetido, a outra versão devolve `[1]`. Com o ausente, dá `ValueError`. Quando não há nada para guardar, a resposta certa é a lista vazia.

</details>

</details>

## 4. Descobre o que o ciclo salta · 10 min

`sem_publicidade`, em `correio.py`, devia retirar os assuntos que começam por `PROMO`. `assuntos[:]` é uma fatia com todos os elementos e forma uma lista nova. A função passa nos quatro testes de `test_correio.py` e está errada.

1. Segue a chamada com `["PROMO 1", "PROMO 2", "Olá"]`. O `for` começa na posição 0 e avança uma em cada volta. Usa um traço se a volta não acontecer.

| Posição | assunto | restantes no fim da volta |
| --- | --- | --- |
| 0 | | |
| 1 | | |
| 2 | | |

2. Escreve o teste e vê-o falhar. Corrige a função sem retirar elementos durante o ciclo e repete os testes.

Em que listas acerta a versão inicial?

___

<details><summary>Consultar dica</summary>

Depois de retirares o elemento da posição 0, quem passa a ocupar esse lugar? Que posição lê o ciclo a seguir? Para corrigir, em vez de retirares o que não queres, guarda o que queres.

<details><summary>Ver solução</summary>

Na primeira volta, `assunto` é `"PROMO 1"` e ficam `["PROMO 2", "Olá"]`. `"PROMO 2"` passa para a posição 0. O ciclo já vai na posição 1, lê `"Olá"` e acaba. A terceira volta não acontece e a função devolve `["PROMO 2", "Olá"]`.

```python
def sem_publicidade(assuntos):
  """Devolve os assuntos que não começam por PROMO."""
  restantes = []
  for assunto in assuntos:
    if not assunto.startswith("PROMO"):
      restantes.append(assunto)
  return restantes
```

```python
def test_publicidade_seguida():
  assert sem_publicidade(["PROMO 1", "PROMO 2", "Olá"]) == ["Olá"]
```

A versão inicial só acerta quando não há dois anúncios seguidos. O ciclo salta sempre o elemento que vem depois de um anúncio retirado. Se for um assunto normal, fica na lista, como devia. Se for outro anúncio, fica também. Nunca retires nem acrescentes elementos à lista que o `for` está a percorrer.

</details>

</details>

## 5. Ordena os autocarros de uma paragem · 10 min

`split` corta um texto e devolve uma lista de textos. `" - ".join(lista)` faz o contrário e põe ` - ` entre os textos. `sorted(lista)` devolve uma lista nova, ordenada. `lista.sort()` ordena a própria lista.

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `"7  10 9".split()` | | |
| `"7  10 9".split(" ")` | | |
| `sorted("7,10,9".split(","))` | | |
| `" ".join([7, 10, 9])` | | |

Na consola, cria `n = [7, 10, 9]`. Quanto vale `n[1]` depois de `sorted(n)`? ____ E depois de `n.sort()`? ____

Num ficheiro novo, `paragem.py`, escreve `painel(texto)`. Recebe números de autocarros separados por vírgulas e devolve-os por ordem numérica. `"727, 36,  7"` passa a `"7 - 36 - 727"`. Um texto vazio devolve um texto vazio.

Em `test_paragem.py`, que números usas para apanhar quem os ordene como texto? ____________

<details><summary>Consultar dica</summary>

De que tipo são os elementos que `split` devolve? E de que tipo os quer `join`? Precisas de converter duas vezes, uma antes de ordenar e outra depois. Para o texto vazio, experimenta `"".split(",")` na consola.

<details><summary>Ver solução</summary>

Os resultados são `['7', '10', '9']`, `['7', '', '10', '9']`, `['10', '7', '9']` e `TypeError`. Sem argumento, `split` ignora os espaços repetidos. Com `" "`, há um texto vazio entre dois espaços seguidos. Os textos ordenam-se caráter a caráter e `join` só aceita textos.

`n[1]` vale 10 depois de `sorted(n)`, que não altera `n`, e 9 depois de `n.sort()`.

```python
def painel(texto):
  """Devolve os números por ordem crescente, separados por " - "."""
  if not texto:
    return ""
  numeros = []
  for parte in texto.split(","):
    numeros.append(int(parte))
  textos = []
  for numero in sorted(numeros):
    textos.append(str(numero))
  return " - ".join(textos)
```

```python
from paragem import painel


def test_espacos_a_mais():
  assert painel("727, 36,  7") == "7 - 36 - 727"


def test_ordem_numerica():
  assert painel("9,10") == "9 - 10"


def test_um_so_autocarro():
  assert painel("15") == "15"


def test_texto_vazio():
  assert painel("") == ""
```

Se não houver espaços, números com a mesma quantidade de algarismos ficam pela mesma ordem nas duas formas. 9 e 10 revelam a ordenação como texto, mas 1 e 10 não. O exemplo do enunciado também não. Um espaço vem antes de qualquer algarismo e põe os números, por acaso, na ordem certa. `int` ignora os espaços nas pontas. `"".split(",")` dá `['']`, que tem um elemento, e `int("")` dá `ValueError`.

</details>

</details>

## 6. Escreve o ciclo numa só expressão · 10 min

Uma **compreensão** constrói uma lista numa expressão. À esquerda fica o que se guarda. A condição, se existir, fica no fim.

```python
curtos = [nome.lower() for nome in nomes if len(nome) < 5]
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `[n * 2 for n in [1, 2, 3] if n > 1]` | | |
| `[n > 1 for n in [1, 2, 3]]` | | |
| `[n if n > 1 for n in [1, 2, 3]]` | | |
| `[print(n) for n in [1, 2]]` | | |

1. Reescreve `limpar` e `posicoes` com compreensões. Os testes do exercício 3 têm de passar sem alterações.
2. Em `limpar`, experimenta acabar com `if linha`. Que teste falha e o que fica a mais na lista? ____________________
3. Escolhe a forma mais clara para cada tarefa.

| Tarefa | Ciclo ou compreensão | Razão |
| --- | --- | --- |
| Obter o comprimento de cada linha | | |
| Mostrar cada comando com o seu número | | |
| Parar na primeira linha vazia | | |

<details><summary>Consultar dica</summary>

Lê cada compreensão a partir do `for`, como se fosse um ciclo. O que está à esquerda é o argumento do `append`. O que devolve `print`? E onde ficaria um `break`?

<details><summary>Ver solução</summary>

Os três primeiros resultados são `[4, 6]`, `[False, True, True]` e `SyntaxError`. Uma comparação à esquerda não filtra. Guarda a resposta de cada elemento. A última expressão mostra 1 e 2 e dá `[None, None]`, uma lista que ninguém quer.

```python
def limpar(linhas):
  """Devolve as linhas com texto, sem espaços nas pontas."""
  return [linha.strip() for linha in linhas if linha.strip()]


def posicoes(historico, alvo):
  """Devolve os números, a partir de 1, das linhas iguais ao alvo."""
  return [numero for numero, comando in enumerate(historico, start=1) if comando == alvo]
```

Com `if linha` falha `test_retira_espacos`. Uma linha só com espaços conta como verdadeira e deixa um texto vazio na lista.

Os comprimentos pedem uma compreensão, porque cada linha dá um valor da lista nova. Para mostrar comandos usa um ciclo. Queres o que aparece no ecrã e não uma lista. Para parar a meio também, porque uma compreensão vai sempre até ao fim. Se precisares de reler uma compreensão para a perceberes, escreve o ciclo.

</details>

</details>

## 7. Troca ciclos por funções do Python · 10 min

`sum`, `min` e `max` resumem uma lista. `any(lista)` diz se algum elemento é verdadeiro e `all(lista)` se o são todos. Recorda os ciclos da ficha 7 e o valor com que começavam.

| O que faz o ciclo | Função ou método | Com `[]` dá |
| --- | --- | --- |
| Soma os valores | | |
| Conta os valores iguais a 10 | | |
| Guarda o maior | | |
| Procura um elemento verdadeiro | | |
| Procura um elemento falso | | |

`zip` percorre duas listas ao mesmo tempo.

```python
for nome, nota in zip(["Eva", "Rui"], [15, 9]):
  print(nome, nota)
```

Num ficheiro novo, `pauta.py`, escreve e testa duas funções.

- `melhor(notas)` devolve a nota mais alta ou `None`, se não houver notas. Uma lista vazia conta como falsa, tal como um texto vazio.
- `aprovados(nomes, notas)` devolve os nomes com nota de 10 ou mais.

Nos testes, `is None` diz se um resultado é `None`.

Chama `aprovados` com três nomes e duas notas. O que acontece à terceira pessoa? ____________________

Com tamanhos diferentes, a função deve devolver `None`. Corrige-a e testa.

<details><summary>Consultar dica</summary>

Se um ciclo não der nenhuma volta, a resposta é o valor inicial da variável. Que valor inicial tinha o máximo? Em `aprovados`, a compreensão pode percorrer um `zip`.

<details><summary>Ver solução</summary>

As linhas são `sum`, que dá 0, `count(10)`, que dá 0, `max`, que dá `ValueError`, `any`, que dá `False`, e `all`, que dá `True`. A soma e a contagem começam em 0 e as bandeiras em `False` e `True`. Um máximo começa pelo primeiro valor, que não existe.

Usa estas funções sempre que respondam à pergunta. O ciclo continua a servir quando precisas de parar a meio, de mostrar alguma coisa ou de juntar várias respostas numa só passagem.

```python
def melhor(notas):
  """Devolve a nota mais alta ou None se não houver notas."""
  if not notas:
    return None
  return max(notas)


def aprovados(nomes, notas):
  """Devolve os nomes com 10 ou mais, ou None se faltarem dados."""
  if len(nomes) != len(notas):
    return None
  return [nome for nome, nota in zip(nomes, notas) if nota >= 10]
```

```python
from pauta import aprovados, melhor


def test_melhor():
  assert melhor([12, 17, 9]) == 17


def test_sem_notas():
  assert melhor([]) is None


def test_limite_da_aprovacao():
  assert aprovados(["Eva", "Rui", "Ana"], [15, 9, 10]) == ["Eva", "Ana"]


def test_sem_nomes():
  assert aprovados([], []) == []


def test_falta_uma_nota():
  assert aprovados(["Eva", "Rui", "Ana"], [15, 9]) is None


def test_falta_um_nome():
  assert aprovados(["Eva"], [15, 9]) is None
```

`zip` para na lista mais curta, sem aviso. A terceira pessoa desaparecia da pauta e ninguém sabia porquê. Se faltasse a nota do meio, ainda era pior. A última pessoa perdia a nota e a do meio ficava com a dela.

</details>

</details>

## 8. Lê uma tabela por linhas e colunas · 10 min

Uma lista pode conter listas. Numa tabela, cada linha é uma lista. `chuva[cidade][mes]` escolhe primeiro a linha e depois a coluna. Executa `clima.py` e cria esta tabela na consola.

```python
>>> chuva = [[80, 60, 40], [100, 90, 5]]
```

Quanto valem `len(chuva)` e `chuva[0][2]`? ____________

1. Em `clima.py`, `total_mes(chuva, mes)` devia somar a chuva de todas as cidades num mês. Os dois testes entregues passam. Experimenta-a com a tua tabela.

| mes | Esperado | Obtido |
| --- | --- | --- |
| 0 | | |
| 1 | | |
| 2 | | |

2. Junta a `test_clima.py` um teste que falhe e corrige a função. O que tinha de especial a tabela dos testes entregues? ____________________
3. Escreve `meses_secos(chuva, limite)`. Devolve os números dos meses, a partir de 1, em que **nenhuma** cidade chegou ao limite. Testa dois meses secos, uma cidade que chega mesmo ao limite e uma tabela vazia.

<details><summary>Consultar dica</summary>

Na soma, que índice muda em cada volta e que índice fica igual? Qual deles escolhe a cidade? Em `meses_secos`, quantas voltas dá o ciclo, tantas quantas as cidades ou os meses? Uma das funções do exercício 7 responde a «todas as cidades ficaram abaixo?».

<details><summary>Ver solução</summary>

Valem `2` e `40`. A função dá 140, 190 e `IndexError`. Devia dar 180, 150 e 45. `chuva[mes][cidade]` tem os índices trocados e soma valores de uma cidade em vez de um mês.

```python
def total_mes(chuva, mes):
  """Devolve a chuva de todas as cidades num mês."""
  total = 0
  for cidade in range(len(chuva)):
    total += chuva[cidade][mes]
  return total


def meses_secos(chuva, limite):
  """Devolve os meses, a partir de 1, em que nenhuma cidade chegou ao limite."""
  if not chuva:
    return []
  secos = []
  for mes in range(len(chuva[0])):
    if all([cidade[mes] < limite for cidade in chuva]):
      secos.append(mes + 1)
  return secos
```

```python
def test_mais_meses_do_que_cidades():
  assert total_mes([[80, 60, 40], [100, 90, 5]], 0) == 180
  assert total_mes([[80, 60, 40], [100, 90, 5]], 2) == 45


def test_dois_meses_secos():
  assert meses_secos([[10, 60, 40], [20, 5, 5]], 50) == [1, 3]


def test_chegar_ao_limite():
  assert meses_secos([[50, 49]], 50) == [2]


def test_sem_cidades():
  assert meses_secos([], 50) == []
```

A tabela entregue é quadrada e tem 30 nos dois cantos, `[0][1]` e `[1][0]`. Lida por linhas ou por colunas dá as mesmas somas. Outra tabela quadrada podia revelar valores errados, mas nunca o `IndexError`. Testa sempre com números diferentes de linhas e de colunas.

Sem o `if`, `chuva[0]` dá `IndexError` na tabela vazia. `not any([cidade[mes] >= limite for cidade in chuva])` diz o mesmo que o `all`, por uma das leis de De Morgan. Também podes escrever `total_mes` numa só linha, com `sum([cidade[mes] for cidade in chuva])`.

</details>

</details>

## 9. Prepara as encomendas de um armazém · 20 min

Um armazém encomenda peças quando o stock fica abaixo do mínimo. O programa lê uma linha por peça, com o nome, o stock e o mínimo, até receber `fim`.

```text
Peça? parafuso 120 200
Peça? porca 80 50
Peça? anilha  10   40
Peça? mola dez 20
Peça? fim
1. parafuso = 80
2. anilha = 30
Total = 110
Maior falta = parafuso
Linhas ignoradas = 1
```

- Cada encomenda repõe o mínimo. Uma peça com o stock igual ao mínimo não se encomenda.
- Só servem linhas com três partes, em que as duas últimas são inteiros não negativos. As outras são ignoradas e contadas.
- Se houver empate na maior falta, aparece a primeira peça.
- Sem encomendas, aparece `Nada a encomendar` em vez da lista, do total e da maior falta.

Escolhe os nomes dos ficheiros. Usa várias funções pequenas, com docstrings. Só o programa principal usa `input` e `print`. Decide primeiro como guardas uma peça e uma encomenda.

| Função e parâmetros | O que devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Alguém cortou as linhas com `split(" ")`. Que peça do exemplo desaparece? Que linha da saída o denuncia?

___

- [ ] Experimentei `fim` logo no início, uma linha vazia e linhas com duas e quatro partes.

<details><summary>Consultar dica</summary>

Guarda primeiro todas as linhas numa lista. Uma função transforma uma linha numa lista com o nome e dois números, ou devolve `[]` se a linha não servir. Outra percorre as linhas e constrói as encomendas, cada uma com um nome e uma quantidade. Para a maior falta, faz uma lista só com as quantidades. `max` e `index` tratam do resto, se houver encomendas.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `armazem.py`. As encomendas são uma lista de listas, uma por peça.

```python
def separar(linha):
  """Devolve [nome, stock, mínimo] ou [] se a linha não servir."""
  partes = linha.split()
  if len(partes) != 3:
    return []
  if not partes[1].isdigit() or not partes[2].isdigit():
    return []
  return [partes[0], int(partes[1]), int(partes[2])]


def encomendas(linhas):
  """Devolve [nome, quantidade] para cada peça abaixo do mínimo."""
  pedidos = []
  for linha in linhas:
    peca = separar(linha)
    if peca and peca[1] < peca[2]:
      pedidos.append([peca[0], peca[2] - peca[1]])
  return pedidos


def ignoradas(linhas):
  """Devolve quantas linhas não servem."""
  return len([linha for linha in linhas if not separar(linha)])


def total(pedidos):
  """Devolve a soma das quantidades."""
  return sum([pedido[1] for pedido in pedidos])


def maior_falta(pedidos):
  """Devolve o nome da peça com a maior quantidade. Precisa de um pedido."""
  quantidades = [pedido[1] for pedido in pedidos]
  posicao = quantidades.index(max(quantidades))
  return pedidos[posicao][0]


if __name__ == "__main__":
  linhas = []
  linha = input("Peça? ")
  while linha != "fim":
    linhas.append(linha)
    linha = input("Peça? ")
  pedidos = encomendas(linhas)
  if pedidos:
    for numero, pedido in enumerate(pedidos, start=1):
      print(f"{numero}. {pedido[0]} = {pedido[1]}")
    print(f"Total = {total(pedidos)}")
    print(f"Maior falta = {maior_falta(pedidos)}")
  else:
    print("Nada a encomendar")
  print(f"Linhas ignoradas = {ignoradas(linhas)}")
```

Estes são os testes, em `test_armazem.py`.

```python
from armazem import encomendas, ignoradas, maior_falta, separar, total


def test_espacos_a_mais():
  assert separar(" anilha  10   40 ") == ["anilha", 10, 40]


def test_partes_a_menos_e_a_mais():
  assert separar("mola 10") == []
  assert separar("mola 10 20 30") == []


def test_linha_vazia():
  assert separar("") == []


def test_numeros_invalidos():
  assert separar("mola dez 20") == []
  assert separar("mola 10 vinte") == []
  assert separar("mola 10 -20") == []


def test_so_abaixo_do_minimo():
  linhas = ["a 9 10", "b 10 10", "c 11 10"]
  assert encomendas(linhas) == [["a", 1]]


def test_linha_invalida_pelo_meio():
  assert encomendas(["a 0 5", "mola", "b 1 3"]) == [["a", 5], ["b", 2]]


def test_sem_linhas():
  assert encomendas([]) == []


def test_ignoradas():
  assert ignoradas(["a 1 2", "mola", ""]) == 2


def test_total():
  assert total([["a", 5], ["b", 2]]) == 7


def test_maior_no_fim():
  assert maior_falta([["a", 5], ["b", 20]]) == "b"


def test_empate():
  assert maior_falta([["a", 1], ["b", 5], ["c", 5]]) == "b"
```

`split(" ")` parte a linha da anilha em seis textos, alguns vazios. A linha é ignorada, a anilha desaparece e `Linhas ignoradas` passa a 2. Sem essa contagem, nada na saída avisava do erro.

Sem o `if pedidos`, `max` de uma lista vazia dá `ValueError` quando não há nada a encomendar.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Esquece o pior salto · 10 min

Numa prova contam todos os saltos menos o pior. Em `saltos.py`, escreve `sem_pior(saltos)`, que devolve uma lista nova sem o salto mais baixo e com os outros pela mesma ordem. Se esse valor se repetir, sai só o primeiro. Uma lista vazia dá uma lista vazia.

Não uses `remove`, que alterava a lista recebida. Experimenta fatias.

Alguém escreveu `[s for s in saltos if s != min(saltos)]`. Que teste mostra o erro?

___

<details><summary>Consultar dica</summary>

Descobre primeiro o valor mais baixo e depois a posição dele. A lista nova é o que está antes dessa posição mais o que está depois. O que dá `min` com uma lista vazia?

<details><summary>Ver solução</summary>

```python
def sem_pior(saltos):
  """Devolve uma lista nova sem a primeira ocorrência do menor salto."""
  if not saltos:
    return []
  pior = saltos.index(min(saltos))
  return saltos[:pior] + saltos[pior + 1:]
```

```python
from saltos import sem_pior


def test_pior_no_meio():
  assert sem_pior([7, 5, 8, 6]) == [7, 8, 6]


def test_pior_no_fim():
  assert sem_pior([7, 8, 5]) == [7, 8]


def test_pior_repetido():
  assert sem_pior([5, 7, 5]) == [7, 5]


def test_um_so_salto():
  assert sem_pior([7]) == []


def test_sem_saltos():
  assert sem_pior([]) == []


def test_lista_recebida_fica_igual():
  saltos = [7, 5]
  sem_pior(saltos)
  assert saltos == [7, 5]
```

A compreensão retira todas as ocorrências do menor valor. Com `[5, 7, 5]` devolve `[7]`. Os testes sem repetições passam.

</details>

</details>

### B. Troca as linhas com as colunas · 10 min

Em `tabela.py`, escreve `trocar(tabela)`, que devolve uma tabela nova em que cada coluna passa a linha. `[[1, 2, 3], [4, 5, 6]]` passa a `[[1, 4], [2, 5], [3, 6]]`. Todas as linhas têm o mesmo tamanho. Uma tabela vazia dá uma lista vazia.

Usa dois ciclos e `append`. Testa também que duas trocas seguidas dão a tabela inicial. Depois põe uma compreensão no lugar do ciclo de dentro. Que versão preferes ler?

Que erro escapa se só testares tabelas quadradas?

___

<details><summary>Consultar dica</summary>

A primeira linha nova tem o primeiro valor de cada linha antiga. O ciclo de fora percorre as linhas ou as colunas? Cria uma lista `[]` para cada linha nova, dentro do ciclo de fora.

<details><summary>Ver solução</summary>

```python
def trocar(tabela):
  """Devolve uma tabela nova em que cada coluna passa a linha."""
  if not tabela:
    return []
  nova = []
  for coluna in range(len(tabela[0])):
    linha_nova = []
    for linha in tabela:
      linha_nova.append(linha[coluna])
    nova.append(linha_nova)
  return nova
```

Com uma compreensão, o corpo do ciclo de fora é só `nova.append([linha[coluna] for linha in tabela])`.

```python
from tabela import trocar


def test_mais_colunas_do_que_linhas():
  assert trocar([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_uma_so_linha():
  assert trocar([[1, 2]]) == [[1], [2]]


def test_tabela_vazia():
  assert trocar([]) == []


def test_duas_trocas():
  tabela = [[1, 2, 3], [4, 5, 6]]
  assert trocar(trocar(tabela)) == tabela
```

Quem usar `len(tabela)` em vez de `len(tabela[0])` acerta em todas as tabelas quadradas, porque os dois tamanhos são iguais. `test_duas_trocas` não chega sozinho. Uma função que devolvesse a tabela sem a mudar também passava nele.

</details>

</details>

### C. Encontra os números primos · 15 min

Um número primo só é divisível por 1 e por si próprio. O 1 não é primo. O crivo de Eratóstenes encontra os primos sem fazer divisões. Escreve os números a partir de 2. O primeiro que não estiver riscado é primo. Risca os múltiplos seguintes desse número e repete.

Faz o crivo até 12 no papel.

| Primo | Múltiplos que riscas |
| --- | --- |
| 2 | |
| 3 | |
| 5 | |

Em `primos.py`, escreve `primos(n)`, que devolve a lista dos primos até `n`, inclusive. Usa uma lista com um `True` por número e muda para `False` os que riscares. `[True] * 3` dá `[True, True, True]`.

Num dos testes, compara o crivo com uma compreensão que use `all` e `%`. Testa também os limites 1 e 2.

O que devolve a função se riscares também o próprio primo?

___

<details><summary>Consultar dica</summary>

Se a posição `p` da lista representar o número `p`, quantos elementos precisa de ter para chegar a `n`? Os múltiplos de `p` são um `range` com passo. Em que número começa?

<details><summary>Ver solução</summary>

O 2 risca 4, 6, 8, 10 e 12. O 3 risca 6, 9 e 12, e o 5 só 10. Ficam 2, 3, 5, 7 e 11.

```python
def primos(n):
  """Devolve os números primos até n, inclusive."""
  por_riscar = [True] * (n + 1)
  for p in range(2, n + 1):
    if por_riscar[p]:
      for multiplo in range(2 * p, n + 1, p):
        por_riscar[multiplo] = False
  return [p for p in range(2, n + 1) if por_riscar[p]]
```

```python
from primos import primos


def test_sem_primos():
  assert primos(1) == []


def test_limite_primo():
  assert primos(2) == [2]


def test_limite_que_nao_e_primo():
  assert primos(12) == [2, 3, 5, 7, 11]


def test_igual_a_definicao():
  divisoes = [p for p in range(2, 201) if all([p % d != 0 for d in range(2, p)])]
  assert primos(200) == divisoes
```

Com `range(p, n + 1, p)`, cada primo risca-se a si próprio e a função devolve `[]`. O `if` só poupa trabalho. Sem ele, riscavas outra vez os múltiplos do 4 ou do 6, que já estavam riscados. As posições 0 e 1 existem na lista e nunca são usadas. Assim, a posição e o número coincidem.

Para o 2, `range(2, 2)` não dá nenhum divisor e `all([])` é `True`. É o que queremos, porque o 2 é primo.

</details>

</details>
