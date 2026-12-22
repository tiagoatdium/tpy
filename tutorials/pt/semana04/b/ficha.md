# 08 · Ciclos while e conversão para binário

*Semana 04 · Aula B · 90 min*

O `for` da ficha 7 percorre um texto ou um intervalo e acaba sempre. Hoje vais escrever ciclos que só param quando uma condição muda. Com eles vais converter números, validar respostas e jogar contra o computador. Em troca, tens de garantir que acabam.

Clica em **Começar**. Abre os ficheiros desta aula em `semana04/b`. Faz sempre a previsão antes de executar. Alguns programas desta ficha nunca terminam, de propósito. O enunciado avisa-te antes de os executares.

Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**. Assim, um teste que não acaba não prende os dos outros exercícios.

## 1. Conta as voltas · 5 min

`while` repete o corpo enquanto a condição for verdadeira. O Python testa a condição **antes** de cada volta.

```python
while n > 2:
  n = n // 3
  print(n)
```

Abre `voltas.py`. Prevê cada linha da tabela, muda o valor inicial e confirma com **Contar**.

| n inicial | O que aparece | Voltas | Testes da condição |
| --- | --- | --- | --- |
| 60 | | | |
| 9 | | | |
| 2 | | | |

Qual é o menor valor inicial que dá quatro voltas? ____

<details><summary>Consultar dica</summary>

A linha do `while` mostra, na margem, quantas vezes foi testada a condição. O último teste também conta. Para as quatro voltas, começa pelo fim. Que números dão 3 quando os divides por 3 com `//`?

<details><summary>Ver solução</summary>

Com 60 aparecem 20, 6 e 2, em 3 voltas e 4 testes. Com 9 aparecem 3 e 1, em 2 voltas e 3 testes. Com 2 não aparece nada. A condição é falsa logo no primeiro teste e o corpo nunca corre.

Há sempre mais um teste do que voltas, porque é o teste falso que termina o ciclo. O menor valor com quatro voltas é 81, que passa por 27, 9, 3 e 1.

</details>

</details>

## 2. Interrompe um ciclo que não acaba · 5 min

`descarga.py` simula a descarga de 100 MB, com 30 MB em cada segundo. **Nunca termina e não mostra nada.**

1. Quantos segundos devia mostrar? ____ Executa e clica em **Parar**. Que erro aparece? ____________
2. As variáveis continuam na consola. Quanto vale `falta`? ____ Corrige o programa.
3. Prevê o que acontece se trocares `>` por `!=`. Experimenta e repõe.

Para um ciclo acabar, cada volta tem de aproximar a condição de ser falsa. Por que razão isso falha com `!=`?

___

<details><summary>Consultar dica</summary>

Procura no programa a única linha que muda `falta`. Pertence ao corpo do ciclo? No passo 3, escreve no papel todos os valores de `falta`.

<details><summary>Ver solução</summary>

Aparece `KeyboardInterrupt`, o erro de um programa interrompido. `falta` ainda vale 100, porque a linha que a diminui está fora do ciclo.

```python
falta = 100
segundos = 0
while falta > 0:
  segundos += 1
  falta = falta - 30
print("Segundos", segundos)
```

O programa mostra 4 segundos. `falta` passa por 70, 40, 10 e -20. Com `!=`, salta de 10 para -20 sem passar por 0 e depois afasta-se cada vez mais. Com um ficheiro de 90 MB o erro não aparecia.

</details>

</details>

## 3. Escolhe entre for e while · 10 min

Usa `for` quando já sabes o que vais percorrer. Usa `while` quando só durante o ciclo descobres se precisas de outra volta.

| Tarefa | for ou while | Razão |
| --- | --- | --- |
| Repetir uma pergunta até a resposta servir | | |
| Procurar o primeiro algarismo de uma frase | | |
| Poupar 1 €, 2 €, 3 €... até ter pelo menos 100 € | | |
| Somar os múltiplos de 7 até 700 | | |

Um `for` com `range` também se escreve com `while`. Tens de criar a variável, testar o limite e mudá-la em cada volta. `n -= 2` é a forma curta de `n = n - 2`.

