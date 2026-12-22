# 15 · Ordenação por seleção e complexidade algorítmica

*Semana 08 · Aula A · 90 min*

Já ordenaste muitas listas com `sorted`. Hoje vais escrever as tuas ordenações, descobrir por que razão algumas parecem certas e contar o trabalho que fazem. Essa conta diz-te, antes de executares, se um programa aguenta dez vezes mais dados.

Clica em **Começar**. Abre os ficheiros desta aula em `semana08/a`. Vais precisar de papel e lápis. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Ordena no papel · 5 min

Cada par `(tempo, nome)` é uma chegada. A **ordenação por seleção** procura o menor par da zona por ordenar e troca-o com o primeiro dessa zona. Na volta seguinte, a zona começa uma posição à frente.

| Volta | Lista no fim da volta |
| --- | --- |
| início | `[(9, "Bia"), (8, "Rui"), (8, "Ana"), (7, "Eva")]` |
| 1 | |
| 2 | |
| 3 | |

Completa. Depois de `k` voltas, os primeiros `k` pares ______________________________

Alguém faz a troca com o **primeiro menor que encontra** e passa à volta seguinte. Que lista obtém no fim?

___

<details><summary>Consultar dica</summary>

Num empate no tempo, decide o nome. Na frase, dizer que estão por ordem não chega. Compara-os também com os pares que faltam. Algum deles ainda pode mudar de lugar?

<details><summary>Ver solução</summary>

```text
1  [(7, "Eva"), (8, "Rui"), (8, "Ana"), (9, "Bia")]
2  [(7, "Eva"), (8, "Ana"), (8, "Rui"), (9, "Bia")]
3  igual
```

Depois de `k` voltas, os primeiros `k` pares são os `k` menores de toda a lista, por ordem, e já não mudam de lugar. Ao fim de três voltas sobra um par, que só pode ser o maior.

Com o primeiro menor, obtém `[(8, "Rui"), (8, "Ana"), (7, "Eva"), (9, "Bia")]`. Na primeira volta, 8 é menor do que 9 e a procura acaba antes de chegar ao 7. Para saberes qual é o menor, tens de ver a zona toda.

</details>

</details>

## 2. Completa a seleção · 10 min

Em `ordenacao.py`, `ordenar(pares)` devolve uma lista nova. Falta a procura.

1. Em `test_ordenacao.py`, testa uma lista vazia, uma com pares repetidos e outra à tua escolha. Obtém o valor esperado com `sorted`. Que erro revela a tua lista? ____________________
2. Completa a função. `menor` guarda a **posição** do menor par visto até aí.
3. Um **invariante** é uma frase verdadeira no fim de todas as voltas, como a do exercício 1. Escreve-o com um `assert`, no fim do corpo do ciclo de fora. Compara uma fatia de `a` com uma de `sorted(pares)`.
4. Esquece o último par, com `range(i + 1, len(a) - 1)`. Em que volta para o programa? ____ Repõe.

Alguém escreveu `assert a[:i + 1] == sorted(a[:i + 1])`. Este `assert` apanhava o erro do passo 4? Porquê?

___

<details><summary>Consultar dica</summary>

A zona por ordenar começa em `i`, e o par dessa posição já está em `menor`. Em que posição começa a procura? No fim da volta `i`, quantos pares estão arrumados? Se te perderes, segue uma volta com **Alt+R** e **Caixas**. Na última pergunta, o `assert` olha para os pares que ainda faltam ordenar?

<details><summary>Ver solução</summary>

```python
def ordenar(pares):
  """Devolve uma lista nova com os pares por ordem crescente."""
  a = pares[:]
  for i in range(len(a) - 1):
    menor = i
    for j in range(i + 1, len(a)):
      if a[j] < a[menor]:
        menor = j
    a[i], a[menor] = a[menor], a[i]
    assert a[:i + 1] == sorted(pares)[:i + 1]
  return a
```

```python
def test_vazia():
  assert ordenar([]) == []


def test_pares_repetidos():
  pares = [(8, "Rui"), (7, "Eva"), (8, "Rui"), (8, "Ana")]
  assert ordenar(pares) == sorted(pares)


def test_menor_no_fim():
  pares = [(9, "Bia"), (8, "Rui"), (8, "Ana"), (7, "Eva")]
  assert ordenar(pares) == sorted(pares)
```

