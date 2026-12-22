# 07 · Ciclos for e iteração sobre sequências

*Semana 04 · Aula A · 90 min*

Até agora, cada linha corria no máximo uma vez por chamada. Com um ciclo, o programa repete o trabalho para cada caráter ou para cada número. Os teus testes passam a incluir o caso em que não há nada para repetir.

Clica em **Começar**. Abre os ficheiros desta aula em `semana04/a`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Repete para cada caráter · 5 min

Um ciclo `for` executa o corpo uma vez por cada caráter de um texto. Em cada **volta**, a variável do ciclo recebe o caráter seguinte.

```python
for letra in "sol":
  print(letra)
```

Abre `letras.py` e prevê a saída completa.

___

1. Executa. Quantas voltas deu o ciclo? ____ Que valor ficou em `letra`? ____
2. Muda a palavra para `""`. Que erro aparece? ____________ Corrige a última linha para funcionar com qualquer texto, mesmo vazio.

<details><summary>Consultar dica</summary>

Quantas vezes corre o corpo se não houver caracteres? Nesse caso, que instrução daria um valor a `letra`? Na ficha 6, um índice fora do texto dava erro. E uma fatia?

<details><summary>Ver solução</summary>

O ciclo dá quatro voltas e o `e` aparece duas vezes, uma por cada volta em que surge.

```text
r 1
e 2
d 1
e 2
Última letra e
```

A variável do ciclo fica com o último valor. Com `""`, o corpo nunca corre, `letra` nunca recebe um valor e o último `print` dá `NameError`. A fatia do último caráter não dá erro num texto vazio.

```python
print("Última letra", palavra[-1:])
```

Também podias pôr o `print` dentro de `if palavra != "":`.

</details>

</details>

## 2. Conta os uns · 5 min

Um **contador** começa em 0 antes do ciclo e aumenta em algumas voltas. `total += 1` é uma forma curta de `total = total + 1`.

Em `bits.py`, `contar_uns(texto)` deve devolver quantos `"1"` há no texto.

1. Em `test_bits.py`, acrescenta um teste com um texto à tua escolha. Escreve a função e usa **Ctrl+T**. `test_erro_inicial` só passa depois do exercício 4.
2. Que método da ficha 6 dá a mesma resposta? ____________ Escreve um teste que compare os dois com `"1x01?"`.

<details><summary>Consultar dica</summary>

O contador só aumenta quando o caráter da volta é `"1"`, com aspas. Em que linha acaba o ciclo? O `return` só pode correr depois dela.

<details><summary>Ver solução</summary>

```python
def contar_uns(texto):
  """Devolve quantos "1" há no texto."""
  total = 0
  for c in texto:
    if c == "1":
      total += 1
  return total
```

```python
def test_sem_uns():
  assert contar_uns("0x0") == 0


def test_igual_ao_metodo():
  assert contar_uns("1x01?") == "1x01?".count("1")
```

`count` percorre o texto por ti. Usa o método quando existir. O ciclo serve para as perguntas a que nenhum método responde.

</details>

</details>

## 3. Escolhe um intervalo de números · 5 min

`range` dá números inteiros a um ciclo. O fim nunca entra. `range(4)` dá 0, 1, 2 e 3. `range(2, 4)` dá 2 e 3. Um terceiro número, o passo, pode ser negativo.

Executa `intervalos.py` com **Ctrl+R** e usa `mostrar` na consola.

| Chamada | Previsão | Saída |
| --- | --- | --- |
| `mostrar(range(3, 8, 2))` | | |
| `mostrar(range(5, 1))` | | |
| `mostrar(range(10, 0, -4))` | | |

Que intervalo conta de 5 até 0, inclusive? ____________

Acrescenta `n = n + 2` no fim do corpo. O que muda? ____________

<details><summary>Consultar dica</summary>

Para que o 0 apareça numa contagem decrescente, qual tem de ser o fim? Na última pergunta, lembra-te de quem dá o valor a `n` no início de cada volta.

<details><summary>Ver solução</summary>

A primeira chamada mostra 3, 5 e 7. A segunda não mostra nada, porque o início já passou o fim e o ciclo não dá nenhuma volta. A terceira mostra 10, 6 e 2.