1. Em `test_ciclos.py`, testa as duas funções de `ciclos.py` **antes** de as alterares. Inclui uma contagem que acabe em 0, outra que salte de 1 para -1 e um texto vazio.
2. Reescreve `contagem` com `while` e `espacos` com `for`. Os testes têm de passar sem alterações.
3. Na tua `contagem`, passa a linha que muda `n` para o início do corpo. Em `contagem(10, 3)`, que número desaparece e qual aparece a mais? ____________ Repõe a linha.

<details><summary>Consultar dica</summary>

Para que valores de `n` deve o corpo de `contagem` correr? O 0 está incluído? Em `espacos`, o índice só serve para chegar ao caráter. O `for` dá-te o caráter diretamente.

<details><summary>Ver solução</summary>

A pergunta e a poupança pedem `while`, porque não sabes quantas voltas são. A procura e os múltiplos pedem `for`, porque a frase e o intervalo já estão definidos. A procura pode acabar mais cedo, com `break` ou `return`.

```python
def contagem(inicio, passo):
  """Devolve a contagem decrescente até 0, com um espaço depois de cada número."""
  texto = ""
  n = inicio
  while n >= 0:
    texto += str(n) + " "
    n = n - passo
  return texto


def espacos(frase):
  """Devolve quantos espaços tem a frase."""
  total = 0
  for c in frase:
    if c == " ":
      total += 1
  return total
```

```python
from ciclos import contagem, espacos


def test_contagem_acaba_em_zero():
  assert contagem(6, 3) == "6 3 0 "


def test_contagem_salta_o_zero():
  assert contagem(5, 2) == "5 3 1 "


def test_espacos():
  assert espacos(" a b ") == 3


def test_sem_texto():
  assert espacos("") == 0
```

Com `n > 0` na condição, só falha a contagem que acaba em 0. Com `n >= -1`, só falha a que salta de 1 para -1. No passo 3 obténs `"7 4 1 -2 "`. O 10 é alterado antes de ser usado e o -2 já não volta a passar pela condição antes de entrar no texto.

</details>

</details>

## 4. Escreve um número em binário · 15 min

Em **binário** só há dois algarismos, 0 e 1, os **bits**. Cada posição vale o dobro da posição à sua direita. `110` é 1 × 4 + 1 × 2 + 0 × 1, ou seja, 6.

Quando divides um número por 2, o resto é o último bit. Os outros bits estão no quociente. Segue o número 13 à mão até o quociente ser 0.

| n | n // 2 | n % 2 | Texto no fim da volta |
| --- | --- | --- | --- |
| 13 | | | |
| | | | |
| | | | |
| | | | |

1. Completa `binario(n)` em `binario.py`. Compara cada volta com a tabela, com **Alt+R** e **Alt+→**.
2. Junta cada bit do lado errado do texto e corre `test_binario.py`. O que descobres? ____________ Escreve um teste que revele a troca. Repõe a linha.
3. Que texto devolve a função para 0? ____ Junta um teste e corrige.
4. Um ciclo dentro de um teste verifica muitos valores.

```python
def test_dobro_par():
  for n in range(50):
    assert dobro(n) % 2 == 0
```

`bin(6)` devolve `'0b110'`. Compara assim a tua função com `bin`, para os números de 0 a 1000.

O que muda em cada volta e por que razão o ciclo acaba, qualquer que seja o número?

___

<details><summary>Consultar dica</summary>

O quociente de uma linha é o número da linha seguinte. O primeiro bit que encontras fica na ponta direita. O que deve ficar à esquerda do `+`, o bit ou o texto? No passo 2, lê os valores esperados dos três testes de trás para a frente.

<details><summary>Ver solução</summary>

Estes são os valores das quatro voltas.

```text
13  6  1  1
6   3  0  01
3   1  1  101
1   0  1  1101
```

```python
def binario(n):
  """Devolve o texto binário de um inteiro não negativo, sem prefixo."""
  if n == 0:
    return "0"
  texto = ""
  while n > 0:
    texto = str(n % 2) + texto
    n = n // 2
  return texto
```