O último teste usa a lista do exercício 1. Apanha quem faça a troca com o primeiro menor que encontra. O dos pares repetidos não apanha esse erro.

A troca precisa de duas posições. Se `menor` guardasse o par, não sabias onde pôr o outro.

No passo 4, o programa para na primeira volta com `AssertionError`. O par com o tempo 1 está no fim e ninguém o viu. O outro `assert` não avisava. Os pares do início estão por ordem, mas não são os menores. O programa acabava com o 1 em último lugar.

Este `assert` ordena a lista em cada volta e torna a função mais lenta. Serve enquanto a escreves. Depois podes retirá-lo.

</details>

</details>

## 3. Apanha quatro ordenações erradas · 15 min

As quatro funções de `versoes.py` estão erradas. Mesmo assim, todas passam em `test_versoes.py`, que experimenta cada uma com 27 listas. Lê o código e encontra, para cada versão, a lista **mais curta** com um resultado errado.

| Versão | Lista | Valor ou erro |
| --- | --- | --- |
| a | | |
| b | | |
| c | | |
| d | | |

1. Em `confirmar`, muda só a linha do `assert`, para comparar com `sorted`. Que versões falham agora? ____________
2. Muda também as listas de `confirmar`, até falharem os quatro testes.
3. Em que volta deixa de ser verdadeiro o invariante do exercício 2, em `ordenar_a([1, 2, 3, 4])`? ____
4. Corrige as quatro versões e repete os testes.

Por que nunca falha `em_ordem` com a versão b, seja qual for a lista?

___

<details><summary>Consultar dica</summary>

Segue cada versão com listas de um, de dois, de três e de quatro números. Experimenta números iguais e negativos. Na versão b, escreve no papel o que fica em cada posição depois de cada uma das duas linhas da troca.

<details><summary>Ver solução</summary>

Estas listas são possíveis.

```text
a  [1, 2, 3, 4]  [1, 3, 2, 4]
b  [2, 1]        [1, 1]
c  [1, 1]        [1]
d  [-1]          ValueError
```

Na versão a, a procura começa sempre em 1. Só faz diferença na terceira volta, quando já há dois números arrumados. O número da posição 1 volta a entrar na procura e sai do seu lugar. Com três números só há duas voltas e o erro não aparece. O invariante deixa de ser verdadeiro na volta 3.

Na b, a primeira linha apaga `a[i]` antes de alguém o guardar. O menor fica nas duas posições. Na c, a compreensão retira todas as cópias do menor. Na d, o maior começa em 0. Quando só restam negativos, `remove(0)` não encontra nenhum 0.

No passo 1 falham b e c. Com estas listas falham as quatro, porque há quatro números, repetições e negativos.

```python
def confirmar(ordenar):
  """Experimenta uma das versões com 81 listas."""
  for x in range(-1, 2):
    for y in range(-1, 2):
      for z in range(-1, 2):
        for w in range(-1, 2):
          lista = [x, y, z, w]
          assert ordenar(lista) == sorted(lista)
```

Estas são as linhas corrigidas.

```text
a  for j in range(i + 1, len(a)):
b  a[i], a[menor] = a[menor], a[i]
c  resto.remove(menor)
d  maior = resto[0]
```

Na versão b, cada posição recebe o menor dos números que restam. O resultado está sempre por ordem, mas perdeu números. Testar uma ordenação exige duas perguntas. Está por ordem? Tem os mesmos elementos? `sorted` responde às duas. `Counter(lista) == Counter(ordenar(lista))` responde à segunda. Nenhuma delas diz se a função alterou a lista recebida. Para isso serve um teste como `test_preserva_entrada`, do exercício 2.

</details>

</details>

## 4. Conta as comparações · 10 min

Abre `ordenacao.py` e usa **Contar**. Na margem, lê quantas vezes correu a linha que compara dois pares. Muda `n` e prevê as duas últimas linhas da tabela.

| n | Comparações | Quantas vezes mais do que na linha anterior |
| --- | --- | --- |
| 5 | | - |
| 10 | | |
| 20 | | |
| 40 | | |

1. Usa `range(n)` em `chegadas`, para a lista já estar por ordem. O número de comparações muda? ____ Porquê? ____________________
2. Com 5 pares, as voltas fazem 4 + 3 + 2 + 1 comparações. Por baixo, escreve a mesma soma ao contrário, 1 + 2 + 3 + 4. Soma cada coluna. Quantas colunas há e quanto dá cada uma? ____________
3. Escreve a expressão que dá o número de comparações para `n` pares. ____________________ Confirma-a com a tabela. Quantas são para 1000 pares? ____________

