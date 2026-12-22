# 05 · Lógica booleana e instruções condicionais

*Semana 03 · Aula A · 90 min*

Até agora, cada programa seguia sempre o mesmo caminho. Nesta ficha, os teus programas passam a escolher o que fazem, e os testes têm de experimentar todos os caminhos.

Clica em **Começar**. Abre os ficheiros desta aula em `semana03/a`. Faz sempre a previsão antes de executar. Para correres só os testes de um exercício, usa **Ctrl+T** com o ficheiro `test_*.py` desse exercício aberto.

## 1. Converte valores para bool · 5 min

`True` e `False` têm o tipo `bool`. A função `bool` converte outros valores. O número zero e `None` dão `False`. Descobre a regra para o texto.

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `0 <= 10 < 10` | | |
| `bool("0")` | | |
| `bool(int("0"))` | | |
| `bool("False")` | | |
| `bool("")` | | |

Que textos dão `False`? ____________

Na consola, dá um valor a `n`. Escreve uma comparação que dê `True` só quando `n` é um inteiro positivo com dois algarismos. Testa os dois lados de cada limite.

Expressão ____________   Valores testados ____________

<details><summary>Consultar dica</summary>

`bool` não lê o que o texto quer dizer. Compara o número de caracteres dos três textos da tabela. Para `n`, qual é o menor número com dois algarismos? E o maior?

<details><summary>Ver solução</summary>

Os resultados são `False`, `True`, `False`, `True` e `False`. Só o texto vazio dá `False`. `"0"` e `"False"` têm caracteres e dão `True`. Na terceira linha, `int` devolve o número zero.

```python
>>> n = 9
>>> 10 <= n <= 99
```

Com 9 e 100 obténs `False`. Com 10 e 99 obténs `True`. `10 < n < 99` só falha nos valores 10 e 99, e por isso convém testá-los.

</details>

</details>

## 2. Compara condições numa tabela de verdade · 10 min

`a and b` só é verdadeiro se ambos o forem. Em `a or b` basta um. `not a` troca o valor. `!=` significa «diferente de». Sem parênteses, o Python calcula as comparações, depois `not`, depois `and` e por fim `or`.

Num alarme, `p` vale `True` com a porta aberta e `j` com a janela aberta. Preenche sem executar.

| p | j | `p or j` | `p != j` | `not (p or j)` | `not p or not j` |
| --- | --- | --- | --- | --- | --- |
| False | False | | | | |
| False | True | | | | |
| True | False | | | | |
| True | True | | | | |

1. O alarme deve tocar com `p or j`. Alguém escreveu `p != j`. O que acontece à casa na linha em que diferem? ____________________
2. As duas últimas colunas deviam significar «está tudo fechado». Corrige a que está errada, sem usar parênteses. ____________
3. As **leis de De Morgan** dizem que `not`, ao entrar nos parênteses, nega cada parte e troca `and` com `or`. `18 <= t <= 26` equivale a `18 <= t and t <= 26`. Escreve `not (18 <= t <= 26)` sem `not`. ____________ Testa os dois lados de cada limite.

<details><summary>Consultar dica</summary>

Para verificar uma linha da tabela, escreve na consola `p = True` e `j = False` e depois a expressão do cabeçalho. Se está tudo fechado, o que sabes da porta? E da janela? Uma temperatura pode ser menor do que 18 e maior do que 26 ao mesmo tempo?

<details><summary>Ver solução</summary>

Estas são as quatro colunas, de cima para baixo.

```text
p or j            False  True   True   True
p != j            False  True   True   False
not (p or j)      True   False  False  False
not p or not j    True   True   True   False
```

`p or j` e `p != j` só diferem na última linha. Com a porta e a janela abertas, o alarme de `p != j` fica calado. Um teste com uma só abertura não o revela.

«Está tudo fechado» escreve-se `not p and not j`. `not p or not j` só exige uma das duas fechada, tal como `not (p and j)`.

```python
>>> t = 26
>>> t < 18 or t > 26
```

Com 17 e 27 obténs `True`. Com 18 e 26 obténs `False`. `t < 18 and t > 26` seria sempre falso.

</details>

</details>

## 3. Decide se um ficheiro cabe na quota · 10 min