```python
def test_ordem():
  assert binario(6) == "110"


def test_zero():
  assert binario(0) == "0"


def test_igual_a_bin():
  for n in range(1001):
    assert binario(n) == bin(n)[2:]
```

Com `texto + str(n % 2)`, os três testes entregues passam, porque `1`, `101` e `111` são iguais nos dois sentidos. O 6 daria `"011"`. Sem o `if`, o ciclo não dá voltas para 0 e a função devolve um texto vazio.

Em cada volta, `n` passa para metade, arredondada para baixo. Um inteiro positivo fica sempre mais pequeno e nunca passa abaixo de 0. Por isso, chega a 0.

</details>

</details>

## 5. Muda de base · 10 min

A base 16, ou **hexadecimal**, tem 16 algarismos, `0123456789abcdef`. O `a` vale 10 e o `f` vale 15. `1a` é 1 × 16 + 10, ou seja, 26.

Num ficheiro novo, `bases.py`, escreve duas funções para as bases de 2 a 16.

- `em_base(n, base)` devolve o texto que representa `n` nessa base.
- `valor(texto, base)` faz o caminho contrário, algarismo a algarismo.

O `int` também aceita uma base. `int("110", 2)` dá 6 e `int("1a", 16)` dá 26. Usa-o só nos testes.

1. Que ciclo escolhes para cada função? ____________
2. Escreve um teste de **ida e volta**. Se converteres `n` e voltares a ler o texto, obténs `n`. Repete-o para muitos números e várias bases.
3. Imagina que as duas funções tratam os algarismos pela ordem inversa. A ida e volta falhava? ____ Junta um teste que revele esse erro.

<details><summary>Consultar dica</summary>

Num texto com os 16 algarismos, em que índice está o `a`? Serve para ir do resto ao algarismo e, com `find`, do algarismo ao valor. Para ler `1101` na base 2, começa em 0. Em cada algarismo, multiplica o que tens por 2 e soma. Passas por 1, 3, 6 e 13.

<details><summary>Ver solução</summary>

`em_base` usa `while`, porque não sabes quantos algarismos vai ter o resultado. `valor` percorre um texto e usa `for`.

```python
def em_base(n, base):
  """Devolve o texto que representa n numa base de 2 a 16."""
  if n == 0:
    return "0"
  texto = ""
  while n > 0:
    texto = "0123456789abcdef"[n % base] + texto
    n = n // base
  return texto


def valor(texto, base):
  """Devolve o número que o texto representa nessa base."""
  total = 0
  for algarismo in texto:
    total = total * base + "0123456789abcdef".find(algarismo)
  return total
```

```python
from bases import em_base, valor


def test_hexadecimal():
  assert em_base(26, 16) == "1a"


def test_ida_e_volta():
  for base in range(2, 17):
    for n in range(300):
      assert valor(em_base(n, base), base) == n


def test_igual_a_int():
  for base in range(2, 17):
    for n in range(300):
      assert int(em_base(n, base), base) == n
```

A ida e volta não falhava. Um erro anulava o outro. Tens de comparar pelo menos uma das funções com um valor calculado à mão ou com o `int`.

</details>

</details>

## 6. Encontra o teste que não acaba · 10 min

Na base 10, `n % 10` é o último algarismo de `n` e `n // 10` retira-o.

Em `algarismos.py`, `pares(n)` conta os algarismos pares de um inteiro não negativo. Os três testes de `test_algarismos.py` passam. No entanto, **há números para os quais a função nunca termina**.

1. Encontra um desses números e escreve o teste. Usa **Ctrl+T** e, ao fim de uns segundos, **Parar**. Que nome aparece na última linha da saída do pytest? ____________
2. Segue essa chamada à mão. Que linha deixa de correr? ____________ Corrige a função.
3. Ainda há um número com a resposta errada. Descobre-o, junta o teste e corrige.

O que têm em comum os números dos três testes entregues?

___

<details><summary>Consultar dica</summary>

Recorda para onde salta o `continue`. Que valor tem `n` quando a condição volta a ser testada? No passo 3, procura um número que não faça correr o corpo.

<details><summary>Ver solução</summary>