<details><summary>Consultar dica</summary>

A linha da comparação está dentro de dois ciclos. A condição pode impedi-la de correr? No passo 2, as duas somas juntas contam cada comparação duas vezes. Experimenta também com 6 pares.

<details><summary>Ver solução</summary>

Obténs 10, 45, 190 e 780 comparações. São 4.5, 4.2 e 4.1 vezes mais do que na linha anterior, cada vez mais perto de 4.

A ordem inicial não muda este número. A procura vê sempre a zona toda, porque só no fim sabe qual é o menor. Só muda a contagem de `menor = j`, que passa a 0.

Com 5 pares há 4 colunas e cada uma dá 5. São 4 × 5 = 20, o dobro do que procuras. Com `n` pares há `n - 1` colunas de `n`.

```python
n * (n - 1) // 2
```

Para 1000 pares são 499500 comparações.

</details>

</details>

## 5. Classifica o custo · 10 min

Para `n` grande, o que pesa na seleção é o `n²`. Duplicar `n` multiplica o trabalho por perto de 4. Diz-se que é `O(n²)`. Se o trabalho duplicar com `n`, é `O(n)`. Se não depender de `n`, é `O(1)`.

Classifica as funções de `custos.py`. Procura também ciclos escondidos. `in`, `min` e `sum` percorrem a lista, uma fatia copia elementos e `insert(0, x)` empurra todos os outros.

| Função | Custo | Razão |
| --- | --- | --- |
| `pontas` | | |
| `amplitude` | | |
| `triplicar` | | |
| `sem_repetidos` | | |
| `ao_contrario` | | |
| `somas` | | |

1. Escreve `somas_rapidas(a)`, que devolve o mesmo que `somas` em `O(n)`. Em `test_custos.py`, compara as duas com muitas listas.
2. As constantes não contam. `3 * n` e `n / 2` são `O(n)`. Com `n` pequeno podem decidir. Um programa faz `n * (n - 1) // 2` operações e outro faz `20 * n`. Qual faz menos para 10 valores? ____________ E para 1000? ____________

<details><summary>Consultar dica</summary>

Para cada função, pergunta quantas vezes corre a linha mais funda e quanto trabalho faz ela de cada vez. Dois ciclos seguidos somam-se. Um dentro do outro multiplicam-se. Em `somas`, a soma até uma posição já contém a soma até à anterior.

<details><summary>Ver solução</summary>

`pontas` é `O(1)`. `amplitude` e `triplicar` são `O(n)`. As outras três são `O(n²)`.

`amplitude` dá `n` voltas e depois outras `n`. São `2 * n`. O ciclo de dentro de `triplicar` dá sempre 3 voltas, por maior que seja a lista. São `3 * n`. Dois ciclos, mesmo encaixados, nem sempre são `O(n²)`.

`sem_repetidos`, `ao_contrario` e `somas` só têm um ciclo à vista. Em cada volta, `in` compara com todos os elementos de `nova`, `insert` empurra-os e a fatia e o `sum` percorrem o início de `a`. São 1 + 2 + 3 + … passos, como na seleção.

```python
def somas_rapidas(a):
  """Devolve a soma até cada posição, com uma só passagem."""
  totais = []
  total = 0
  for x in a:
    total += x
    totais.append(total)
  return totais
```

```python
from custos import somas, somas_rapidas


def test_calculado_a_mao():
  assert somas_rapidas([3, 1, 2]) == [3, 4, 6]


def test_iguais():
  for n in range(20):
    lista = [i * 7 % 10 - 4 for i in range(n)]
    assert somas_rapidas(lista) == somas(lista)
```

Para 10 valores são 45 operações contra 200 e ganha o primeiro, que é `O(n²)`. Para 1000 são 499500 contra 20000 e ganha o segundo. Empatam em 41. A notação só descreve o que acontece quando `n` cresce.

</details>

</details>

## 6. Ordena por inserção · 10 min

Na **ordenação por inserção**, pegas no elemento seguinte e troca-lo com o da esquerda enquanto ele for o menor dos dois. É assim que muita gente arruma cartas na mão.