`if` só executa o seu bloco se a condição for verdadeira. Se não for, `elif` testa outra. `else` trata os casos restantes. Destes blocos, os **ramos**, corre só o primeiro que servir.

```python
if n < 0:
  print("negativo")
elif n == 0:
  print("zero")
else:
  print("positivo")
```

Em `quota.py`, `classificar(tamanho, livre)` recebe o tamanho de um ficheiro e o espaço livre. Devolve um destes textos.

- `"inválido"` se algum dos valores for negativo.
- `"aceite"` se o ficheiro couber, mesmo à justa.
- `"recusado"` nos restantes casos.

Preenche a tabela e acrescenta um caso teu.

| Tamanho | Livre | Esperado | Erro que o teste revela |
| --- | --- | --- | --- |
| 11 | 10 | | |
| 10 | 10 | | |
| -1 | 10 | | |
| 0 | -1 | | |
| | | | |

Junta os casos que faltam a `test_quota.py`. Escreve a função com um `return` em cada ramo e testa.

<details><summary>Consultar dica</summary>

Basta um valor negativo para o pedido ser inválido. Que condição tem de ser testada primeiro? Se começares por `tamanho <= livre`, o que acontece com -1 e 10?

<details><summary>Ver solução</summary>

```python
def classificar(tamanho, livre):
  """Devolve "inválido", "aceite" ou "recusado"."""
  if tamanho < 0 or livre < 0:
    return "inválido"
  elif tamanho <= livre:
    return "aceite"
  else:
    return "recusado"
```

Os resultados esperados são recusado, aceite, inválido e inválido. Estes testes completam o ficheiro. Os dois últimos são casos possíveis para a linha vazia.

```python
def test_mesmo_a_justa():
  assert classificar(10, 10) == "aceite"


def test_livre_negativo():
  assert classificar(0, -1) == "inválido"


def test_dois_negativos():
  assert classificar(-3, -1) == "inválido"


def test_zeros():
  assert classificar(0, 0) == "aceite"
```

O primeiro falha se escreveres `<` em vez de `<=`. O segundo falha se te esqueceres do espaço livre e o terceiro se começares por comparar os dois valores. O quarto apanha quem escreva `<= 0`, porque zero não é negativo.

</details>

</details>

## 4. Usa o mesmo ficheiro como programa e nos testes · 10 min

Na ficha 4, um `input` num módulo parou os testes e tiveste de criar outro ficheiro. Há outra solução. O Python dá a cada ficheiro uma variável chamada `__name__`.

1. No fim de `quota.py`, acrescenta `print("Nome", __name__)`. Executa com **Ctrl+R**. A seguir, escreve `import quota` na consola.

Com Ctrl+R ____________   Com import ____________

2. Troca essa linha por um programa que lê os dois valores e mostra a resposta. Experimenta com **Ctrl+R**. Usa **Ctrl+T** em `test_quota.py`. O que aconteceu? ____________
3. Põe o programa dentro de `if __name__ == "__main__":`. O bloco só corre no ficheiro que executas. Repete **Ctrl+R** e **Ctrl+T**. Que valor tinha `__name__` durante os testes? ____________
4. Com `quota.py` aberto, carrega em **Contar** e responde 9 e 10. A margem mostra quantas vezes correu cada linha. Um 0 marca uma linha que podia ter corrido e não correu. De quantas execuções precisas para passar por todos os `return`? ____

<details><summary>Consultar dica</summary>

No passo 1, o mesmo `print` mostra dois valores diferentes. Os testes importam `quota` ou executam-no? No passo 3, as linhas do programa ficam indentadas dentro do `if` e a função fica fora.

<details><summary>Ver solução</summary>

Com **Ctrl+R** aparece `Nome __main__`. Com `import` aparece `Nome quota`. No passo 2, o pytest importa o ficheiro, encontra o `input` e dá `OSError` antes de correr os testes.

```python
if __name__ == "__main__":
  tamanho = int(input("Tamanho? "))
  livre = int(input("Espaço livre? "))
  print("Pedido", classificar(tamanho, livre))
```

Durante os testes, `__name__` vale `"quota"`. A condição é falsa e o programa não corre. A função fica fora do `if`, porque os testes precisam dela.