Qualquer número com um algarismo ímpar serve, por exemplo 7 ou 27. O `continue` volta à condição sem passar por `n = n // 10`. `n` fica igual para sempre. A última linha da saída mostra o nome do teste, porque o pytest escreve-o antes de o começar.

O outro número é 0. Tem um algarismo par e a função devolvia 0.

```python
def pares(n):
  """Devolve quantos algarismos pares tem um inteiro não negativo."""
  if n == 0:
    return 1
  total = 0
  while n > 0:
    algarismo = n % 10
    if algarismo % 2 == 0:
      total += 1
    n = n // 10
  return total
```

```python
def test_algarismos_impares():
  assert pares(7) == 0


def test_mistura():
  assert pares(4127) == 2


def test_zero():
  assert pares(0) == 1
```

Os números entregues só têm algarismos pares e são positivos. Nenhum corre o `continue`. Num `for`, o `continue` não causava este problema, porque o `for` avança sozinho.

</details>

</details>

## 7. Chega a 1 com passos de 0.1 · 5 min

`brilho.py` aumenta o brilho de um ecrã de 0 até 1, em 10 passos. **Também nunca termina.**

1. Executa, clica em **Parar** e consulta `brilho`. Troca `!=` por `<`. Quantos passos dá? ____ Depois da troca, mostra `brilho` em cada volta para descobrires porquê.
2. Com decimais, aceita-se uma pequena diferença, a **tolerância**. Escreve uma condição que termine quando faltar menos de 0.001 para 1. ____________________

Que ciclo dava 10 passos sem tolerância? ____________

<details><summary>Consultar dica</summary>

Recorda `0.1 + 0.2`, da ficha 4. Quanto falta para 1 no fim da décima volta? A diferença é `1 - brilho`.

<details><summary>Ver solução</summary>

Com `<` obténs 11 passos. A décima soma dá `0.9999999999999999`, que ainda é menor do que 1. Com `!=`, o brilho passa de `0.9999999999999999` para `1.0999999999999999` e nunca é igual a 1.

```python
while 1 - brilho >= 0.001:
  brilho += 0.1
  passos += 1
```

Agora são 10 passos. Também podes contar com inteiros e calcular o brilho em cada volta, com `for passo in range(1, 11)` e `brilho = passo / 10`. Assim, os erros não se acumulam e o último valor é 1.0.

</details>

</details>

## 8. Lê dados até receberes fim · 10 min

`prova.py` lê tempos em segundos até receber `fim` e mostra a média. Tem três erros. O primeiro faz com que **nunca aceite uma resposta**. Experimenta e usa **Parar**.

1. Um teste não pode responder a um `input`. Escreve `aceita(resposta)`, que decide sem ler nada, testa-a em `test_prova.py` e usa-a em `ler_tempo`. O que estava errado na condição? ____________________
2. `fim` é uma **sentinela**. Marca o fim dos dados e não é um deles. Responde 40, 50 e `fim`. A média devia ser 45.0. Que erro aparece? ____________ Reorganiza o ciclo do programa principal.
3. Responde logo `fim`. Mostra `Sem tempos` nesse caso.

Num programa que lê temperaturas, por que razão é -1 uma má sentinela? ____________________

<details><summary>Consultar dica</summary>

Substitui `resposta` por `"40"` e depois por `"fim"` na condição e recorda as leis de De Morgan. No passo 2, a condição só é testada no início da volta. Em que ponto do corpo deves ler a resposta seguinte? E de onde vem a primeira?

<details><summary>Ver solução</summary>

`"40"` é diferente de `fim` e `"fim"` não tem só algarismos. Com `or`, uma das partes é sempre verdadeira e a pergunta repete-se. A condição certa usaria `and`. Com a função, basta negar a resposta.

```python
def aceita(resposta):
  """Diz se a resposta é um inteiro ou fim."""
  return resposta.isdigit() or resposta == "fim"


def ler_tempo():
  """Pede um tempo até receber um inteiro ou fim."""
  resposta = input("Tempo? ")
  while not aceita(resposta):
    resposta = input("Escreve um inteiro ou fim. ")
  return resposta


if __name__ == "__main__":
  soma = 0
  quantos = 0
  resposta = ler_tempo()
  while resposta != "fim":
    soma += int(resposta)
    quantos += 1
    resposta = ler_tempo()
  if quantos == 0:
    print("Sem tempos")
  else:
    print(f"Média = {soma / quantos:.1f} s")
```