1. Em `insercao.py`, escreve `por_insercao(lista)`, que devolve uma lista nova. Testa-a em `test_insercao.py`.
2. Prevê as comparações com 40 números. Muda `dados` e confirma a última coluna com **Contar**.

| Lista | Seleção | Inserção |
| --- | --- | --- |
| já ordenada | | |
| ordenada, mas com o menor no fim | | |
| por ordem inversa | | |

O **pior caso** é a lista que dá mais trabalho. Que custo tem a inserção no pior caso? ____________ E com uma lista já ordenada? ____________

O invariante do exercício 2 falha aqui. Porquê? O que é verdade no fim de cada volta?

___

<details><summary>Consultar dica</summary>

Precisas de um `while` dentro de um `for`. As trocas acabam em duas situações, quando o da esquerda não é maior ou quando já não há ninguém à esquerda. Qual das duas tens de verificar primeiro? Nas contagens, quantas comparações faz um elemento que já está no lugar?

<details><summary>Ver solução</summary>

```python
def por_insercao(lista):
  """Devolve uma lista nova, por ordem crescente."""
  a = lista[:]
  for i in range(1, len(a)):
    j = i
    while j > 0 and a[j] < a[j - 1]:
      a[j], a[j - 1] = a[j - 1], a[j]
      j -= 1
  return a
```

```python
from insercao import por_insercao


def test_todas_as_listas():
  for x in range(-1, 2):
    for y in range(-1, 2):
      for z in range(-1, 2):
        lista = [x, y, z]
        assert por_insercao(lista) == sorted(lista)


def test_vazia():
  assert por_insercao([]) == []


def test_nao_altera():
  lista = [3, 1, 2]
  por_insercao(lista)
  assert lista == [3, 1, 2]
```

A seleção faz sempre 780 comparações. Na inserção, a linha do `while` corre 39, 78 e 819 vezes. O último número inclui 39 testes em que `j` já é 0 e nada se compara. Se usares outro ciclo, as contagens podem mudar um pouco. Podes criar as duas últimas listas com `list(range(1, 40)) + [0]` e `list(range(40, 0, -1))`.

No pior caso, a inserção é `O(n²)`. Com uma lista já ordenada é `O(n)`, porque cada elemento para logo na primeira comparação. A seleção não aproveita o que já está feito.

Depois de cada volta, os primeiros elementos estão por ordem, mas podem não ser os menores da lista toda. Um 0 que apareça no fim ainda passa à frente de todos.

```python
assert a[:i + 1] == sorted(lista[:i + 1])
```

Sem `j > 0`, o primeiro elemento compara-se com `a[-1]`, que é o último. `[2, 1]` acaba em `IndexError`.

</details>

</details>

## 7. Respeita a ordem de chegada · 10 min

Numa sala de espera, 1 é a urgência mais grave. Com a mesma urgência, passa primeiro quem chegou primeiro. Uma ordenação é **estável** se os empatados conservarem a ordem que tinham. `sorted` e `sort` são estáveis.

Executa `triagem.py` e experimenta na consola.

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `nomes(sorted(pessoas, key=urgencia))` | | |
| `nomes(sorted(pessoas, key=urgencia, reverse=True))` | | |
| `nomes(sorted(pessoas, key=urgencia)[::-1])` | | |

1. `atender` usa a seleção e passa nos dois testes de `test_triagem.py`. Escreve um teste com três pessoas que falhe. Que troca estragou a ordem? ____________________ Corrige a função com uma só linha.
2. Alguém escreveu `fila = pessoas.sort(key=urgencia)`. Quanto vale `fila`? ____ O que já não consegues recuperar? ____________________
3. Queres as salas de Z a A e, em cada sala, os nomes de A a Z. Um texto não aceita o sinal menos. Consegues com dois `sort` seguidos. Escreve-os.

___

<details><summary>Consultar dica</summary>

A seleção manda o primeiro da zona para o lugar do menor. Por cima de quem pode ele saltar? No passo 3, o segundo `sort` conserva a ordem dos empatados. Que ordem queres que eles já tenham nesse momento?

<details><summary>Ver solução</summary>

```text
['Gil', 'Rui', 'Eva', 'Ana']
['Ana', 'Rui', 'Eva', 'Gil']
['Ana', 'Eva', 'Rui', 'Gil']
```

`reverse=True` inverte o critério e conserva a ordem dos empatados. `[::-1]` inverte tudo e põe a Eva à frente do Rui.

