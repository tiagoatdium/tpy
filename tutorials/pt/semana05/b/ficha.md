# 10 · Mutabilidade, referências, cópias e pilhas

*Semana 05 · Aula B · 90 min*

Para desfazer a última alteração a uma lista, tens de ter guardado o estado anterior. Hoje vais descobrir por que motivo algumas cópias não guardam nada, desenhar o que está na memória e programar os comandos Desfazer e Refazer.

Clica em **Começar**. Abre os ficheiros desta aula em `semana05/b`. Vais precisar de papel e lápis. Desenha e prevê sempre antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. O que ficou guardado? · 5 min

Uma variável não contém a lista. Contém uma **referência**, que se desenha como uma seta do nome para a lista.

Lê `guardado.py`. Desenha os nomes, as setas e as listas no fim do programa.

| Pergunta | Previsão | Observação |
| --- | --- | --- |
| Que lista aparece na consola? | | |
| Quantas listas distintas há? | | |

Executa com **Ctrl+R**. No painel **Variáveis**, escolhe **Caixas** e compara com o teu desenho. O que fez a linha `antes = comandos`?

___

<details><summary>Consultar dica</summary>

Procura os parênteses retos no programa. É aí que se cria uma lista. Há algum na linha `antes = comandos`?

<details><summary>Ver solução</summary>

Aparece `['abrir', 'editar', 'guardar']`. Há uma só lista, com duas setas. `antes = comandos` copiou a seta e não a lista. O `append` alterou a única lista que existe e a alteração vê-se pelos dois nomes.

Na ficha 1, mudaste `quantidade` e `total` ficou igual. Aí, uma atribuição deu outro valor a um dos nomes. Aqui, nenhum nome mudou de seta. Mudou a própria lista.

</details>

</details>

## 2. Distingue igual de mesmo · 5 min

`antes = comandos` cria um **alias**, outro nome para a mesma lista. `comandos[:]` cria uma lista nova com os mesmos elementos. `==` compara os elementos. `is` diz se é a **mesma** lista.

Prevê os valores no fim das duas versões.

| Expressão | `antes = comandos` | `antes = comandos[:]` |
| --- | --- | --- |
| `antes is comandos` | | |
| `antes == ["abrir", "editar"]` | | |
| Listas em **Caixas** | | |

1. Escreve no fim um `assert` que falhe se a versão guardada mudar. Experimenta-o nas duas versões.
2. Um cofre verifica `tentativa is codigo`. Abre com os números certos? ____

<details><summary>Consultar dica</summary>

Compara `antes` com os dois comandos iniciais, escritos por extenso. No cofre, quantas listas há se escreveres `[3, 1, 4]` duas vezes?

<details><summary>Ver solução</summary>

Com o alias obténs `True`, `False` e 1 lista. Com a cópia obténs `False`, `True` e 2 listas.

```python
comandos = ["abrir", "editar"]
antes = comandos[:]
comandos.append("guardar")
assert antes == ["abrir", "editar"]
```

Com `antes = comandos`, o `assert` falha. A seta de `antes` tem de apontar para outra lista, para o estado guardado não mudar com o atual.

O cofre não abre. A tentativa tem os mesmos números, mas é outra lista. Para comparar valores usa `==`. Guarda `is` para `None` e para saber se dois nomes partilham uma lista.

</details>

</details>

## 3. Segue a lista para dentro da função · 10 min

Numa chamada, o parâmetro recebe a seta do argumento. Uma atribuição ao parâmetro muda só a seta dele. Uma alteração à lista vê-se em todos os nomes que lhe apontam. As listas são **mutáveis**. Os números e os textos são **imutáveis**, ou seja, nunca mudam.

Prevê as duas mochilas de cada linha e executa `mochila.py`.

| Chamada | Na função | Depois da chamada |
| --- | --- | --- |
| `juntar_a(mochila, "mapa")` | | |
| `juntar_b(mochila, "remo")` | | |
| `juntar_c(mochila, "lupa")` | | |
| `subir(nivel)` | | |

1. Com **Caixas** à vista, avança com **Alt+R** e **Alt+→**. Quantas listas há quando chegas ao `print` de cada função? a ____ b ____ c ____
2. Por que razão `+=` muda a mochila e não muda o nível?

___