```python
>>> mostrar(range(5, -1, -1))
```

Com fim 0, a contagem parava em 1.

`n = n + 2` não muda nada. No início de cada volta, o `for` dá a `n` o número seguinte do intervalo e apaga o valor que lá puseste. Para saltar números, usa o passo.

</details>

</details>

## 4. Encontra o primeiro erro · 10 min

Para saber a posição de um caráter, percorre os índices com `for i in range(len(texto)):`. O caráter da volta é `texto[i]`. `break` termina logo o ciclo.

`primeiro_erro(texto)` devolve a posição do primeiro caráter que não é `"0"` nem `"1"`. Se não houver nenhum, devolve -1. Nenhum método de texto responde sozinho a esta pergunta.

1. Preenche a tabela para `"01x1?"`. Usa um traço nas voltas que o `break` impede.

| i | texto[i] | posicao no fim da volta |
| --- | --- | --- |
| 0 | | |
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |

2. Completa a função em `bits.py` e testa. Com esse ficheiro aberto, segue-a com **Alt+R** e **Alt+→** e compara a tabela com o painel **Variáveis**.
3. Troca o intervalo por `range(len(texto) - 1)`. Os testes passam? ____ Escreve um que falhe e repõe o intervalo.
4. Troca a linha do ciclo por `for i in texto:`. Que erro aparece? ____________ Repõe a linha.

Sem o `break`, que posição devolveria a função para `"01x1?"`? ____ Junta este caso aos testes.

<details><summary>Consultar dica</summary>

`posicao` só muda quando aparece um caráter errado. Na ficha 6 usaste `in` para saber se um texto contém outro. No passo 3, que posição ficou por visitar?

<details><summary>Ver solução</summary>

```python
def primeiro_erro(texto):
  """Devolve a posição do primeiro caráter que não é "0" nem "1", ou -1."""
  posicao = -1
  for i in range(len(texto)):
    if texto[i] not in "01":
      posicao = i
      break
  return posicao
```

Nas três primeiras voltas, os caracteres são `0`, `1` e `x` e `posicao` vale -1, -1 e 2. As outras duas não chegam a acontecer. A condição `texto[i] != "0" or texto[i] != "1"` seria sempre verdadeira, porque nenhum caráter é igual aos dois.

Sem o `break`, o `?` também mudava `posicao` e a função devolvia 4, a posição do último erro. Só um texto com dois erros o revela.

```python
def test_dois_erros():
  assert primeiro_erro("01x1?") == 2
```

`range(len(texto) - 1)` esquece a última posição e os três testes entregues passam. Este falha.

```python
def test_erro_final():
  assert primeiro_erro("01x") == 2
```

No passo 4 aparece `TypeError`. Agora `i` é o caráter `"0"` e não a posição 0. A dica do tpy sugere `int`, mas `int("0")` daria o valor do caráter e não o lugar onde ele está.

</details>

</details>

## 5. Encontra quatro erros numa multiplicação · 10 min

Um **acumulador** junta os valores de todas as voltas, por exemplo com uma soma ou um produto. Uma playlist com n canções tem 1 × 2 × … × n ordens possíveis. Com 4 canções são 24.

As quatro funções de `playlist.py` estão erradas. Prevê o que devolvem e só depois executa.

| Função | n = 1 | n = 4 | Causa do erro |
| --- | --- | --- | --- |
| a | | | |
| b | | | |
| c | | | |
| d | | | |

1. Quantas passariam se só testasses n = 1? ____ Qual é o menor n que apanha as quatro? ____
2. No mesmo ficheiro, escreve `ordens(n)` sem estes erros. Em `test_playlist.py`, testa 0, 1 e 4 canções. Uma playlist vazia tem uma só ordem.

Com 0 canções, o corpo nunca corre. Por que razão está certa a resposta da tua função?

___

<details><summary>Consultar dica</summary>

Segue `total` volta a volta. Que valor tem antes da primeira multiplicação? Que números recebe `k`? Quantas vezes corre cada linha indentada dentro do ciclo?

<details><summary>Ver solução</summary>

O programa mostra estas linhas. O esperado seria 1 e 24.