```python
def test_empate_antes_do_mais_grave():
  chegada = [
    {"nome": "Rui", "urgência": 2},
    {"nome": "Eva", "urgência": 2},
    {"nome": "Gil", "urgência": 1},
  ]
  assert nomes(atender(chegada)) == ["Gil", "Rui", "Eva"]
  assert nomes(chegada) == ["Rui", "Eva", "Gil"]
```

A última linha confirma que a lista de quem chama não mudou. A primeira volta da seleção troca o Rui com o Gil. O Rui vai para o fim e perde a vez para a Eva. A seleção com trocas não é estável. Nos testes entregues, nenhuma troca salta por cima de um empatado.

```python
def atender(pessoas):
  """Devolve uma lista nova, por urgência e depois por ordem de chegada."""
  return sorted(pessoas, key=urgencia)
```

`sort` devolve `None`, e é isso que fica em `fila`. `pessoas` ficou ordenada e a ordem de chegada perdeu-se, porque não está escrita em nenhum registo. Se quem chama ainda precisar da lista, usa `sorted`.

```python
>>> pessoas.sort(key=lambda pessoa: pessoa["nome"])
>>> pessoas.sort(key=lambda pessoa: pessoa["sala"], reverse=True)
>>> nomes(pessoas)
```

Obténs Gil, Rui, Ana e Eva. Primeiro ordenas pelo critério que só decide os empates e depois pelo principal. Ao contrário, o segundo `sort` desfazia a ordem das salas.

</details>

</details>

## 8. Mostra os sismos mais fortes · 20 min

Uma rede de sismógrafos guarda milhares de registos `(magnitude, local)`, do mais antigo para o mais recente. Quase toda a gente só quer ver os `k` mais fortes.

```text
1. 6.1 Ilha Norte
2. 5.4 Porto Velho
3. 5.4 Vale Fundo
```

- Com a mesma magnitude, aparece primeiro o registo mais antigo.
- `k` é 0 ou mais. Se houver menos de `k` registos, aparecem todos.
- Nenhuma função altera a lista que recebe.

Programa duas formas, sem `sorted`, `sort`, `max` nem `min`.

- **A** faz só as voltas necessárias da seleção.
- **B** adapta uma das tuas ordenações, ordena tudo e corta os primeiros `k`.

Escolhe os nomes dos ficheiros e das funções. Só o programa principal usa `print`. Escreve primeiro os testes. Compara as duas formas com uma referência simples, que já pode usar `sorted`, em muitas listas com empates e com vários valores de `k`.

| Função e parâmetros | O que devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |

Conta as comparações com `k = 5` e a lista `[(i * 37 % 61, "Vale") for i in range(n)]`, que dá sempre os mesmos valores baralhados. Chama as duas formas no mesmo programa e lê as duas contagens de uma vez.

| n | A | B |
| --- | --- | --- |
| 100 | | |
| 200 | | |

Que forma usas para uma só pergunta? E se mil pessoas perguntarem, cada uma com o seu `k`, sobre a mesma lista? Responde com as contagens.

___

- [ ] Confirmei que um dos meus testes falha se dois sismos empatados trocarem de ordem.

<details><summary>Consultar dica</summary>

O exercício 7 mostrou o que uma troca faz aos empatados. Em A, retira o mais forte com `pop` e junta-o a outra lista. O que tem de acontecer quando essa lista chega a `k` ou quando já não há registos? Em B, uma das tuas ordenações é estável. O que muda para ficar por ordem decrescente?

<details><summary>Ver solução</summary>

Este é um módulo possível, em `sismos.py`.

```python
def magnitude(sismo):
  """Devolve a magnitude de um registo."""
  return sismo[0]


def mais_fortes(sismos, k):
  """Forma A. Devolve os k mais fortes, com uma volta de seleção para cada um."""
  resto = sismos[:]
  escolhidos = []
  while resto and len(escolhidos) < k:
    maior = 0
    for j in range(1, len(resto)):
      if magnitude(resto[j]) > magnitude(resto[maior]):
        maior = j
    escolhidos.append(resto.pop(maior))
  return escolhidos


def por_magnitude(sismos):
  """Devolve uma lista nova, do mais forte para o mais fraco, por inserção."""
  a = sismos[:]
  for i in range(1, len(a)):
    j = i
    while j > 0 and magnitude(a[j]) > magnitude(a[j - 1]):
      a[j], a[j - 1] = a[j - 1], a[j]
      j -= 1
  return a


def primeiros(sismos, k):
  """Forma B. Ordena tudo e devolve os k primeiros."""
  return por_magnitude(sismos)[:k]


if __name__ == "__main__":
  sismos = [(3.2, "Serra Alta"), (5.4, "Porto Velho"), (6.1, "Ilha Norte"), (5.4, "Vale Fundo")]
  for lugar, sismo in enumerate(mais_fortes(sismos, 3), start=1):
    print(f"{lugar}. {sismo[0]} {sismo[1]}")
```