3. Escreve `com_objeto(mochila, objeto)`, que devolve uma lista **nova** com o objeto no fim. Em `test_mochila.py`, testa duas coisas, o resultado e a mochila original. Inclui uma mochila vazia.

<details><summary>Consultar dica</summary>

Em cada função, pergunta se a linha altera a lista ou se dá outra seta ao parâmetro. Para `com_objeto`, uma das três funções já cria a lista certa. O que lhe falta para a entregar?

<details><summary>Ver solução</summary>

O programa mostra estas linhas.

```text
a na função ['corda', 'mapa']
a depois ['corda', 'mapa']
b na função ['corda', 'mapa', 'remo']
b depois ['corda', 'mapa']
c na função ['corda', 'mapa', 'lupa']
c depois ['corda', 'mapa', 'lupa']
nível na função 2
nível depois 1
```

Há 1, 2 e 1 listas. Em `juntar_b`, o `+` cria uma segunda lista e a atribuição aponta o parâmetro para ela. A mochila de quem chamou fica igual e o remo perde-se no fim da chamada.

Numa lista, `+=` altera a própria lista, tal como `append`. Um número não pode mudar. Por isso, `nivel += 1` aponta o nome local para outro número.

```python
def com_objeto(mochila, objeto):
  """Devolve uma lista nova com o objeto no fim."""
  return mochila + [objeto]
```

```python
from mochila import com_objeto


def test_objeto_no_fim():
  assert com_objeto(["corda"], "mapa") == ["corda", "mapa"]


def test_mochila_vazia():
  assert com_objeto([], "mapa") == ["mapa"]


def test_nao_altera():
  mochila = ["corda"]
  com_objeto(mochila, "mapa")
  assert mochila == ["corda"]
```

Uma versão com `mochila.append(objeto)` e `return mochila` passa nos dois primeiros testes. Só o terceiro a apanha.

</details>

</details>

## 4. Altera ou devolve? · 5 min

Segue esta regra nas tuas funções. Ou **alteram** a lista que recebem e não devolvem nada, ou **devolvem** uma lista nova e deixam a recebida como estava. A docstring diz qual.

Executa `fila.py` e experimenta na consola. Sem índice, `pop()` retira o último elemento.

| Chamada | Altera `fila`? | O que devolve |
| --- | --- | --- |
| `sorted(fila)` | | |
| `fila.sort()` | | |
| `fila[1:]` | | |
| `fila.pop()` | | |
| `dar_prioridade(fila, "Eva")` | | |

Corrige a função que não cumpre a docstring. O que fica em `fila` depois de `fila = fila.sort()`? ____

<details><summary>Consultar dica</summary>

Consulta `fila` depois de cada chamada. Se a consola não mostrar nada, a chamada devolveu `None`. Para a correção, recorda que `+` cria uma lista nova.

<details><summary>Ver solução</summary>

`sorted(fila)` e `fila[1:]` devolvem listas novas e não alteram a fila. `fila.sort()` altera-a e devolve `None`. Por isso, `fila = fila.sort()` deixa `None` em `fila` e perdes a lista.

`fila.pop()` altera a fila e devolve o elemento que retirou. Não há confusão, porque não devolve a lista.

`dar_prioridade` faz as duas coisas com a mesma lista. Altera a fila recebida e devolve-a como se fosse nova.

```python
def dar_prioridade(fila, nome):
  """Devolve uma lista nova com a pessoa em primeiro lugar."""
  return [nome] + fila
```

</details>

</details>

## 5. Apanha o erro que dois testes escondem · 10 min

Em `podio.py`, as duas listas seguem a mesma ordem. O primeiro tempo é da primeira pessoa. Executa. De quem são os 48 segundos, segundo o programa? ____ E segundo as listas? ____

Os dois testes de `test_podio.py` passam, mas `test_nao_altera` devia apanhar este erro.

1. Muda `test_tres_melhores` para `ver_tres_melhores` e corre os testes. O que aconteceu a `test_nao_altera`? ____________ Repõe o nome.
2. Desenha a lista `tempos` antes e depois do primeiro teste. Como é que um teste estraga o outro?

___