Cada execução passa por um só `return`. São precisas três, por exemplo com 9 e 10, 11 e 10, -1 e 10.

</details>

</details>

## 5. Encontra o erro em cada versão · 10 min

Um telemóvel avisa que a carga está «crítica» até 10 %, «média» até 50 % e «boa» acima disso. Em `bateria.py` há três versões, todas erradas. Prevê o que devolvem.

| Carga | `aviso_a` | `aviso_b` | `aviso_c` |
| --- | --- | --- | --- |
| 5 | | | |
| 30 | | | |
| 100 | | | |

1. Executa com **Contar** e compara. Dois `return` ficam com 0. Um deles nunca pode correr. Porquê? ______________________________ Que carga faz correr o outro? ____
2. `aviso_a` e `aviso_b` erram na mesma carga por razões diferentes. Explica o erro de `aviso_b`.

___

3. Escolhe uma versão. Escreve em `test_bateria.py` testes com os dois lados de cada limite e a carga máxima. Confirma que pelo menos um falha. Corrige a versão e repete.

<details><summary>Consultar dica</summary>

Segue a carga 5 linha a linha. Em `aviso_a`, a primeira condição já é verdadeira? Em `aviso_b`, quantos `if` são verdadeiros e quantas vezes muda a variável? Em `aviso_c`, procura uma carga que não sirva a nenhum ramo.

<details><summary>Ver solução</summary>

O programa mostra estas linhas.

```text
5 média média crítica
30 média média média
100 boa boa None
```

Em `aviso_a`, `return "crítica"` nunca corre. Uma carga até 10 também é até 50 e o primeiro ramo fica com ela. Em `aviso_b`, cada `if` é independente. A carga 5 serve aos dois e a segunda atribuição apaga a primeira. Em `aviso_c` falta um `else`. Com 100, nenhum ramo serve e a função devolve `None`. O `return "boa"` dessa versão corre, por exemplo, com 80.

As três ficam certas se testarem primeiro o limite mais baixo, usarem `elif` e acabarem com `else`.

```python
def aviso_b(carga):
  if carga <= 10:
    aviso = "crítica"
  elif carga <= 50:
    aviso = "média"
  else:
    aviso = "boa"
  return aviso
```

Antes da correção, `test_fim_da_critica` falha nas versões A e B e `test_carga_maxima` falha na C.

```python
from bateria import aviso_b


def test_fim_da_critica():
  assert aviso_b(10) == "crítica"


def test_inicio_da_media():
  assert aviso_b(11) == "média"


def test_fim_da_media():
  assert aviso_b(50) == "média"


def test_inicio_da_boa():
  assert aviso_b(51) == "boa"


def test_carga_maxima():
  assert aviso_b(100) == "boa"
```

</details>

</details>

## 6. Impede que o programa apague tudo · 5 min

Um `if` trata a condição como `bool` a trataria. `apagar.py` só deve aceitar `s` e `sim`. Executa e responde `n`.

1. Na consola, calcula `"n" == "s" or "sim"`. ____ Quando a esquerda é falsa, `or` dá o valor da direita. Por que razão o `if` aceita esse valor? ____________________
2. Cria `test_apagar.py` com um teste que falhe. `assert not` exige um valor falso. Corrige a condição e repete.
3. Troca o primeiro `==` por `=`. Que erro aparece? ____________ Repõe.

<details><summary>Consultar dica</summary>

O `or` junta duas condições completas. À direita está só um texto. Recorda o que `bool` faz a um texto com caracteres.

<details><summary>Ver solução</summary>

A expressão dá `'sim'`. A comparação é falsa e o `or` fica com o valor da direita, um texto não vazio, que conta como verdadeiro. A condição aceita qualquer resposta.

```python
def confirma(resposta):
  """Diz se a resposta autoriza a apagar o ficheiro."""
  if resposta == "s" or resposta == "sim":
    return True
  else:
    return False
```

```python
from apagar import confirma


def test_resposta_n():
  assert not confirma("n")


def test_resposta_sim():
  assert confirma("sim")
```

O segundo teste passa mesmo na versão errada. Com `=`, o Python dá `SyntaxError` antes de executar qualquer linha.

</details>

</details>

## 7. Protege uma divisão · 10 min