```python
from prova import aceita


def test_inteiro():
  assert aceita("40")


def test_fim():
  assert aceita("fim")


def test_outra_palavra():
  assert not aceita("quarenta")


def test_vazia():
  assert not aceita("")
```

Na versão inicial, `int("fim")` dá `ValueError`. Agora a primeira leitura fica antes do ciclo e as outras no fim do corpo. A condição vê sempre a resposta antes de ela chegar à soma. Sem tempos, a divisão por zero dava `ZeroDivisionError`.

-1 pode ser uma temperatura verdadeira. O programa parava a meio dos dados e sem aviso.

</details>

</details>

## 9. Joga aos fósforos contra o computador · 20 min

Há 21 fósforos numa mesa. Tu e o computador tiram, à vez, 1, 2 ou 3. **Quem tirar o último ganha.** Começas tu.

```text
Fósforos = 21
Quantos tiras? 5
Quantos tiras? 3
O computador tira 2
Fósforos = 16
```

- O programa repete a pergunta até receber uma jogada possível. Com 2 fósforos na mesa, não podes tirar 3.
- O computador escolhe sempre a jogada que lhe garante a vitória, se existir.
- No fim, aparece quem ganhou.

Joga primeiro no papel. Quantos fósforos deve tirar quem joga para garantir a vitória? Usa um traço quando for impossível.

| Na mesa | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tira | | | | | | | | |

Que regra encontraste? ______________________________

Escolhe os nomes dos ficheiros e planeia as funções. Só o programa principal usa `input` e `print`.

| Função e parâmetros | O que devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |

Escreve os testes antes das funções. Um deles verifica, com um ciclo, a jogada do computador para todos os números de fósforos de 1 a 21. Decide que propriedades tem de cumprir.

Por que razão o jogo acaba sempre? Que erro na validação o podia tornar infinito?

___

- [ ] O programa recusou 0, 4, letras e uma resposta vazia.
- [ ] Ganhei um jogo e perdi outro.

<details><summary>Consultar dica</summary>

Com 4 fósforos, experimenta as três jogadas. O que consegue fazer o adversário a seguir a cada uma? Então, com 5, 6 ou 7, quantos queres deixar na mesa? Se perceberes o 4, percebes o 8. A validação precisa do texto e do número de fósforos na mesa.

<details><summary>Ver solução</summary>

Com 4 fósforos perdes sempre, porque o adversário tira os que sobrarem. Ganha quem deixar 4 ao outro e, pela mesma razão, 8, 12, 16 ou 20. A regra é tirar o resto da divisão por 4. A tabela fica com 1, 2, 3, traço, 1, 2, 3 e traço.

Este é um programa possível, em `fosforos.py`.

```python
def jogada_valida(resposta, fosforos):
  """Diz se a resposta é uma jogada possível."""
  if not resposta.isdigit():
    return False
  return 1 <= int(resposta) <= 3 and int(resposta) <= fosforos


def jogada_computador(fosforos):
  """Devolve quantos fósforos tira o computador."""
  if fosforos % 4 == 0:
    return 1
  return fosforos % 4


if __name__ == "__main__":
  fosforos = 21
  while fosforos > 0:
    print(f"Fósforos = {fosforos}")
    resposta = input("Quantos tiras? ")
    while not jogada_valida(resposta, fosforos):
      resposta = input("Quantos tiras? ")
    fosforos = fosforos - int(resposta)
    resultado = "Ganhaste"
    if fosforos > 0:
      tira = jogada_computador(fosforos)
      print(f"O computador tira {tira}")
      fosforos = fosforos - tira
      resultado = "Ganhou o computador"
  print(resultado)
```

Estes são os testes, em `test_fosforos.py`.