```text
a 0 0
b 1 6
c 1 4
d 1 1
```

A versão a começa em 0 e qualquer produto por 0 dá 0. Na b, `range(1, n)` não chega a n. A c recomeça em 1 em cada volta e só conta a última. Na d, o `return` está dentro do ciclo e a função acaba na primeira volta.

Com n = 1 passam três. Com n = 2, a c ainda acerta. O menor n que apanha as quatro é 3.

```python
def ordens(n):
  """Devolve o número de ordens possíveis de n canções."""
  total = 1
  for k in range(1, n + 1):
    total = total * k
  return total
```

```python
from playlist import ordens


def test_playlist_vazia():
  assert ordens(0) == 1


def test_uma_cancao():
  assert ordens(1) == 1


def test_quatro_cancoes():
  assert ordens(4) == 24
```

Com 0 canções, a função devolve o valor inicial do acumulador. Um produto começa em 1 e uma soma começa em 0, porque esses valores não alteram a primeira conta. Este produto chama-se fatorial e existe em `math.factorial`.

</details>

</details>

## 6. Procura até ao fim antes de dizer que não · 10 min

Um `return` dentro de um ciclo termina a função e, com ela, o ciclo. Em `acesso.py`, `tem_algarismo` deve dizer se uma palavra-passe contém pelo menos um algarismo.

| Chamada | Devia dar | Previsão | Resultado |
| --- | --- | --- | --- |
| `tem_algarismo("7vidas")` | | | |
| `tem_algarismo("vidas")` | | | |
| `tem_algarismo("vidas7")` | | | |
| `tem_algarismo("")` | | | |

1. Cria `test_acesso.py` com um teste que falhe. Corrige a função. Quando podes ter a certeza de que a resposta é `False`? ____________________
2. Uma **bandeira** é uma variável `bool` que regista se o ciclo já encontrou o que procura. Escreve `forte(palavra)`, que exige pelo menos um algarismo e um símbolo. Um símbolo não é letra nem algarismo. Usa um só ciclo e duas bandeiras.

Alguém escreveu `algarismo = c.isdigit()` no corpo do ciclo, sem `if`. Que palavra-passe forte seria recusada? ____________

<details><summary>Consultar dica</summary>

O primeiro caráter chega para dizer que sim. Chega para dizer que não? Em `forte`, as bandeiras começam em `False`. Uma bandeira que já passou a `True` pode voltar a `False`? Recorda também `isalnum`.

<details><summary>Ver solução</summary>

A função inicial dá `True`, `False` e `False`. Devia dar `True` a `"vidas7"`, mas decide logo no `v`. Com `""`, a consola não mostra nada, porque o ciclo não dá voltas e a função devolve `None`. A resposta só pode ser `False` depois de o ciclo ver todos os caracteres.

```python
def tem_algarismo(palavra):
  """Diz se a palavra-passe contém pelo menos um algarismo."""
  for c in palavra:
    if c.isdigit():
      return True
  return False


def forte(palavra):
  """Diz se a palavra-passe tem um algarismo e um símbolo."""
  algarismo = False
  simbolo = False
  for c in palavra:
    if c.isdigit():
      algarismo = True
    if not c.isalnum():
      simbolo = True
  return algarismo and simbolo
```

```python
from acesso import forte, tem_algarismo


def test_algarismo_no_fim():
  assert tem_algarismo("vidas7")


def test_vazia():
  assert not tem_algarismo("")


def test_algarismo_antes_do_simbolo():
  assert forte("7vidas!")


def test_simbolo_antes_do_algarismo():
  assert forte("!vidas7")


def test_sem_simbolo():
  assert not forte("vidas7")


def test_sem_algarismo():
  assert not forte("vidas!")
```

O teste do texto vazio passava na versão inicial, porque `None` conta como falso. O erro só aparece com `"vidas7"`.

Sem o `if`, cada volta apaga a resposta da anterior e só conta o último caráter. `"7vidas!"` seria recusada e `"!vidas7"` aceite.

</details>

</details>

## 7. Corrige um teclado que repete teclas · 10 min