Um jogo em rede só destaca quem já jogou. De entre essas pessoas, destaca quem ganhou pelo menos metade dos jogos e também quem recebeu um convite. A função de `destaque.py` não cumpre estas regras.

1. Em `test_destaque.py`, testa quem ganhou exatamente metade e quem ainda não jogou, com e sem convite. Junta um caso teu. Que erro aparece? ____________
2. Em `a and b`, o Python nem calcula `b` se `a` for falso. Em `a or b`, nem o calcula se `a` for verdadeiro. É o **curto-circuito**. Usa-o para corrigir a condição.
3. Retira os parênteses da condição e testa. Repõe-nos, troca as duas partes do `and` e testa. O que falha em cada caso? ____________________
4. Uma condição já dá `True` ou `False`. `return n < 0` faz o mesmo que um `if` com `return True` e um `else` com `return False`. Simplifica a função e repete os testes.

<details><summary>Consultar dica</summary>

Que condição sobre `jogos` tem de ser verdadeira antes da divisão? Se falhar o teste de quem tem convite e ainda não jogou, recorda qual se calcula primeiro, `and` ou `or`.

<details><summary>Ver solução</summary>

Quem ainda não jogou provoca `ZeroDivisionError`, com ou sem convite. Esta é a função depois do passo 4.

```python
def em_destaque(vitorias, jogos, convite):
  """Diz se a pessoa aparece em destaque."""
  return jogos > 0 and (vitorias / jogos >= 0.5 or convite)
```

```python
from destaque import em_destaque


def test_metade_dos_jogos():
  assert em_destaque(5, 10, False)


def test_um_so_jogo():
  assert em_destaque(1, 1, False)


def test_sem_jogos():
  assert not em_destaque(0, 0, False)


def test_convite_sem_jogos():
  assert not em_destaque(0, 0, True)


def test_convite_com_poucas_vitorias():
  assert em_destaque(1, 10, True)
```

Com `jogos` a zero, o `and` nem chega à divisão. Sem os parênteses, o `and` calcula-se antes do `or` e basta o convite. Só `test_convite_sem_jogos` revela esse erro. Com as partes trocadas, a divisão vem primeiro e o `ZeroDivisionError` volta nos dois testes sem jogos.

</details>

</details>

## 8. Testa todos os ramos e simplifica · 10 min

Num multibanco, 3 tentativas falhadas bloqueiam o cartão. O valor a levantar é um múltiplo de 10, maior do que zero, e pode ir até ao saldo. Lê `multibanco.py`, com `if` dentro de `if`. Um bloco interior só corre se a condição de fora for verdadeira.

1. Em `test_multibanco.py`, escreve o **menor** conjunto de testes que corra todos os `return`. Quantos são? ____
2. Há um erro num limite. Se todos os teus testes passarem, acrescenta um que o revele. Corrige a função. Por que razão não chega correr todos os ramos?

___

3. Uma **cláusula de guarda** trata um caso especial no início e sai logo.

```python
def velocidade(km, horas):
  if horas <= 0:
    return None
  return km / horas
```

Reescreve `levantar` só com guardas, sem `if` dentro de `if`. Os testes têm de passar **sem alterações**.

<details><summary>Consultar dica</summary>

Compara cada limite do enunciado com o operador usado no código. Para as guardas, nega cada condição e devolve logo a resposta desse caso. A do valor tem um `and`. Recorda as leis de De Morgan.

<details><summary>Ver solução</summary>

Bastam quatro testes, um por `return`. O quinto revela o erro, porque `valor < saldo` recusa levantar o saldo todo.

```python
from multibanco import levantar


def test_aprovado():
  assert levantar(20, 100, 0) == "aprovado"


def test_saldo_insuficiente():
  assert levantar(110, 100, 0) == "saldo insuficiente"


def test_valor_invalido():
  assert levantar(15, 100, 0) == "valor inválido"


def test_cartao_bloqueado():
  assert levantar(20, 100, 3) == "cartão bloqueado"


def test_saldo_todo():
  assert levantar(100, 100, 0) == "aprovado"
```

Um teste passa pelo ramo com um só valor. O erro está no valor em que se muda de ramo.