```python
from fosforos import jogada_computador, jogada_valida


def test_limites():
  assert jogada_valida("1", 21)
  assert jogada_valida("3", 21)


def test_fora_dos_limites():
  assert not jogada_valida("0", 21)
  assert not jogada_valida("4", 21)


def test_mais_do_que_ha_na_mesa():
  assert jogada_valida("2", 2)
  assert not jogada_valida("3", 2)


def test_sem_numero():
  assert not jogada_valida("", 21)
  assert not jogada_valida("dois", 21)


def test_todas_as_jogadas_do_computador():
  for fosforos in range(1, 22):
    tira = jogada_computador(fosforos)
    assert 1 <= tira <= 3
    assert tira <= fosforos
    if fosforos % 4 != 0:
      assert (fosforos - tira) % 4 == 0
```

O número de fósforos diminui pelo menos 1 em cada jogada e nunca fica negativo. Por isso, chega a 0. Se a validação aceitasse 0, o jogo ainda acabava, porque o computador tira sempre pelo menos 1. Se aceitasse números negativos, podia nunca acabar. Com 20 fósforos na mesa, quem respondesse sempre -1 acrescentava o fósforo que o computador tirava a seguir.

Sem o `if fosforos > 0`, o computador ainda jogava depois de tirares o último. Para ganhares, começa por tirar 1 e deixa sempre um múltiplo de 4.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Calcula o máximo divisor comum · 10 min

O algoritmo de Euclides tem mais de 2000 anos. Para achar o maior número que divide `a` e `b`, troca `a` por `b` e `b` pelo resto da divisão de `a` por `b`. Repete até `b` ser 0. A resposta fica em `a`.

| a | b | Resto |
| --- | --- | --- |
| 90 | 24 | |
| | | |
| | | |

1. Em `euclides.py`, escreve `mdc(a, b)`. Num só teste, compara-a com `math.gcd` para todos os pares de números de 0 a 50.
2. Alguém escreveu no corpo só `a = b` e `b = a % b`. O ciclo acaba? ____ Que resultado dá `mdc(90, 24)`? ____ Porquê?

Por que razão `b` chega sempre a 0? E o que acontece na primeira volta de `mdc(24, 90)`?

___

<details><summary>Consultar dica</summary>

Precisas do valor antigo de `a` depois de o teres mudado. Como trocaste dois valores na ficha 1? Para explicar a paragem, compara o resto com o divisor.

<details><summary>Ver solução</summary>

As linhas são 90, 24 e 18, depois 24, 18 e 6, depois 18, 6 e 0. A resposta é 6.

```python
def mdc(a, b):
  """Devolve o máximo divisor comum de dois inteiros não negativos."""
  while b != 0:
    resto = a % b
    a = b
    b = resto
  return a
```

```python
import math
from euclides import mdc


def test_igual_a_gcd():
  for a in range(51):
    for b in range(51):
      assert mdc(a, b) == math.gcd(a, b)
```

Sem a variável `resto`, `a` já mudou quando calculas `a % b`. O resto dá 0, o ciclo acaba logo e a resposta é 24. Um ciclo que acaba pode estar errado.

O resto é sempre menor do que o divisor. `b` diminui em cada volta e nunca é negativo. Por isso, aqui `!=` é seguro. Em `mdc(24, 90)`, o resto é 24 e a primeira volta só troca os dois números.

</details>

</details>

### B. Segue um ciclo que ninguém explicou · 10 min

Escolhe um inteiro positivo. Se for par, divide-o por 2. Se for ímpar, multiplica-o por 3 e soma 1. Repete até chegares a 1. O 6 passa por 3, 10, 5, 16, 8, 4, 2 e 1, em 8 passos. Até hoje, ninguém provou que se chega sempre a 1.

Em `collatz.py`, escreve `passos(n, limite=1000)`. Devolve o número de passos até 1 ou `None` se forem precisos mais do que `limite`.

1. Testa 1 e 6. Testa também o 6 com os limites 8 e 7.
2. Que número até 1000 precisa de mais passos? ____ Quantos? ____

O que te impede de explicar a paragem como fizeste no exercício 4?

___

<details><summary>Consultar dica</summary>

O ciclo tem duas razões para continuar e as duas têm de ser verdadeiras. Depois do ciclo, como descobres qual delas falhou? No passo 2, recorda como procuraste um máximo na ficha 7.