3. Muda os testes para cada um criar a sua própria lista. Vê um deles falhar, corrige a função e repete. Junta um teste com menos de três tempos.
4. Alguém escreveu `antes = tempos`, sem `[:]`, em `test_nao_altera`. O `assert` ainda pode falhar? ____ Porquê? ____________________

<details><summary>Consultar dica</summary>

O pytest corre os testes de cima para baixo, no mesmo programa. Uma lista criada fora das funções continua a existir de um teste para o outro. Em que ordem está ela quando o segundo teste a copia?

<details><summary>Ver solução</summary>

O programa dá os 48 segundos a Ana, mas pertencem a Rui. `podio` ordenou a lista dos tempos e a dos nomes ficou como estava.

O primeiro teste deixa a lista partilhada já ordenada. Quando `test_nao_altera` a copia, voltar a ordenar não muda nada e o teste passa. Sozinho, falha.

```python
def podio(tempos):
  """Devolve uma lista nova com os três melhores tempos."""
  return sorted(tempos)[:3]
```

```python
from podio import podio


def test_tres_melhores():
  assert podio([52, 48, 55, 50]) == [48, 50, 52]


def test_nao_altera():
  tempos = [52, 48, 55, 50]
  podio(tempos)
  assert tempos == [52, 48, 55, 50]


def test_dois_tempos():
  assert podio([52, 48]) == [48, 52]
```

Com a função inicial, só falha `test_nao_altera`. Os testes do resultado passam, porque os tempos devolvidos estão certos.

Com `antes = tempos`, há dois nomes para a mesma lista. Compará-la consigo própria dá sempre `True`, por mais que a função a altere.

</details>

</details>

## 6. Guarda versões numa pilha · 10 min

Numa **pilha**, o último a entrar é o primeiro a sair. `append` põe um elemento no topo e `pop()` retira-o. Em `historico.py`, a pilha recebe os comandos antes de cada alteração.

Desenha a memória e prevê a linha `Versões`. Executa. Quantas listas de comandos distintas há em **Caixas**, sem contar a pilha? ____

1. `guardar(comandos, pilha)` deve pôr na pilha uma **cópia** dos comandos. Corrige-a com a ajuda de `test_historico.py`.
2. `desfazer(pilha)` retira a última versão e devolve-a. Se não houver versões, devolve `None`. Escreve o corpo.
3. Testa a pilha vazia, com `is None`. Testa também uma pilha com duas versões diferentes e desfaz duas vezes.

Que erro em `desfazer` escapa se só testares com uma versão guardada?

___

<details><summary>Consultar dica</summary>

Segue as setas que saem da pilha. Quantas chegam à mesma lista? Em `desfazer`, uma pilha vazia conta como falsa. O que faz `pop()` nesse caso?

<details><summary>Ver solução</summary>

A linha `Versões` mostra três vezes a lista completa. Há uma só lista de comandos. A pilha tem três setas para ela.

```python
def guardar(comandos, pilha):
  """Põe no topo da pilha uma cópia dos comandos."""
  pilha.append(comandos[:])


def desfazer(pilha):
  """Retira a última versão guardada e devolve-a. Sem versões, devolve None."""
  if not pilha:
    return None
  return pilha.pop()
```

```python
def test_pilha_vazia():
  assert desfazer([]) is None


def test_duas_versoes():
  pilha = [["abrir"], ["abrir", "editar"]]
  assert desfazer(pilha) == ["abrir", "editar"]
  assert desfazer(pilha) == ["abrir"]
  assert pilha == []
```

Agora aparece `Versões [[], ['abrir'], ['abrir', 'editar']]`. Com uma só versão, `pop(0)` e `pop()` retiram o mesmo elemento. Só `test_duas_versoes` os distingue. Sem o `if`, `pop()` numa pilha vazia dá `IndexError`.

</details>

</details>

## 7. Corrige uma mesa que se lembra · 5 min

Sem o segundo argumento, `reservar` devia começar uma mesa vazia. Prevê o que mostra `mesas.py` e executa.

___

1. O teste de `test_mesas.py` passa. Junta por baixo outro que falhe.
2. O Python cria o valor por omissão **uma só vez**, quando lê o `def`. Usa `mesa=None` e cria a lista no corpo da função, se `mesa` for `None`.
3. Testa se a mesa de quem chama fica intacta. Cumpre a docstring.

<details><summary>Consultar dica</summary>