Para construir um texto, começa com `""` e junta um bocado em cada volta. `continue` passa já à volta seguinte, sem executar o resto do corpo.

```python
limpo = ""
for c in "a-b-c":
  if c == "-":
    continue
  limpo += c
```

O ciclo pode percorrer os caracteres (`for c in texto`) ou as posições (`for i in range(len(texto))`). Qual escolhes?

| Tarefa | Caracteres ou posições? | Razão |
| --- | --- | --- |
| Trocar cada algarismo por `#` | | |
| Saber se há dois caracteres iguais seguidos | | |

Num ficheiro novo, `teclado.py`, escreve `limpar(texto)`, que reduz a um só cada sequência de caracteres iguais. `"bomm  diaaa"` passa a `"bom dia"`. Usa `continue`.

Em `test_teclado.py`, inclui o texto vazio, um só caráter e um texto que comece e acabe com a mesma letra.

Alguém comparou sempre `texto[i]` com `texto[i - 1]`. O exemplo dá certo. Em que textos falha e porquê?

___

<details><summary>Consultar dica</summary>

Precisas do vizinho do caráter atual? Então precisas da posição. O primeiro caráter não tem ninguém antes dele. Na primeira volta, que índice é `i - 1` e que caráter está lá?

<details><summary>Ver solução</summary>

Para trocar algarismos basta ver cada caráter. Para comparar vizinhos, as posições dão acesso a `texto[i - 1]`.

```python
def limpar(texto):
  """Reduz a um só cada sequência de caracteres iguais."""
  limpo = ""
  for i in range(len(texto)):
    if i > 0 and texto[i] == texto[i - 1]:
      continue
    limpo += texto[i]
  return limpo
```

```python
from teclado import limpar


def test_varias_repeticoes():
  assert limpar("bomm  diaaa") == "bom dia"


def test_vazio():
  assert limpar("") == ""


def test_um_so_carater():
  assert limpar("a") == "a"


def test_repeticao_no_inicio():
  assert limpar("oola") == "ola"


def test_primeiro_igual_ao_ultimo():
  assert limpar("radar") == "radar"
```

Sem `i > 0`, a primeira volta compara `texto[0]` com `texto[-1]`, que é o último caráter. `"radar"` perde o primeiro `r` e `"a"` fica vazio. Falha sempre que o primeiro e o último caracteres são iguais.

</details>

</details>

## 8. Procura o maior lucro · 5 min

Uma loja vende `20 - preco` jogos por dia a `preco` euros. Em `loja.py`, `melhor_lucro(despesas)` experimenta os preços de 1 a 19 euros e devolve o maior lucro. Os três testes de `test_loja.py` passam.

1. Encontra um valor das despesas com um resultado errado.

Despesas ____   Esperado ____   Obtido ____

2. Junta o teste, vê-o falhar e corrige a função.

Com que valor deve começar um máximo? ____________________

<details><summary>Consultar dica</summary>

Sem despesas, o maior lucro é 100. O que acontece ao lucro de todos os preços quando as despesas passam desse valor? Algum deles consegue ser maior do que 0?

<details><summary>Ver solução</summary>

Com despesas de 130 euros, o melhor resultado é um prejuízo de 30, ou seja, -30. A função devolve 0, um lucro que nenhum preço dá. Falha com todas as despesas acima de 100.

```python
def melhor_lucro(despesas):
  """Devolve o maior lucro com preços de 1 a 19 euros."""
  maior = lucro(1, despesas)
  for preco in range(2, 20):
    if lucro(preco, despesas) > maior:
      maior = lucro(preco, despesas)
  return maior
```

```python
def test_so_prejuizo():
  assert melhor_lucro(130) == -30
```

Um máximo começa com o primeiro valor observado. Começar em 0 só funciona quando algum valor chega a 0.

</details>

</details>

## 9. Compara todos os pares · 10 min

O corpo de um ciclo pode conter outro ciclo. Em cada volta do ciclo de fora, o de dentro corre do princípio ao fim.

Um código de convite não pode ter caracteres repetidos. `repetidos.py` compara todos os pares de posições e devia mostrar só o primeiro par igual.