<details><summary>Ver solução</summary>

```python
def passos(n, limite=1000):
  """Devolve os passos até 1 ou None se passarem do limite."""
  total = 0
  while n != 1 and total < limite:
    if n % 2 == 0:
      n = n // 2
    else:
      n = 3 * n + 1
    total += 1
  if n != 1:
    return None
  return total


if __name__ == "__main__":
  melhor = 1
  for n in range(2, 1001):
    if passos(n) > passos(melhor):
      melhor = n
  print(melhor, passos(melhor))
```

```python
from collatz import passos


def test_ja_esta_em_um():
  assert passos(1) == 0


def test_seis():
  assert passos(6) == 8


def test_limite_justo():
  assert passos(6, limite=8) == 8


def test_limite_curto():
  assert passos(6, limite=7) is None


def test_limite_por_omissao():
  assert passos(2 ** 1000) == 1000
  assert passos(2 ** 1001) is None
```

O 871 precisa de 178 passos. Depois do ciclo, a função testa `n` e não `total`. Com o limite 8, as duas condições falham ao mesmo tempo e a resposta certa é 8. `2 ** 1000` divide-se por 2 mil vezes e serve para testar o limite por omissão.

No exercício 4, `n` diminuía em todas as voltas. Aqui sobe e desce. O limite garante que a tua função acaba, mesmo que o número nunca chegue a 1.

</details>

</details>

### C. Aperta o intervalo até à raiz · 15 min

A raiz quadrada de 2 está entre 0 e 2. O meio é 1 e 1 × 1 é menor do que 2. Então a raiz está na metade de cima, entre 1 e 2. Cada volta deita fora metade do intervalo. É a **bisseção**.

Em `raiz.py`, escreve `raiz(n, tolerancia=0.001)`, sem `math` nem `**`. Começa com o intervalo de 0 a `n` e para quando a largura não passar da tolerância.

1. Testa 9, 2 e 1.5. Usa `math.sqrt` e `pytest.approx` com `abs`.
2. Testa 0.25. Que resultado obténs? ____ Corrige o intervalo inicial.
3. Prevê quantas voltas a mais custa uma tolerância mil vezes menor. ____ Confirma com **Contar**.
4. Chama `raiz(2, 0)` na consola. **Não termina.** Porquê?

___

<details><summary>Consultar dica</summary>

Guarda os dois extremos em variáveis e muda só um deles em cada volta. No passo 2, compara 0.25 com a sua raiz. Qual é maior? No passo 3, quantas vezes tens de dobrar 1 para passar de 1000? No último, lembra-te de quantos algarismos guarda um `float`.

<details><summary>Ver solução</summary>

```python
def raiz(n, tolerancia=0.001):
  """Devolve a raiz quadrada de n, com um erro até à tolerância."""
  minimo = 0
  maximo = n
  if n < 1:
    maximo = 1
  while maximo - minimo > tolerancia:
    meio = (minimo + maximo) / 2
    if meio * meio > n:
      maximo = meio
    else:
      minimo = meio
  return minimo
```

```python
import math
import pytest
from raiz import raiz


def test_nove():
  assert raiz(9) == pytest.approx(3, abs=0.001)


def test_dois():
  assert raiz(2) == pytest.approx(math.sqrt(2), abs=0.001)


def test_pouco_mais_do_que_um():
  assert raiz(1.5) == pytest.approx(math.sqrt(1.5), abs=0.001)


def test_menor_do_que_um():
  assert raiz(0.25) == pytest.approx(0.5, abs=0.001)
```

A raiz de 0.25 é 0.5 e está fora do intervalo de 0 a 0.25. A função devolvia cerca de 0.25. O ciclo acabava na mesma e os outros três testes passavam. O teste de 1.5 garante que a correção não corta também os números logo acima de 1.

A largura do intervalo passa para metade em cada volta. Para a raiz de 2 são 11 voltas e, com a tolerância 0.000001, são 21. Mais dez voltas dividem a largura por 1024.

Com tolerância 0, os extremos acabam por ser dois `float` seguidos, sem nenhum outro no meio. O meio é arredondado para um deles e nada volta a mudar.

</details>

</details>