Quantas vezes corre a linha do `def`? E o corpo? Para o último passo, procura a linha que altera a lista recebida e recorda a regra do exercício 4.

<details><summary>Ver solução</summary>

O programa mostra `['Ana']`, `['Ana', 'Rui']` e `['Gil', 'Eva']`. As duas primeiras chamadas usam a mesma lista, criada com a função.

```python
def reservar(nome, mesa=None):
  """Devolve uma lista nova com quem já está na mesa e mais esta pessoa."""
  if mesa is None:
    mesa = []
  return mesa + [nome]
```

```python
def test_outra_mesa_nova():
  assert reservar("Rui") == ["Rui"]


def test_mesa_intacta():
  mesa = ["Gil"]
  assert reservar("Eva", mesa) == ["Gil", "Eva"]
  assert mesa == ["Gil"]
```

Se só usares `None` e mantiveres o `append`, `test_mesa_intacta` continua a falhar. Se só trocares o `append` pelo `+`, os três testes passam, porque já nada altera a lista criada no `def`. Mesmo assim, prefere `None`. Com `mesa=[]`, o erro volta se alguém repuser o `append`.

</details>

</details>

## 8. Conta as listas de um tabuleiro · 10 min

`[0] * 3` dá `[0, 0, 0]`. Um tabuleiro é uma lista de linhas. Carrega em **Reiniciar**, para começares sem variáveis. Com **Caixas** à vista, escreve uma linha de cada vez na consola.

```python
>>> import copy
>>> a = [[0] * 3] * 3
>>> b = [[0] * 3 for i in range(3)]
>>> c = b[:]
>>> d = copy.deepcopy(b)
```

| Tabuleiro | Listas novas previstas | Listas novas em **Caixas** |
| --- | --- | --- |
| `a` | | |
| `b` | | |
| `c` | | |
| `d` | | |

`c` é uma **cópia superficial**, só da lista de fora. `d` é uma **cópia profunda**, com cópias das linhas. Que casas mudam, e em que tabuleiros?

| Instrução | Previsão | Resultado |
| --- | --- | --- |
| `a[0][1] = 5` | | |
| `b[0][1] = 5` | | |
| `b[2] = [7, 7, 7]` | | |

Num ficheiro novo, `tabuleiro.py`, escreve `marcar(tabuleiro, linha, coluna, valor)`, que devolve um tabuleiro novo com essa casa alterada. Testa o resultado e o original. Qual destes testes passa mesmo com uma cópia superficial? ____________

<details><summary>Consultar dica</summary>

Quantas vezes é calculado `[0] * 3` em cada linha? O `*` de fora repete setas e não listas. Para as instruções, segue a seta da linha e pergunta quem mais aponta para ela.

<details><summary>Ver solução</summary>

Aparecem 2, 4, 1 e 4 listas novas. Em `a`, as três setas vão para a mesma linha. `c` tem uma lista de fora nova e as linhas de `b`.

A primeira instrução muda a coluna 1 inteira de `a`. A segunda muda a mesma casa em `b` e em `c`. A terceira só muda `b`, porque troca uma seta da lista de fora, que `c` não partilha. `d` nunca muda.

```python
import copy


def marcar(tabuleiro, linha, coluna, valor):
  """Devolve um tabuleiro novo com essa casa alterada."""
  novo = copy.deepcopy(tabuleiro)
  novo[linha][coluna] = valor
  return novo
```

```python
from tabuleiro import marcar


def test_casa_alterada():
  assert marcar([[0, 0], [0, 0]], 0, 1, 5) == [[0, 5], [0, 0]]


def test_nao_altera():
  tabuleiro = [[0, 0], [0, 0]]
  marcar(tabuleiro, 0, 1, 5)
  assert tabuleiro == [[0, 0], [0, 0]]
```

Com `novo = tabuleiro[:]`, o teste do resultado passa e `test_nao_altera` falha. `[fila[:] for fila in tabuleiro]` também serve, porque copia cada linha.

</details>

</details>

## 9. Recua e avança num navegador · 10 min

Desfazer e refazer usam duas pilhas. Num navegador, `anteriores` guarda as páginas para onde podes recuar e `seguintes` aquelas para onde podes avançar. Abrir uma página nova esvazia `seguintes`.