Estes são os testes, em `test_sismos.py`.

```python
from sismos import magnitude, mais_fortes, primeiros


def confirmar(sismos, k):
  """Compara as duas formas com sorted, que é estável."""
  esperado = sorted(sismos, key=magnitude, reverse=True)[:k]
  assert mais_fortes(sismos, k) == esperado
  assert primeiros(sismos, k) == esperado


def test_calculado_a_mao():
  sismos = [(5, "a"), (5, "b"), (6, "c")]
  assert mais_fortes(sismos, 2) == [(6, "c"), (5, "a")]
  assert primeiros(sismos, 2) == [(6, "c"), (5, "a")]


def test_muitas_listas():
  for n in range(15):
    sismos = [(i * 7 % 5, i) for i in range(n)]
    for k in range(n + 3):
      confirmar(sismos, k)


def test_nao_altera():
  sismos = [(2, "a"), (3, "b"), (1, "c")]
  mais_fortes(sismos, 2)
  primeiros(sismos, 2)
  assert sismos == [(2, "a"), (3, "b"), (1, "c")]
```

Nos testes, o segundo valor de cada par é a posição `i`. Assim, dois sismos com a mesma magnitude são diferentes e vê-se se trocaram de ordem. Se todos os locais fossem iguais, esse erro não aparecia.

Com esta solução, as linhas que comparam correm 485 e 985 vezes em A e 2612 e 10121 em B. Quando `n` duplica, A faz perto do dobro e B perto do quádruplo. A faz cerca de `k * n` comparações. Para um `k` fixo é `O(n)`. B é `O(n²)` e não depende de `k`.

Para uma só pergunta com `k` pequeno, A ganha. Mil perguntas com `k = 5` sobre 200 registos custavam 985000 comparações em A. Em B, ordenas uma só vez, com 10121, guardas a lista e cada resposta é uma fatia. Com 11 perguntas já compensa. Um `k` grande também tira a vantagem a A. Com 200 registos, faz mais comparações do que B a partir de `k = 60`.

Num programa teu, usa `sorted`, como na referência. Faz muito menos comparações do que B e já é estável.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Junta duas listas já ordenadas · 10 min

O telemóvel e a câmara guardam as fotografias por ordem de data, em números como `20261224`. Queres uma só lista por ordem. Ordenar tudo outra vez desperdiça o que já está feito.

Em `fotos.py`, escreve `juntar(a, b)`, que devolve uma lista nova. Usa duas posições, uma em cada lista, e compara só os dois elementos que estão à frente. Não ordenes nada.

Testa contra `sorted(a + b)`, com listas de tamanhos diferentes e com uma vazia.

Para duas listas com 40 números cada, quantas comparações faz no máximo? ____ E no mínimo? ____ Que listas dão o mínimo? Que custo tem a função?

___

<details><summary>Consultar dica</summary>

Em cada volta, um dos dois elementos passa para a lista nova e só essa posição avança. O ciclo acaba quando uma das listas chega ao fim. O que falta fazer com a outra?

<details><summary>Ver solução</summary>

```python
def juntar(a, b):
  """Junta duas listas ordenadas numa lista nova, também ordenada."""
  nova = []
  i = 0
  j = 0
  while i < len(a) and j < len(b):
    if a[i] <= b[j]:
      nova.append(a[i])
      i += 1
    else:
      nova.append(b[j])
      j += 1
  return nova + a[i:] + b[j:]
```

```python
from fotos import juntar


def test_igual_a_sorted():
  for n in range(8):
    for m in range(8):
      a = sorted([i * 7 % 10 for i in range(n)])
      b = sorted([i * 3 % 10 for i in range(m)])
      assert juntar(a, b) == sorted(a + b)


def test_nao_altera():
  a = [1, 4]
  b = [2, 3]
  juntar(a, b)
  assert a == [1, 4]
  assert b == [2, 3]
```