```python
def levantar(valor, saldo, falhas):
  """Devolve a resposta do multibanco."""
  if falhas >= 3:
    return "cartão bloqueado"
  if valor <= 0 or valor % 10 != 0:
    return "valor inválido"
  if valor > saldo:
    return "saldo insuficiente"
  return "aprovado"
```

Aqui os `if` separados não se atropelam, porque cada `return` termina a chamada. Se negares a condição do valor com `and`, o teste de 15 falha. Um teste com -5 não revelaria o engano. Faltam ainda testes para os outros dois limites.

```python
def test_duas_falhas():
  assert levantar(20, 100, 2) == "aprovado"


def test_valor_zero():
  assert levantar(0, 100, 0) == "valor inválido"
```

</details>

</details>

## 9. Calcula o desconto de uma viagem · 20 min

Uma empresa de comboios publicou estas regras.

- Quem tem menos de 4 anos não paga bilhete.
- Quem tem até 12 anos, ou pelo menos 65, tem 50 % de desconto.
- Estudantes até aos 25 anos têm 25 % de desconto.
- Os descontos não se somam. Aplica-se só o maior.
- Nos dias úteis, quem paga bilhete e parte a partir das 7 h e antes das 10 h paga o preço completo.

O programa lê o preço completo, em euros e sem cêntimos, a idade e a hora de partida, de 0 a 23. Pergunta também se é estudante e se é dia útil, com resposta `s` ou `n`. Para um bilhete de 12 €, 20 anos, partida às 11 h e estudante, mostra estas linhas.

```text
Desconto = 25 %
A pagar = 9.00 €
```

Escolhe os nomes dos ficheiros. Usa pelo menos três funções pequenas, com docstrings, e guarda o programa principal como no exercício 4.

Antes de programar, encontra viagens a que se aplique **mais do que uma** regra e decide qual vence.

| Idade | Estudante | Hora | Dia útil | Regra que vence | Desconto |
| --- | --- | --- | --- | --- | --- |
| | | | | | |
| | | | | | |
| | | | | | |

Escreve os testes de cada função antes da função. Inclui os casos da tabela e os dois lados de pelo menos três limites.

Se os teus `if` seguissem a ordem das regras no enunciado, que teste falharia? Porquê?

___

- [ ] Os testes passam e o programa funciona com **Ctrl+R**.
- [ ] Experimentei a resposta `n` nas duas perguntas.

<details><summary>Consultar dica</summary>

Começa por uma função que diga se a partida é na hora de ponta. A função do desconto pode receber essa resposta como argumento. Uma criança de 3 anos e uma de 10 partem às 8 h de um dia útil. Quem paga? Para transformar `s` ou `n` em `True` ou `False`, usa uma comparação.

<details><summary>Ver solução</summary>

Quem tem menos de 4 anos não paga bilhete e a regra da hora de ponta só atinge quem paga. Por isso, a ordem é menos de 4 anos, hora de ponta, 50 % e 25 %. Este é um módulo possível, em `comboio.py`.

```python
def hora_de_ponta(hora, dia_util):
  """Diz se a partida é na hora de ponta."""
  return dia_util and 7 <= hora < 10


def desconto(idade, estudante, ponta):
  """Devolve o desconto em percentagem."""
  if idade < 4:
    return 100
  if ponta:
    return 0
  if idade <= 12 or idade >= 65:
    return 50
  if estudante and idade <= 25:
    return 25
  return 0


def a_pagar(preco, percentagem):
  """Devolve o preço em euros, já com o desconto."""
  return preco * (100 - percentagem) / 100


if __name__ == "__main__":
  preco = int(input("Preço em euros? "))
  idade = int(input("Idade? "))
  hora = int(input("Hora de partida? "))
  estudante = input("Estudante (s/n)? ") == "s"
  dia_util = input("Dia útil (s/n)? ") == "s"

  percentagem = desconto(idade, estudante, hora_de_ponta(hora, dia_util))
  print(f"Desconto = {percentagem} %")
  print(f"A pagar = {a_pagar(preco, percentagem):.2f} €")
```

Estes são os testes, em `test_comboio.py`.