Começas na página A, com as pilhas vazias. Preenche a tabela antes de abrires `navegador.py`.

| Ação | No ecrã | anteriores | seguintes |
| --- | --- | --- | --- |
| abrir B | | | |
| abrir C | | | |
| recuar | | | |
| recuar | | | |
| avançar | | | |
| abrir D | | | |
| avançar | | | |

Tal como `pop`, estas funções alteram as pilhas e devolvem outra coisa, a página que fica no ecrã.

1. Uma das duas funções tem um erro. Em `test_navegador.py`, transforma linhas da tabela em testes até um falhar. Verifica a página e as duas pilhas. Que linha revelou o erro? ____________
2. Corrige o erro. O método `clear()` esvazia uma lista.
3. Escreve e testa `avancar(atual, anteriores, seguintes)`. Sem páginas seguintes, nada muda.

O que fazia a linha errada à seta do parâmetro?

___

<details><summary>Consultar dica</summary>

Ao recuar, a página do ecrã não se perde. Passa para o topo de `seguintes`. Para o erro, compara as linhas de cada função com `juntar_a` e `juntar_b` do exercício 3.

<details><summary>Ver solução</summary>

Estas são as linhas da tabela.

```text
B  ['A']       []
C  ['A', 'B']  []
B  ['A']       ['C']
A  []          ['C', 'B']
B  ['A']       ['C']
D  ['A', 'B']  []
D  ['A', 'B']  []
```

A linha `abrir D` revela o erro, se começares com C em `seguintes`. Em `abrir`, `seguintes = []` aponta o parâmetro para uma lista nova. A pilha de quem chamou continua com a página C. Um teste que só verifique a página e `anteriores` passa.

```python
def abrir(nova, atual, anteriores, seguintes):
  """Abre uma página nova. Devolve a página que fica no ecrã."""
  anteriores.append(atual)
  seguintes.clear()
  return nova


def avancar(atual, anteriores, seguintes):
  """Avança uma página, se existir. Devolve a página que fica no ecrã."""
  if not seguintes:
    return atual
  anteriores.append(atual)
  return seguintes.pop()
```

```python
from navegador import abrir, avancar, recuar


def test_abrir():
  anteriores = ["A"]
  seguintes = ["C"]
  assert abrir("D", "B", anteriores, seguintes) == "D"
  assert anteriores == ["A", "B"]
  assert seguintes == []


def test_recuar():
  anteriores = ["A", "B"]
  seguintes = []
  assert recuar("C", anteriores, seguintes) == "B"
  assert anteriores == ["A"]
  assert seguintes == ["C"]


def test_recuar_na_primeira_pagina():
  seguintes = ["B"]
  assert recuar("A", [], seguintes) == "A"
  assert seguintes == ["B"]


def test_avancar():
  anteriores = []
  seguintes = ["C", "B"]
  assert avancar("A", anteriores, seguintes) == "B"
  assert anteriores == ["A"]
  assert seguintes == ["C"]


def test_avancar_na_ultima_pagina():
  anteriores = ["A"]
  assert avancar("B", anteriores, []) == "B"
  assert anteriores == ["A"]
```

</details>

</details>

## 10. Programa um letreiro com Desfazer · 20 min

Um letreiro tem 3 linhas de 5 luzes. `#` é uma luz acesa e `.` é uma luz apagada. O programa mostra o letreiro e lê comandos até receber `fim`.

```text
.....
.....
.....
Comando? linha 1
#####
.....
.....
Comando? coluna 5
#####
....#
....#
Comando? desfazer
#####
.....
.....
Comando? linha 0
Comando inválido
Comando? fim
```

- `linha n` e `coluna n` acendem uma linha ou uma coluna inteira. Contam a partir de 1.
- `desfazer` e `refazer` andam uma alteração para trás ou para a frente. Se não houver nenhuma, o letreiro aparece igual.
- Acender luzes esvazia o que havia para refazer.
- Um comando inválido não altera nada, nem o que havia para refazer.
- As mesmas funções têm de servir para letreiros de outros tamanhos.

Escolhe os nomes dos ficheiros. Só o programa principal usa `input` e `print`. Decide primeiro que funções alteram o que recebem e quais devolvem um valor novo.

| Função e parâmetros | Altera ou devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Pelo menos um tem de falhar se duas versões partilharem uma linha de luzes.