Cada comparação põe um elemento na lista nova. No máximo são 79, porque o último dos 80 já não tem com quem se comparar. No mínimo são 40, quando todos os números de uma lista vêm antes dos da outra. O custo é `O(n)`.

Sem as duas fatias do fim, perdias os elementos que sobram. O resultado continuava por ordem e um teste que só visse isso passava.

</details>

</details>

### B. Ordena sem comparar · 10 min

As notas de um exame são inteiros de 0 a 20. Em `notas.py`, escreve `ordenar_notas(notas)`, que devolve uma lista nova por ordem crescente, sem comparar duas notas. Conta primeiro quantas há de cada valor e reconstrói a lista a partir das contagens.

Testa com notas repetidas e com os dois extremos.

1. Que custo tem a função, se as notas forem `n`? ____________
2. Uma nota inválida dá erro e outra estraga o resultado sem avisar. Descobre as duas. ____________________

Por que não serve esta ideia para ordenar números de telefone com 9 algarismos?

___

<details><summary>Consultar dica</summary>

Uma lista com 21 contadores chega. A posição de cada contador é a própria nota. No passo 2, recorda o que significa o índice -1.

<details><summary>Ver solução</summary>

```python
def ordenar_notas(notas):
  """Devolve uma lista nova com as notas, de 0 a 20, por ordem crescente."""
  quantas = [0] * 21
  for nota in notas:
    quantas[nota] += 1
  ordenadas = []
  for nota in range(21):
    ordenadas += [nota] * quantas[nota]
  return ordenadas
```

```python
from notas import ordenar_notas


def test_igual_a_sorted():
  for n in range(50):
    notas = [i * 8 % 21 for i in range(n)]
    assert ordenar_notas(notas) == sorted(notas)


def test_extremos_repetidos():
  assert ordenar_notas([20, 0, 20, 0]) == [0, 0, 20, 20]
```

É `O(n)`. Uma volta por nota e 21 voltas no fim, por maior que seja a turma.

21 dá `IndexError`. -1 conta como 20, porque o índice -1 é a última posição, e ninguém repara.

Com 9 algarismos precisavas de mil milhões de contadores, mesmo para ordenar dez números. Aqui a constante decide.

</details>

</details>

### C. Mede o que contaste · 15 min

`medir.py` usa as tuas duas ordenações e `sorted`. Retira primeiro o `assert` de `ordenar`. Que trabalho fazia ele em cada volta? ____________________

Prevê quantas vezes aumenta cada tempo quando `n` duplica. Executa e regista.

| Números | Seleção | Inserção | `sorted` |
| --- | --- | --- | --- |
| 500 | | | |
| 1000 | | | |
| 2000 | | | |

1. Troca `dados` por uma lista já ordenada. Que coluna melhora mais? ____________
2. Escreve um `for` que descubra o menor `n`, de 100 em 100, em que a tua seleção demora mais de 10 ms. Quanto prevês que demore com dez vezes mais números? ____________

Outra pessoa obteve tempos três vezes maiores do que os teus. Que conclusões são iguais nos dois computadores?

___

<details><summary>Consultar dica</summary>

Os tempos dependem do computador. Divide cada tempo pelo da linha de cima e compara com o que contaste no exercício 4. Para o passo 2, põe a medição num ciclo e usa `break`.

<details><summary>Ver solução</summary>

O `assert` ordenava a lista inteira com `sorted` em cada volta.

Na seleção e na inserção, duplicar `n` multiplica o tempo por perto de 4. `sorted` demora muito menos do que as duas. Com dados já ordenados, a inserção passa a fazer uma só comparação por elemento e fica muito mais rápida. A seleção faz as mesmas comparações.

```python
for n in range(100, 5001, 100):
  dados = [i * 6185 % 10007 for i in range(n)]
  if medir(com_selecao) > 10:
    print("Mais de 10 ms com", n)
    break
```

Com dez vezes mais números, a seleção faz perto de 100 vezes mais comparações. Espera cerca de um segundo.

Os milissegundos mudam de um computador para outro. Em ambos, duplicar `n` multiplica por perto de 4 os tempos das tuas ordenações e `sorted` é a mais rápida. É essa forma de crescer que `O(n²)` descreve.

</details>

</details>