```python
from comboio import a_pagar, desconto, hora_de_ponta


def test_antes_da_ponta():
  assert not hora_de_ponta(6, True)


def test_inicio_da_ponta():
  assert hora_de_ponta(7, True)


def test_ultima_hora_da_ponta():
  assert hora_de_ponta(9, True)


def test_fim_da_ponta():
  assert not hora_de_ponta(10, True)


def test_fim_de_semana():
  assert not hora_de_ponta(8, False)


def test_tres_anos_na_ponta():
  assert desconto(3, False, True) == 100


def test_dez_anos_na_ponta():
  assert desconto(10, False, True) == 0


def test_quatro_anos():
  assert desconto(4, False, False) == 50


def test_doze_anos_estudante():
  assert desconto(12, True, False) == 50


def test_treze_anos_estudante():
  assert desconto(13, True, False) == 25


def test_ultimo_ano_de_estudante():
  assert desconto(25, True, False) == 25


def test_estudante_de_26():
  assert desconto(26, True, False) == 0


def test_antes_dos_65():
  assert desconto(64, False, False) == 0


def test_65_anos():
  assert desconto(65, False, False) == 50


def test_preco_com_desconto():
  assert a_pagar(12, 25) == 9
```

Com a ordem do enunciado, a regra da hora de ponta ficava no fim. A criança de 10 anos recebia 50 % às 8 h e `test_dez_anos_na_ponta` falhava. Se usasses `bool(input(...))`, a resposta `n` contaria como verdadeira.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Descobre os anos bissextos · 10 min

Um ano é bissexto se for múltiplo de 4. Os múltiplos de 100 são exceção, a não ser que também sejam múltiplos de 400.

Em `anos.py`, escreve duas funções que digam se um ano é bissexto, uma com guardas e outra com um só `return` e uma condição. Escolhe o menor conjunto de anos que passe por todos os ramos da primeira e testa as duas.

O módulo `calendar` do Python tem a função `isleap`, que responde à mesma pergunta. Usa-a na consola para conferires os valores esperados dos teus testes.

Que ano revelaria a falta da regra dos 400? ____

<details><summary>Consultar dica</summary>

Nas guardas, começa pela regra mais específica. Que resposta dás logo a um múltiplo de 400? Depois dela, o que sabes de um múltiplo de 100?

<details><summary>Ver solução</summary>

```python
def bissexto(ano):
  """Diz se o ano é bissexto."""
  if ano % 400 == 0:
    return True
  if ano % 100 == 0:
    return False
  return ano % 4 == 0


def bissexto_curto(ano):
  """Diz se o ano é bissexto."""
  return ano % 400 == 0 or ano % 4 == 0 and ano % 100 != 0
```

```python
from anos import bissexto, bissexto_curto


def test_multiplo_de_400():
  assert bissexto(2000)
  assert bissexto_curto(2000)


def test_multiplo_de_100():
  assert not bissexto(1900)
  assert not bissexto_curto(1900)


def test_multiplo_de_4():
  assert bissexto(2024)
  assert bissexto_curto(2024)


def test_ano_comum():
  assert not bissexto(2023)
  assert not bissexto_curto(2023)
```

Há três `return`. Bastam três anos para os correr, por exemplo 2000, 1900 e 2024. Junta 2023, porque o último `return` pode dar dois resultados. As respostas são `True`, `False`, `True` e `False`, as mesmas de `calendar.isleap`.

O ano 2000 revela a falta da regra dos 400. O `and` calcula-se antes do `or` e a segunda versão dispensa parênteses.

</details>

</details>

### B. Encontra reuniões sobrepostas · 10 min

Uma reunião ocupa a sala desde a hora de início até à hora de fim. Outra pode começar logo que a primeira acaba.

Em `reunioes.py`, escreve `sobrepostas(inicio1, fim1, inicio2, fim2)`, que diz se as duas reuniões precisam da sala ao mesmo tempo. Começa pela condição contrária, em que **não** há sobreposição, e nega-a com as leis de De Morgan.

| Primeira | Segunda | Posição da segunda | Esperado |
| --- | --- | --- | --- |
| 10 às 12 | | acaba quando a primeira começa | |
| 10 às 12 | | começa quando a primeira acaba | |
| 10 às 12 | | dentro da primeira | |
| 10 às 12 | | começa antes e acaba depois | |
| 10 às 12 | | começa a meio e acaba depois | |

Alguém escreveu `inicio1 <= inicio2 < fim1`. Que linhas da tabela revelam o erro?