No exemplo, por que não basta apagar a coluna 5 para a desfazer? Que comando inválido acendia luzes sem dar erro, se não o recusasses?

___

- [ ] Experimentei três comandos, quatro `desfazer` e quatro `refazer`.
- [ ] Experimentei um comando inválido entre `desfazer` e `refazer`.

<details><summary>Consultar dica</summary>

Se a função que acende luzes devolver um letreiro novo, a versão anterior fica intacta e pode ir para a pilha. Desfazer e refazer fazem o mesmo com as pilhas trocadas. Uma só função pode servir para os dois. Para os comandos inválidos, recorda o que significa o índice -1.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `letreiro.py`.

```python
import copy


def novo(linhas, colunas):
  """Devolve um letreiro com as luzes todas apagadas."""
  return [["."] * colunas for i in range(linhas)]


def em_texto(letreiro):
  """Devolve o letreiro num só texto, com uma linha por baixo da outra."""
  return "\n".join(["".join(linha) for linha in letreiro])


def valido(comando, letreiro):
  """Diz se o comando acende uma linha ou uma coluna que existe."""
  partes = comando.split()
  if len(partes) != 2 or not partes[1].isdigit():
    return False
  numero = int(partes[1])
  if partes[0] == "linha":
    return 1 <= numero <= len(letreiro)
  return partes[0] == "coluna" and 1 <= numero <= len(letreiro[0])


def acender(comando, letreiro):
  """Devolve um letreiro novo com a linha ou a coluna acesa."""
  partes = comando.split()
  posicao = int(partes[1]) - 1
  depois = copy.deepcopy(letreiro)
  if partes[0] == "linha":
    depois[posicao] = ["#"] * len(depois[posicao])
  else:
    for linha in depois:
      linha[posicao] = "#"
  return depois


def trocar_versao(letreiro, origem, destino):
  """Põe o letreiro em destino e devolve a última versão de origem."""
  if not origem:
    return letreiro
  destino.append(letreiro)
  return origem.pop()


def executar(comando, letreiro, anteriores, seguintes):
  """Altera as pilhas. Devolve o letreiro a mostrar ou None, se for inválido."""
  if comando == "desfazer":
    return trocar_versao(letreiro, anteriores, seguintes)
  if comando == "refazer":
    return trocar_versao(letreiro, seguintes, anteriores)
  if not valido(comando, letreiro):
    return None
  anteriores.append(letreiro)
  seguintes.clear()
  return acender(comando, letreiro)


if __name__ == "__main__":
  letreiro = novo(3, 5)
  anteriores = []
  seguintes = []
  print(em_texto(letreiro))
  comando = input("Comando? ").strip()
  while comando != "fim":
    resultado = executar(comando, letreiro, anteriores, seguintes)
    if resultado is None:
      print("Comando inválido")
    else:
      letreiro = resultado
      print(em_texto(letreiro))
    comando = input("Comando? ").strip()
```

Estes são os testes, em `test_letreiro.py`.