1. Quantas linhas prevês para `"ABCAB"`? ____ Executa. De que ciclo sai o `break`? ____________
2. No mesmo ficheiro, escreve `repetido(codigo)`, que devolve o caráter repetido mais à esquerda ou `""` se não houver nenhum. Usa os dois ciclos. Testa em `test_repetidos.py`.
3. No programa principal, usa códigos sem repetições. Prevê quantas vezes corre o `if` e confirma com **Contar**.

| Caracteres do código | Previsão | Contar |
| --- | --- | --- |
| 4 | | |
| 8 | | |

O que mostraria o programa se `j` começasse em 0?

___

<details><summary>Consultar dica</summary>

Num código de 4 caracteres, com quantos se compara o primeiro? E o segundo? Que instrução do exercício 6 termina um ciclo e tudo o que está à volta dele dentro da função?

<details><summary>Ver solução</summary>

Aparecem duas linhas, com as posições 0 e 3 e depois 1 e 4. O `break` só sai do ciclo de dentro. O de fora continua com o `B`. Numa função, `return` sai dos dois.

```python
def repetido(codigo):
  """Devolve o caráter repetido mais à esquerda ou "" se não houver."""
  for i in range(len(codigo)):
    for j in range(i + 1, len(codigo)):
      if codigo[i] == codigo[j]:
        return codigo[i]
  return ""
```

```python
from repetidos import repetido


def test_dois_repetidos():
  assert repetido("ABCAB") == "A"


def test_repetido_a_volta():
  assert repetido("ABCBA") == "A"


def test_repetido_no_fim():
  assert repetido("ABCC") == "C"


def test_sem_repetidos():
  assert repetido("ABCD") == ""


def test_vazio():
  assert repetido("") == ""
```

Com 4 caracteres, o `if` corre 3 + 2 + 1 vezes, ou seja, 6. Com 8 corre 28. O dobro dos caracteres dá mais do quádruplo das comparações.

Se `j` começasse em 0, cada posição acabava por ser comparada consigo própria. O programa anunciava pares iguais em qualquer código, por exemplo 0 e 0.

Também podias usar um só ciclo e perguntar se `codigo.count(c) > 1`. O segundo ciclo continua lá, dentro do método.

</details>

</details>

## 10. Recupera um código de barras · 20 min

O código de barras de um produto tem 13 algarismos. Para detetar erros de leitura, faz-se uma soma em que o primeiro algarismo conta uma vez, o segundo três vezes, o terceiro uma vez, o quarto três vezes e assim por diante, até ao último. O código só é válido se a soma for múltipla de 10.

O programa lê um código, com ou sem espaços. Se um dos algarismos estiver ilegível, escreve-se `?` no lugar dele e o programa descobre qual é. Só um serve.

```text
Código? 2 001234 567893
Código válido
```

```text
Código? 2 001234 5?7893
Código completo = 2001234567893
```

Em todos os outros casos aparece `Código inválido`.

Escolhe os nomes dos ficheiros. Usa pelo menos três funções pequenas, com docstrings, e protege o programa principal. Antes de programar, inventa códigos fáceis de somar à mão.

| Código | Soma | Resultado esperado | Erro que o teste revela |
| --- | --- | --- | --- |
| | | | |
| | | | |
| | | | |

Escreve os testes de cada função antes da função. Inclui um código com 12 algarismos e um `?` em cada ponta.

Se o primeiro algarismo contar três vezes, o segundo uma e assim por diante, o exemplo continua válido. Que código revela esta troca? E por que razão não servem treze zeros?

___

- [ ] Experimentei uma resposta vazia, letras e dois `?`. O programa nunca terminou com um erro.

<details><summary>Consultar dica</summary>

O primeiro algarismo tem índice 0. O que têm em comum os índices dos que contam três vezes? Para descobrir o algarismo ilegível, não precisas de uma fórmula. Só há dez possibilidades e já tens uma função que diz se um código é válido.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `barras.py`.