___

<details><summary>Consultar dica</summary>

Não há sobreposição em dois casos. Ou a primeira acaba antes de a segunda começar, ou a segunda acaba antes de a primeira começar. Acabar e começar à mesma hora também serve.

<details><summary>Ver solução</summary>

Sem sobreposição, `fim1 <= inicio2 or fim2 <= inicio1`. A negação troca `or` por `and` e cada `<=` por `>`.

```python
def sobrepostas(inicio1, fim1, inicio2, fim2):
  """Diz se duas reuniões ocupam a sala ao mesmo tempo."""
  return fim1 > inicio2 and fim2 > inicio1
```

```python
from reunioes import sobrepostas


def test_acaba_quando_comeca():
  assert not sobrepostas(10, 12, 8, 10)


def test_comeca_quando_acaba():
  assert not sobrepostas(10, 12, 12, 14)


def test_dentro():
  assert sobrepostas(10, 12, 10, 11)


def test_a_volta():
  assert sobrepostas(10, 12, 9, 13)


def test_a_meio():
  assert sobrepostas(10, 12, 11, 13)
```

A condição `inicio1 <= inicio2 < fim1` só falha na quarta linha, porque a segunda reunião começa antes da primeira.

</details>

</details>

### C. Decide uma jogada de pedra, papel ou tesoura · 15 min

A pedra vence a tesoura, a tesoura vence o papel e o papel vence a pedra. Escreve um programa, `jogadas.py`, que lê as duas jogadas e diz qual ganhou.

A função `vencedor(jogada1, jogada2)` devolve 1 ou 2, conforme a jogada que ganhou, 0 em caso de empate e `None` se alguma jogada não for válida. Para saber se um resultado é `None`, escreve `resultado is None`. Cria outra função para dizer se uma jogada é válida.

1. Quantos pares de jogadas válidas existem? ____ Quantos devem dar 1? ____
2. Escreve os testes e o programa. Escolhe os casos em que duas regras se cruzam.

Que devolve a tua função se as duas jogadas forem `"lagarto"`? E o que devolveria se testasses primeiro o empate?

___

<details><summary>Consultar dica</summary>

Trata primeiro as jogadas inválidas e o empate. Depois só falta escrever as três combinações em que ganha a primeira jogada. Qual é a resposta em todos os outros casos?

<details><summary>Ver solução</summary>

Há nove pares. Três dão empate, três dão 1 e três dão 2.

```python
def valida(jogada):
  """Diz se a jogada existe."""
  return jogada == "pedra" or jogada == "papel" or jogada == "tesoura"


def vencedor(jogada1, jogada2):
  """Devolve 1, 2, 0 num empate ou None se houver uma jogada inválida."""
  if not valida(jogada1) or not valida(jogada2):
    return None
  if jogada1 == jogada2:
    return 0
  if jogada1 == "pedra" and jogada2 == "tesoura":
    return 1
  if jogada1 == "tesoura" and jogada2 == "papel":
    return 1
  if jogada1 == "papel" and jogada2 == "pedra":
    return 1
  return 2


if __name__ == "__main__":
  resultado = vencedor(input("Jogada 1? "), input("Jogada 2? "))
  if resultado is None:
    print("Jogada inválida")
  elif resultado == 0:
    print("Empate")
  else:
    print(f"Ganhou a jogada {resultado}")
```

```python
from jogadas import vencedor


def test_empate():
  assert vencedor("papel", "papel") == 0


def test_ganha_a_primeira():
  assert vencedor("pedra", "tesoura") == 1
  assert vencedor("tesoura", "papel") == 1
  assert vencedor("papel", "pedra") == 1


def test_ganha_a_segunda():
  assert vencedor("tesoura", "pedra") == 2
  assert vencedor("papel", "tesoura") == 2
  assert vencedor("pedra", "papel") == 2


def test_uma_so_invalida():
  assert vencedor("pedra", "lagarto") is None


def test_duas_iguais_invalidas():
  assert vencedor("lagarto", "lagarto") is None
```

Dois lagartos devem dar `None`. Se testasses primeiro o empate, obterias 0. Não uses `if not resultado` para reconhecer `None`, porque 0 também conta como falso e um empate seria anunciado como jogada inválida.

</details>

</details>