```python
from letreiro import acender, em_texto, executar, novo, valido


def test_em_texto():
  assert em_texto([["#", "."], [".", "."], [".", "#"]]) == "#.\n..\n.#"


def test_novo():
  letreiro = novo(2, 3)
  letreiro[0][0] = "#"
  assert letreiro == [["#", ".", "."], [".", ".", "."]]


def test_limites():
  letreiro = novo(2, 3)
  assert valido("linha 1", letreiro)
  assert valido("linha 2", letreiro)
  assert valido("coluna 1", letreiro)
  assert valido("coluna 3", letreiro)
  assert valido("coluna 1", novo(1, 1))


def test_fora_dos_limites():
  letreiro = novo(2, 3)
  assert not valido("linha 0", letreiro)
  assert not valido("linha 3", letreiro)
  assert not valido("coluna 0", letreiro)
  assert not valido("coluna 4", letreiro)


def test_comandos_mal_escritos():
  letreiro = novo(2, 3)
  assert not valido("", letreiro)
  assert not valido("linha", letreiro)
  assert not valido("linha um", letreiro)
  assert not valido("linha 1 2", letreiro)
  assert not valido("apagar 1", letreiro)


def test_acender_linha():
  assert acender("linha 2", novo(2, 3)) == [[".", ".", "."], ["#", "#", "#"]]


def test_acender_coluna():
  assert acender("coluna 1", novo(2, 3)) == [["#", ".", "."], ["#", ".", "."]]


def test_linha_nao_altera():
  letreiro = novo(2, 2)
  acender("linha 1", letreiro)
  assert letreiro == novo(2, 2)


def test_coluna_nao_altera():
  letreiro = novo(2, 2)
  acender("coluna 1", letreiro)
  assert letreiro == novo(2, 2)


def test_desfazer_e_refazer():
  anteriores = []
  seguintes = []
  inicio = novo(2, 2)
  meio = executar("linha 1", inicio, anteriores, seguintes)
  fim = executar("coluna 1", meio, anteriores, seguintes)
  assert fim == [["#", "#"], ["#", "."]]
  assert executar("desfazer", fim, anteriores, seguintes) == meio
  assert executar("desfazer", meio, anteriores, seguintes) == inicio
  assert executar("refazer", inicio, anteriores, seguintes) == meio
  assert executar("refazer", meio, anteriores, seguintes) == fim
  assert anteriores == [inicio, meio]
  assert seguintes == []


def test_nada_para_desfazer_ou_refazer():
  letreiro = novo(2, 2)
  anteriores = []
  seguintes = []
  assert executar("desfazer", letreiro, anteriores, seguintes) == letreiro
  assert executar("refazer", letreiro, anteriores, seguintes) == letreiro
  assert anteriores == []
  assert seguintes == []


def test_acender_esvazia_seguintes():
  seguintes = [novo(2, 2)]
  executar("linha 1", novo(2, 2), [], seguintes)
  assert seguintes == []


def test_invalido_conserva_as_pilhas():
  anteriores = [novo(2, 2)]
  seguintes = [novo(2, 2)]
  assert executar("linha 3", novo(2, 2), anteriores, seguintes) is None
  assert len(anteriores) == 1
  assert len(seguintes) == 1
```

A última luz da primeira linha já estava acesa antes de `coluna 5`. Apagar a coluna apagava-a também. O letreiro atual não diz que luzes já estavam acesas. Por isso, guardas a versão anterior. `linha 0` acendia a última linha, porque a posição passava a -1. O mesmo acontecia com `coluna 0`.

Se `acender` usasse `letreiro[:]`, `linha` continuava certa, porque troca a linha inteira. `coluna` altera as linhas partilhadas e `test_coluna_nao_altera` falhava. Um letreiro criado com `[["."] * colunas] * linhas` falha em `test_novo`.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Descobre quando falta a cópia · 10 min

A docstring de `substituir`, em `equipa.py`, promete uma lista nova. Os três testes de `test_equipa.py` passam. Um deles confirma até que a equipa recebida não muda. Mesmo assim, há chamadas em que a lista devolvida **é** a recebida.

1. Descobre uma dessas chamadas. Na consola, altera a equipa nova e mostra que estragaste a antiga.
2. Transforma a experiência num teste. `a is not b` diz se são duas listas diferentes. Corrige a função.

Por que passa `test_quem_sai_nao_joga` na versão inicial?

___

<details><summary>Consultar dica</summary>

Quantos `return` tem a função? Para cada um, desenha a lista que sai. Que teste verifica a independência e por qual `return` passa?

<details><summary>Ver solução</summary>

Se quem sai não está na equipa, a função devolve a própria lista recebida.

```python
>>> antiga = ["Ana", "Rui"]
>>> nova = substituir(antiga, "Gil", "Eva")
>>> nova.append("Ivo")
>>> antiga
```

A consola mostra `['Ana', 'Rui', 'Ivo']`.

```python
def substituir(equipa, sai, entra):
  """Devolve uma lista nova em que uma pessoa ocupa o lugar de outra."""
  nova = equipa[:]
  if sai in nova:
    nova[nova.index(sai)] = entra
  return nova
```

```python
def test_lista_nova_sem_troca():
  antiga = ["Ana", "Rui"]
  nova = substituir(antiga, "Gil", "Eva")
  nova.append("Ivo")
  assert antiga == ["Ana", "Rui"]
```

`test_quem_sai_nao_joga` usa `==`, que só compara os elementos. Também podias escrever `assert nova is not antiga`. `test_nao_altera` só passa pelo último `return`.