```python
def soma(codigo):
  """Soma os algarismos. O segundo, o quarto, o sexto... contam três vezes."""
  total = 0
  for i in range(len(codigo)):
    if i % 2 == 0:
      total += int(codigo[i])
    else:
      total += 3 * int(codigo[i])
  return total


def valido(codigo):
  """Diz se o código tem 13 algarismos e uma soma múltipla de 10."""
  return len(codigo) == 13 and codigo.isdigit() and soma(codigo) % 10 == 0


def completar(codigo):
  """Devolve o código sem o "?" ou "" se não for possível."""
  if codigo.count("?") != 1:
    return ""
  for algarismo in range(10):
    tentativa = codigo.replace("?", str(algarismo))
    if valido(tentativa):
      return tentativa
  return ""


if __name__ == "__main__":
  codigo = input("Código? ").replace(" ", "")
  completo = completar(codigo)
  if valido(codigo):
    print("Código válido")
  elif completo != "":
    print(f"Código completo = {completo}")
  else:
    print("Código inválido")
```

Estes são os testes, em `test_barras.py`.

```python
from barras import completar, soma, valido


def test_soma_vazia():
  assert soma("") == 0


def test_primeiro_conta_uma_vez():
  assert soma("2000000000000") == 2


def test_segundo_conta_tres_vezes():
  assert soma("0100000000000") == 3


def test_ultimo_conta_uma_vez():
  assert soma("0000000000005") == 5


def test_valido():
  assert valido("2100000000005")


def test_algarismo_errado():
  assert not valido("2100000000006")


def test_doze_algarismos():
  assert not valido("210000000005")


def test_letras():
  assert not valido("21000000000a5")


def test_completar_no_meio():
  assert completar("20012345?7893") == "2001234567893"


def test_completar_com_zero():
  assert completar("2?01234567893") == "2001234567893"


def test_completar_com_nove():
  assert completar("20012345678?3") == "2001234567893"


def test_completar_no_inicio():
  assert completar("?100000000005") == "2100000000005"


def test_completar_no_fim():
  assert completar("210000000000?") == "2100000000005"


def test_dois_ilegiveis():
  assert completar("2?0000000000?") == ""


def test_completar_curto():
  assert completar("21000000000?") == ""
```

`"2100000000005"` soma 2 + 3 + 5, que dá 10. Com os fatores trocados somaria 6 + 1 + 15, que dá 22, e seria recusado. No exemplo do enunciado, a soma dá 100 das duas maneiras, por acaso. Treze zeros somam 0 com quaisquer fatores.

Um ciclo com `range(1, 10)` ou `range(9)` recupera quase todos os códigos. Só falha quando falta um 0 ou um 9, e por isso há um teste para cada um.

Se `valido` calculasse a soma antes de verificar os algarismos, uma letra provocava `ValueError`. O `and` para na primeira condição falsa e evita-o.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Desenha um tabuleiro · 10 min

Escreve `tabuleiro(linhas, colunas)`, que devolve um texto com `#` e `.` alternados. Cada linha acaba em `\n`. Para 3 linhas e 4 colunas, `print` mostra este desenho.

```text
#.#.
.#.#
#.#.
```

Testa também um tabuleiro com uma só casa e outro com 0 linhas. Num tabuleiro de 8 por 8, quantas vezes corre o corpo do ciclo de dentro? ____ Confirma com **Contar**.

Se construíres cada linha num texto à parte, onde deves escrever `linha = ""`? O que acontece se ficar antes dos dois ciclos?

___

<details><summary>Consultar dica</summary>

Numera as linhas e as colunas a partir de 0. Soma os dois números de cada casa. O que têm em comum as casas com `#`?

<details><summary>Ver solução</summary>

```python
def tabuleiro(linhas, colunas):
  """Devolve um tabuleiro com # e . alternados."""
  desenho = ""
  for i in range(linhas):
    linha = ""
    for j in range(colunas):
      if (i + j) % 2 == 0:
        linha += "#"
      else:
        linha += "."
    desenho += linha + "\n"
  return desenho


if __name__ == "__main__":
  print(tabuleiro(8, 8))
```

Estes são os testes, com o módulo guardado em `desenho.py`.

```python
from desenho import tabuleiro


def test_duas_linhas():
  assert tabuleiro(2, 3) == "#.#\n.#.\n"


def test_uma_casa():
  assert tabuleiro(1, 1) == "#\n"


def test_sem_linhas():
  assert tabuleiro(0, 4) == ""
```