</details>

</details>

### B. Copia só a linha que mudou · 10 min

Num tabuleiro de 100 por 100, `copy.deepcopy` cria 101 listas em cada jogada, mas só uma linha muda.

Em `tabuleiro.py`, escreve `marcar_leve`, com os parâmetros e o resultado de `marcar`. Cria só **duas** listas novas. Repete os testes do exercício 8 com esta função. Junta um que verifique, com `is` e `is not`, que linhas são partilhadas.

Na consola, marca uma casa num tabuleiro de 3 por 3 e conta as listas em **Caixas**. Antes ____ Depois ____

Que regra têm de cumprir todas as funções que usam estes tabuleiros?

___

<details><summary>Consultar dica</summary>

Começa com uma cópia superficial. Que linha não pode continuar partilhada? Troca-a por uma cópia antes de alterares a casa.

<details><summary>Ver solução</summary>

```python
def marcar_leve(tabuleiro, linha, coluna, valor):
  """Devolve um tabuleiro novo, que partilha as linhas sem alterações."""
  novo = tabuleiro[:]
  novo[linha] = tabuleiro[linha][:]
  novo[linha][coluna] = valor
  return novo
```

```python
from tabuleiro import marcar_leve


def test_casa_alterada():
  assert marcar_leve([[0, 0], [0, 0]], 0, 1, 5) == [[0, 5], [0, 0]]


def test_nao_altera():
  tabuleiro = [[0, 0], [0, 0]]
  marcar_leve(tabuleiro, 0, 1, 5)
  assert tabuleiro == [[0, 0], [0, 0]]


def test_so_copia_uma_linha():
  tabuleiro = [[0, 0], [0, 0]]
  novo = marcar_leve(tabuleiro, 0, 1, 5)
  assert novo[1] is tabuleiro[1]
  assert novo[0] is not tabuleiro[0]
```

Há 4 listas antes e 6 depois. Nenhuma função pode alterar uma linha de um tabuleiro que já existe. Uma atribuição como `novo[1][0] = 9` mudava também o tabuleiro antigo.

</details>

</details>

### C. Confere os parênteses · 15 min

Num programa, cada parêntese fecha o último que ficou aberto. Uma pilha guarda os que ainda estão abertos.

Em `parenteses.py`, escreve `equilibrado(texto)`, que diz se `()`, `[]` e `{}` estão bem fechados. Os outros caracteres não contam. Segue primeiro a pilha no papel.

| Texto | Esperado | Erro que o teste revela |
| --- | --- | --- |
| `v[f(1)]` | | |
| `([)]` | | |
| `(()` | | |
| `())` | | |
| | | |

Alguém contou quantos abrem e quantos fecham de cada tipo. Que linha da tabela mostra que não chega? ____

<details><summary>Consultar dica</summary>

Quando aparece um parêntese que fecha, retira o topo da pilha e verifica se são do mesmo tipo. Com `"([{"` e `")]}"`, o tipo é a posição que `find` devolve. O que deve estar na pilha no fim do texto?

<details><summary>Ver solução</summary>

Só o primeiro texto está equilibrado. O segundo tem um parêntese de cada tipo a abrir e a fechar, e por isso engana as contagens.

```python
def equilibrado(texto):
  """Diz se cada parêntese fecha o último que ficou aberto."""
  abertos = []
  for c in texto:
    if c in "([{":
      abertos.append(c)
    elif c in ")]}":
      if not abertos:
        return False
      if "([{".find(abertos.pop()) != ")]}".find(c):
        return False
  return not abertos
```

```python
from parenteses import equilibrado


def test_encaixados():
  assert equilibrado("v[f(1)]")


def test_cruzados():
  assert not equilibrado("([)]")


def test_tipos_diferentes():
  assert not equilibrado("(]")
  assert not equilibrado("[)")


def test_um_por_fechar():
  assert not equilibrado("(()")


def test_um_a_mais():
  assert not equilibrado("())")


def test_chavetas():
  assert equilibrado("{x}")


def test_sem_parenteses():
  assert equilibrado("")
```

Sem `if not abertos`, `"())"` dá `IndexError`. Se a função acabasse com `return True`, `"(()"` seria aceite.

</details>

</details>