O `if` corre 8 × 8 vezes, ou seja, 64. `linha = ""` fica dentro do ciclo de fora, para cada linha começar vazia. Antes dos dois ciclos, cada linha incluiria todas as anteriores. O teste com uma só casa não revelava esse erro.

</details>

</details>

### B. Comprime uma linha de píxeis · 15 min

Uma linha de uma imagem a preto e branco é um texto com `p` e `b`. Para poupar espaço, guarda-se o número de píxeis iguais seguidos e a cor. `"ppppbbp"` passa a `"4p2b1p"`.

Escreve `comprimir(linha)` e os testes. Inclui uma linha vazia, uma só cor e uma sequência com mais de nove píxeis.

Muitas versões perdem sempre a mesma sequência. Qual é e porquê? Que linhas ficam maiores depois de comprimidas?

___

<details><summary>Consultar dica</summary>

Usa um contador que recomeça quando a sequência acaba. Uma sequência acaba quando o píxel seguinte é diferente ou quando já não há píxel seguinte.

<details><summary>Ver solução</summary>

```python
def comprimir(linha):
  """Devolve a linha com o tamanho e a cor de cada sequência."""
  resultado = ""
  iguais = 0
  for i in range(len(linha)):
    iguais += 1
    if i == len(linha) - 1 or linha[i] != linha[i + 1]:
      resultado += str(iguais) + linha[i]
      iguais = 0
  return resultado
```

Estes são os testes, com o módulo guardado em `imagem.py`.

```python
from imagem import comprimir


def test_varias_sequencias():
  assert comprimir("ppppbbp") == "4p2b1p"


def test_vazia():
  assert comprimir("") == ""


def test_uma_so_cor():
  assert comprimir("bbb") == "3b"


def test_mais_de_nove():
  assert comprimir("pppppppppppp") == "12p"
```

Quem só escreve a sequência quando a cor muda perde a última, porque depois dela a cor já não muda. Na última posição, o `or` nem chega a ler `linha[i + 1]`, que daria `IndexError`.

`"pbpb"` passa a `"1p1b1p1b"`, o dobro do tamanho. A compressão só compensa quando há sequências longas.

</details>

</details>

### C. Procura erros que o código não deteta · 10 min

Quem copia um código à mão troca às vezes dois algarismos vizinhos. O código de barras do exercício 10 deteta quase todas essas trocas.

Num ficheiro novo, importa a tua função que valida um código. Escreve `trocas_escondidas(codigo)`, que troca cada algarismo com o seguinte, um par de cada vez, e devolve quantas trocas dão um código **diferente** e ainda válido.

Calcula o resultado para `"2051600000004"`. ____ Que diferença há entre os dois algarismos nessas trocas? ____ Porquê?

___

<details><summary>Consultar dica</summary>

Com fatias, junta o que está antes do par, os dois algarismos trocados e o que está depois. O último algarismo não tem seguinte. Quanto muda a soma se trocares 0 e 5?

<details><summary>Ver solução</summary>

```python
from barras import valido


def trocas_escondidas(codigo):
  """Conta as trocas de vizinhos que dão outro código válido."""
  total = 0
  for i in range(len(codigo) - 1):
    trocado = codigo[:i] + codigo[i + 1] + codigo[i] + codigo[i + 2:]
    if trocado != codigo and valido(trocado):
      total += 1
  return total
```

Estes são os testes, com o módulo guardado em `trocas_barras.py`.

```python
from trocas_barras import trocas_escondidas


def test_duas_trocas_escondidas():
  assert trocas_escondidas("2051600000004") == 2


def test_ultimo_par():
  assert trocas_escondidas("2100000000005") == 1


def test_todas_detetadas():
  assert trocas_escondidas("2001234567893") == 0
```

Aqui `range(len(codigo) - 1)` está certo, porque cada volta usa também a posição seguinte.

As duas trocas são 0 com 5 e 1 com 6. A diferença é 5. Numa troca, um dos algarismos passa a contar mais duas vezes e o outro menos duas. A soma muda o dobro da diferença, que é 10, e continua múltipla de 10.

</details>

</details>
