# 22 · Visualização de dados com Matplotlib

*Semana 11 · Aula B · 90 min*

Um gráfico pode mostrar numa olhadela o que uma tabela esconde. Também pode mentir sem dar nenhum erro. Hoje vais desenhar dados, testar o que ficou na figura e apanhar gráficos bonitos com conclusões falsas.

Clica em **Começar**. Abre os ficheiros desta aula em `semana11/b`. Com **F7**, confirma que tens o Matplotlib. Olha sempre para a figura e escreve o que vês. Escreve os testes de cada exercício no seu próprio ficheiro `test_*.py` e clica no código desse ficheiro antes de usares **Ctrl+T**.

## 1. Desenha dois girassóis · 5 min

`import matplotlib.pyplot as plt` importa o módulo com o nome curto `plt`. `plt.subplots()` cria uma **figura**, a folha, e um `ax`, a zona com os dois **eixos**, onde desenhas.

Executa `girassol.py`. `savefig` grava a figura num PNG. O programa espera em `plt.show()` até fechares a janela. Completa `desenhar`.

- Junta a linha do girassol à sombra, com outro `label`.
- Identifica os eixos com `ax.set_xlabel("Semana")` e `ax.set_ylabel(...)`. A altura vem em centímetros.
- No fim, `ax.legend()` mostra a **legenda**, com cada `label`.

1. Que altura mediram na semana 5? ____________________
2. Com `plt.show()` fora do `if`, o que acontecia num teste que importasse este ficheiro? ____________________

<details><summary>Consultar dica</summary>

A segunda linha usa as mesmas semanas. Que argumento da função ainda ninguém usou? Para a primeira pergunta, procura o ponto da semana 5 e não a linha. Para a segunda, recorda o que corre quando importas um ficheiro.

<details><summary>Ver solução</summary>

```python
def desenhar(semanas, sol, sombra):
  """Devolve uma figura com as alturas de dois girassóis."""
  fig, ax = plt.subplots()
  ax.plot(semanas, sol, marker="o", label="Ao sol")
  ax.plot(semanas, sombra, marker="o", label="À sombra")
  ax.set_xlabel("Semana")
  ax.set_ylabel("Altura (cm)")
  ax.legend()
  return fig
```

Vês duas linhas de cores diferentes, com quatro pontos cada uma. A do sol acaba em 140 cm e a da sombra em 48 cm.

Na semana 5 ninguém mediu. A linha passa por lá porque o Matplotlib une os pontos da semana 4 e da 7 com um segmento direito. `marker="o"` mostra o que foi medido. O resto é um palpite.

Fora do `if`, `plt.show()` corria durante a importação. **Ctrl+T** ficava à espera de que alguém fechasse a janela. Dentro do `if`, os testes criam as figuras e não abrem janelas.

`desenhar` recebe os dados e devolve a figura. Quem a chama decide se a grava, se a mostra ou se a testa. Na consola não há espera. A janela aparece logo e podes continuar a escrever.

</details>

</details>

## 2. Segue uma etapa de montanha · 10 min

`etapa.csv` tem a altitude ao longo de uma etapa de bicicleta. Os três testes de `test_etapa.py` passam. Leem a própria figura.

| Expressão | O que dá |
| --- | --- |
| `fig.axes[0]` | O `ax` da figura |
| `list(ax.lines[0].get_ydata())` | Os valores verticais da primeira linha. `get_xdata()` dá os horizontais |
| `ax.get_xlabel()` | O nome do eixo horizontal |

`plt.close(fig)` fecha a figura no fim do teste.

1. Executa `etapa.py`. Quantas descidas vês? ____ Em que quilómetro fica o ponto mais alto? ____
2. Abre `etapa.csv`. Quantas descidas há? ____ Em que quilómetro fica o ponto mais alto? ____
3. Lê os números do eixo vertical, de baixo para cima. O que têm de estranho? ____________________
4. Escreve um teste que falhe. Corrige o programa e olha outra vez.

Os três testes estavam certos. O que ficou por verificar entre `ler` e `desenhar`?

___

<details><summary>Consultar dica</summary>

Na consola, chama `ler` e olha bem para as duas listas. De que tipo são os elementos de cada uma? `test_linha` desenha números escritos no próprio teste. Donde vêm os do programa?

<details><summary>Ver solução</summary>

A primeira figura só sobe e acaba no ponto mais alto, no quilómetro 104. No ficheiro há duas descidas e o ponto mais alto, 1480 m, está no quilómetro 45.

No eixo vertical lê-se 80, 240, 910, 1480, 620, 1130 e 350. `ler` deixou as altitudes em texto. Para o Matplotlib, textos são nomes, como os de cidades. Põe-nos à mesma distância uns dos outros, pela ordem em que chegam. Se nenhum se repetir, a linha sobe sempre.

```python
      altitudes.append(int(linha["altitude"]))
```

```python
def test_altitudes_sao_numeros():
  kms, altitudes = ler(Path("etapa.csv"))
  assert altitudes == [80, 240, 910, 1480, 620, 1130, 350]


def test_do_ficheiro_para_a_figura():
  kms, altitudes = ler(Path("etapa.csv"))
  fig = desenhar(kms, altitudes)
  valores = list(fig.axes[0].lines[0].get_ydata())
  plt.close(fig)
  assert max(valores) == 1480
```

`test_ler` só contava as altitudes e `test_linha` usava números preparados. Nenhum levava os dados do ficheiro até à figura.

Depois da correção vês duas montanhas, uma com o cume no quilómetro 45 e outra, mais baixa, no 80. Lê sempre os números dos eixos. Se não estiverem por ordem, procura texto nos dados.

</details>

</details>

## 3. Dormir ajuda? · 10 min

Dez pessoas fizeram um teste de atenção. Em `sono.py`, cada par de `PESSOAS` tem as horas de sono e os erros de uma pessoa. Os testes de `test_sono.py` passam.

1. Executa. Segundo a figura, quem dorme mais erra mais ou erra menos? ____________ Quantos erros aparecem para quem dormiu 4 horas? ____ E em `PESSOAS`? ____
2. O que se perdeu em `colunas`? ____________________ Escreve um teste que falhe e corrige-a.
3. Executa. O que faz agora a linha? ____________________
4. `ax.scatter(x, y)` desenha um ponto por par e não os liga. Usa-o em vez de `plot`.
5. Testa a figura com `PESSOAS`. `[tuple(p) for p in ax.collections[0].get_offsets()]` dá os pares desenhados por `scatter`.

O novo gráfico prova que dormir pouco causa erros? Porquê?

___

<details><summary>Consultar dica</summary>

A posição 0 das duas listas devia falar da mesma pessoa. O que faz `sorted` a cada lista? Para o teste, junta outra vez as duas listas com uma função da ficha 9 e compara com os pares iniciais. No passo 3, por que ordem liga `plot` os pontos?

<details><summary>Ver solução</summary>

Na figura, quem dorme mais erra mais. Quem dormiu 4 horas aparece com 3 erros e, em `PESSOAS`, fez 15.

As duas listas foram ordenadas em separado. O menor número de horas ficou com o menor número de erros, que era de outra pessoa. Duas listas ordenadas dão sempre uma linha que nunca desce, seja qual for a relação verdadeira.

```python
def colunas(pessoas):
  """Devolve duas listas, com as horas de sono e com os erros."""
  sono = [horas for horas, erros in pessoas]
  falhas = [erros for horas, erros in pessoas]
  return sono, falhas


def desenhar(sono, falhas):
  """Devolve uma figura com os erros de cada pessoa."""
  fig, ax = plt.subplots()
  ax.scatter(sono, falhas)
  ax.set_xlabel("Sono (horas)")
  ax.set_ylabel("Erros no teste")
  return fig
```

Junta estes testes aos que já tinhas. Importa também `desenhar` e o Matplotlib.

```python
def test_pares_juntos():
  sono, falhas = colunas(PESSOAS)
  assert list(zip(sono, falhas)) == PESSOAS


def test_pontos():
  fig = desenhar([8, 4], [3, 15])
  pares = [tuple(p) for p in fig.axes[0].collections[0].get_offsets()]
  plt.close(fig)
  assert pares == [(8, 3), (4, 15)]
```

Os testes entregues verificavam o tamanho e a soma de cada lista. Ordenar não muda nenhum dos dois.

Depois de corrigires `colunas`, a linha anda para trás e para a frente, porque `plot` liga os pontos pela ordem das pessoas. Essa ordem não quer dizer nada. Com `scatter`, vês uma nuvem que desce da esquerda para a direita. Quem dorme mais erra menos.

O gráfico mostra uma relação e não a causa. Quem dormiu pouco podia estar doente ou ter trabalhado de noite. São também só dez pessoas.

</details>

</details>

## 4. Escolhe o gráfico pela pergunta · 5 min

Um parque de trampolins guarda, para cada dia, a data, o dia da semana, a temperatura e o número de visitas. Escolhe entre linha, barras, pontos e **histograma**, que mostra quantos valores caem em cada intervalo.

| Pergunta | Gráfico | Eixo horizontal | Porquê? |
| --- | --- | --- | --- |
| As visitas cresceram ao longo do ano? | | | |
| Que dia da semana teve mais visitas no total? | | | |
| Nos dias frios há mais visitas? | | | |
| Um dia com 200 visitas é raro? | | | |

Um colega comparou dez sabores de gelado com uma linha. O que sugere a linha que não existe?

___

<details><summary>Consultar dica</summary>

Pergunta-te o que é cada ponto do eixo horizontal. É um momento, um nome, uma medida ou um intervalo de valores? Para o gelado, o que há a meio caminho entre dois sabores?

<details><summary>Ver solução</summary>

- A primeira pede uma linha, com a data no eixo horizontal. Quer ver a evolução e os dias têm uma ordem.
- A segunda pede barras, uma por dia da semana. Compara categorias.
- A terceira pede pontos, com a temperatura no eixo horizontal e as visitas no vertical. Procura uma relação entre duas grandezas e cada ponto é um dia.
- A quarta pede um histograma, com o número de visitas no eixo horizontal. Quer saber como os valores se distribuem.

Os mesmos dados dão quatro gráficos. A pergunta é que escolhe.

A linha sugere uma evolução de um sabor para o seguinte. Não há nada entre morango e limão e a ordem dos sabores é arbitrária. Se a trocares, a linha muda de forma e os dados são os mesmos.

</details>

</details>

## 5. Mede o exagero de um anúncio · 10 min

Um anúncio compara três marcas de lâmpadas. `ax.bar(nomes, alturas)` desenha uma barra por nome. `ax.set_ylim(980, 1010)` escolhe os **limites** do eixo vertical.

1. Executa `lampadas.py`. Só pelo desenho, quantas vezes dura mais a Astra do que a Lumi? ____ E pelos números? ____
2. No mesmo ficheiro, escreve `aparente(valores, fundo)`. Diz quantas vezes a barra mais alta parece maior do que a mais baixa, num eixo que começa em `fundo`. Há sempre pelo menos um valor e `fundo` nunca é negativo. Se não for menor do que todos os valores, dá `ValueError`.

| Valores | Fundo | Resultado |
| --- | --- | --- |
| `[990, 995, 1005]` | 980 | |
| `[30, 10, 20]` | 0 | |
| `[7]` | 5 | |

3. O teste entregue passa. Lê a altura de cada retângulo de `ax.patches` com `get_height()`. `ax.get_ylim()` dá os dois limites. Escreve o teste que falta e corrige `desenhar`.

Uma linha mostra a febre de um doente, entre 36 e 40 °C. Esse eixo também devia começar em 0? Porquê?

___

<details><summary>Consultar dica</summary>

De cada barra só se vê a parte acima de `fundo`. Que altura visível tem a da Lumi? E a da Astra? Para o teste, que valor deve ter o primeiro limite? Na última pergunta, o que se compara numa linha, comprimentos ou subidas e descidas?

<details><summary>Ver solução</summary>

No desenho, a barra da Astra é 2.5 vezes mais alta. Pelos números, dura 1005 / 990, perto de 1.015 vezes mais. São 15 horas em mil.

Os resultados da tabela são 2.5, 3 e 1.

```python
def aparente(valores, fundo):
  """Diz quantas vezes a maior barra parece maior do que a menor."""
  if fundo >= min(valores):
    raise ValueError("o eixo tem de começar abaixo de todos os valores")
  return (max(valores) - fundo) / (min(valores) - fundo)


def desenhar(marcas, horas):
  """Devolve uma figura com a duração de cada marca."""
  fig, ax = plt.subplots()
  ax.bar(marcas, horas)
  ax.set_ylabel("Duração (horas)")
  return fig
```

Junta estes testes. Importa também `pytest` e `aparente`.

```python
def test_eixo_em_zero():
  fig = desenhar(["Lumi", "Astra"], [990, 1005])
  limites = fig.axes[0].get_ylim()
  plt.close(fig)
  assert limites[0] == 0
  assert limites[1] >= 1005


def test_aparente():
  assert aparente([990, 995, 1005], 980) == 2.5
  assert aparente([30, 10, 20], 0) == 3
  assert aparente([7], 5) == 1


def test_fundo_alto():
  for fundo in [10, 11]:
    with pytest.raises(ValueError):
      aparente([30, 10, 20], fundo)
```

`get_height()` dá o valor inteiro da barra e não a parte que se vê. Por isso o teste entregue passava.

Sem `set_ylim`, `bar` começa o eixo em 0. As três barras ficam quase iguais, e é isso que os dados dizem.

Numa barra, comparas comprimentos e por isso o eixo começa em 0. Numa linha, segues subidas e descidas. De 0 a 40, a febre parecia uma linha quase direita e perdia-se o que importa. Lê os limites antes de julgares o tamanho de uma subida.

</details>

</details>

## 6. Encontra o que as classes escondem · 10 min

`geiser.csv` tem os minutos de espera entre erupções de um géiser. Num histograma, os intervalos chamam-se **classes**. `bins=[30, 60, 90, 120]` cria três, de 30 a 60, de 60 a 90 e de 90 a 120. Um 60 conta na segunda.

1. Executa `geiser.py`. Que espera te parece típica? ____________
2. Escreve `limites(valores, largura)`, para inteiros positivos. Devolve múltiplos seguidos de `largura`. O primeiro é o maior que não passa de nenhum valor. O último é o menor que passa de todos. `limites([46, 60], 10)` dá `[40, 50, 60, 70]`.
3. Muda para `desenhar(valores, largura)` e usa `limites`. `ax.axvline(x, color="red", label="Média")` desenha uma linha vertical. Marca a média e a mediana, com legenda.
4. Testa as duas funções. Em `ax.patches`, a altura de cada barra é uma contagem.

| Largura | O que vês |
| --- | --- |
| 30 | |
| 5 | |
| 1 | |

Um visitante chega logo depois de uma erupção. Dizias-lhe a média? Porquê?

___

<details><summary>Consultar dica</summary>

Quantas vezes inteiras cabe 10 em 46? E em 60? A divisão inteira dá os dois extremos e `range` dá os do meio. Lembra-te de que `range` não inclui o fim. Para o teste da figura, escolhe quatro ou cinco valores e conta à mão quantos caem em cada classe.

<details><summary>Ver solução</summary>

```python
def limites(valores, largura):
  """Devolve os limites das classes, múltiplos seguidos de largura."""
  primeiro = min(valores) // largura * largura
  ultimo = (max(valores) // largura + 1) * largura
  return list(range(primeiro, ultimo + 1, largura))


def desenhar(valores, largura):
  """Devolve um histograma com a média e a mediana marcadas."""
  fig, ax = plt.subplots()
  ax.hist(valores, bins=limites(valores, largura), edgecolor="white")
  ax.axvline(mean(valores), color="red", label="Média")
  ax.axvline(median(valores), color="black", label="Mediana")
  ax.set_xlabel("Espera (minutos)")
  ax.set_ylabel("Número de erupções")
  ax.legend()
  return fig
```

Precisas de `from statistics import mean, median`. No programa principal, chama `desenhar(ler(Path("geiser.csv")), 5)`.

```python
import matplotlib.pyplot as plt
from geiser import desenhar, limites


def test_limites():
  assert limites([46, 60], 10) == [40, 50, 60, 70]
  assert limites([59, 41], 10) == [40, 50, 60]
  assert limites([5], 5) == [5, 10]
  assert limites([3, 4], 1) == [3, 4, 5]


def test_histograma():
  fig = desenhar([41, 42, 60, 58, 49], 10)
  ax = fig.axes[0]
  assert [barra.get_height() for barra in ax.patches] == [3, 1, 1]
  assert ax.lines[0].get_xdata()[0] == 50
  assert ax.lines[1].get_xdata()[0] == 49
  plt.close(fig)
```

Com largura 30, vês uma barra grande entre 60 e 90. Uma espera típica parece durar isso. Com 5, há dois montes separados, um perto dos 50 minutos e outro perto dos 80. Com 1, há muitas barras finas, com altos, baixos e falhas que são só acaso. Os dois grupos ainda se veem, mas os pormenores distraem.

A média é 69 minutos e fica no vazio entre os dois montes. Nenhuma espera durou entre 60 e 69 minutos. A mediana, 76, também não fala das esperas curtas. Diz ao visitante que espere perto de 50 ou perto de 80 minutos. Só o histograma te mostrou que há dois tipos de espera, e só com uma largura razoável. Experimenta sempre mais do que uma.

O último limite passa do maior valor por uma razão. O Matplotlib junta à última classe os valores iguais ao seu limite de cima. Com `[40, 50, 60]`, o 60 contava na mesma barra que o 58.

</details>

</details>

## 7. Muda a escala das pesquisas · 10 min

`medidas.csv` tem as medianas das posições lidas pelas duas pesquisas da ficha 21. Podes trocá-lo pelo teu. Completa `grafico.py`.

- `series(caminho)` devolve três listas de números, `n`, `linear` e `binaria`, pela ordem do ficheiro. `n` é inteiro e as medianas podem ter casas decimais.
- `desenhar(tamanhos, linear, binaria)` devolve a figura com duas linhas, primeiro a linear. Tem legenda e eixos identificados.

1. Os testes entregues têm de passar. Executa. Entre 8 e 256 elementos, a binária passou de 3 para 8 leituras. Notas essa subida? ____
2. Numa **escala logarítmica**, a mesma distância multiplica sempre pelo mesmo número. Junta `ax.set_xscale("log", base=2)` e `ax.set_yscale("log", base=2)`. Cada marca vale agora o dobro da anterior. O que mudou nas duas linhas? ____________________
3. `ax.get_xscale()` e `ax.get_yscale()` dão o nome de cada escala. Escreve um teste com elas.

As linhas estão agora mais próximas. A binária perdeu vantagem? O que tens de escrever ao lado deste gráfico?

___

<details><summary>Consultar dica</summary>

Em `series`, recorda o erro do exercício 2. Cada linha do ficheiro acrescenta um valor a cada lista. Na escala nova, lê os números do eixo vertical junto do último ponto de cada linha. Quantas vezes é um maior do que o outro?

<details><summary>Ver solução</summary>

```python
def series(caminho):
  """Devolve três listas, com os tamanhos, a linear e a binária."""
  tamanhos = []
  linear = []
  binaria = []
  with caminho.open(encoding="utf-8", newline="") as f:
    for linha in csv.DictReader(f):
      tamanhos.append(int(linha["n"]))
      linear.append(float(linha["linear"]))
      binaria.append(float(linha["binaria"]))
  return tamanhos, linear, binaria


def desenhar(tamanhos, linear, binaria):
  """Devolve uma figura com uma linha para cada pesquisa."""
  fig, ax = plt.subplots()
  ax.plot(tamanhos, linear, marker="o", label="Linear")
  ax.plot(tamanhos, binaria, marker="x", label="Binária")
  ax.set_xscale("log", base=2)
  ax.set_yscale("log", base=2)
  ax.set_xlabel("Número de elementos")
  ax.set_ylabel("Mediana de posições lidas")
  ax.legend()
  return fig
```

```python
def test_escala():
  fig = desenhar([4, 8], [2, 4], [1, 3])
  ax = fig.axes[0]
  assert ax.get_xscale() == "log"
  assert ax.get_yscale() == "log"
  plt.close(fig)
```

Com a escala normal, a binária parece deitada no fundo. A linear chega a 118 e obriga o eixo a ir até lá. Uma subida de 5 leituras quase não se nota.

Na escala logarítmica, a linear é quase uma reta. Quando os elementos duplicam, as leituras também duplicam, mais ou menos. A binária sobe muito menos, de 3 para 8, mas agora notas a subida. No eixo, 2³ é 8 e 2⁷ é 128.

A vantagem é a mesma. Com 256 elementos são 118 leituras contra 8, perto de 15 vezes mais. Só mudou a forma de as desenhar. Diz a quem lê que a escala é logarítmica, porque muita gente mede a distância com os olhos. O valor 0 não cabe nesta escala. Por mais que dividas por 2, nunca lá chegas.

</details>

</details>

## 8. Compara dois quiosques · 5 min

`fig, eixos = plt.subplots(1, 2)` cria duas zonas lado a lado, `eixos[0]` e `eixos[1]`.

Executa `quiosques.py`, com os gelados vendidos em dois quiosques.

1. Olha só para as linhas. Qual dos dois vende mais? ____________
2. Lê os eixos. Quantas vezes mais vende a praia? ____
3. Num ficheiro novo, `test_quiosques.py`, escreve um teste com `get_ylim()` que falhe. Acrescenta `sharey=True` aos argumentos de `subplots` e olha outra vez.

Com escalas diferentes, que pergunta se respondia melhor?

___

<details><summary>Consultar dica</summary>

Cada zona escolhe os limites que lhe convêm. `fig.axes` tem as duas zonas. O que devem ter em comum? Para a última pergunta, em que figura se vê melhor o dia mais forte da serra?

<details><summary>Ver solução</summary>

As duas linhas são iguais e parece que vendem o mesmo. A praia vende dez vezes mais.

```python
  fig, eixos = plt.subplots(1, 2, sharey=True)
```

```python
import matplotlib.pyplot as plt
from quiosques import desenhar


def test_mesma_escala():
  fig = desenhar(["seg", "ter"], [200, 300], [20, 30])
  a, b = fig.axes
  assert list(a.lines[0].get_ydata()) == [200, 300]
  assert list(b.lines[0].get_ydata()) == [20, 30]
  assert a.get_ylim() == b.get_ylim()
  plt.close(fig)
```

`sharey=True` dá às duas zonas a mesma escala vertical. A linha da serra passa para o fundo e fica quase deitada.

Escalas diferentes servem para comparar formas. Os dois quiosques têm o melhor dia à quinta-feira? Com a mesma escala, isso mal se vê na serra. Se usares escalas diferentes, avisa no título. Os dias da semana são texto e aqui está certo, porque são nomes e já vêm por ordem.

</details>

</details>

## 9. Descobre as linhas a mais · 5 min

`baleias.py` grava uma figura para cada uma de três baleias. O teste entregue passa.

1. Executa e abre `Coral.png` no explorador de ficheiros do computador. Quantas linhas tem? ____ Quantas devia ter? ____
2. Escreve um teste que falhe, com duas chamadas a `desenhar`. Corrige a função.
3. Executa. Quantos gráficos conta a Dica na consola? ____ As figuras ficam abertas até as fechares. `plt.get_fignums()` devolve uma lista com os números delas. Em que sítio pões `plt.close`? ____________________

Por que motivo o teste entregue não podia apanhar este erro?

___

<details><summary>Consultar dica</summary>

Quantas vezes corre a linha com `plt.subplots()`? Em que figura desenha a segunda chamada? No passo 3, pensa em quem ainda precisa da figura depois de `desenhar` a devolver.

<details><summary>Ver solução</summary>

`Coral.png` tem três linhas e devia ter uma. A figura nasce uma só vez, quando o ficheiro começa a correr, e cada chamada desenha por cima das anteriores.

```python
def desenhar(nome, minutos):
  """Devolve uma figura com a duração de cada mergulho."""
  fig, ax = plt.subplots()
  ax.plot(range(1, len(minutos) + 1), minutos, marker="o")
  ax.set_title(nome)
  ax.set_xlabel("Mergulho")
  ax.set_ylabel("Duração (min)")
  return fig
```

Apaga a linha com `plt.subplots()` que estava fora da função. No programa principal, fecha cada figura depois de a gravares.

```python
    figura.savefig(f"{nome}.png")
    plt.close(figura)
```

```python
def test_duas_baleias():
  a = desenhar("Alba", [12, 15, 9])
  b = desenhar("Bruma", [30, 34])
  assert len(a.axes[0].lines) == 1
  assert len(b.axes[0].lines) == 1
  assert list(b.axes[0].lines[0].get_ydata()) == [30, 34]
  plt.close(a)
  plt.close(b)
```

O teste precisa também de `import matplotlib.pyplot as plt`.

O teste entregue só faz uma chamada. O erro está no que sobra da anterior, como na lista partilhada da ficha 10.

A Dica conta três gráficos. Com mil baleias, ficavam mil figuras em memória. O Matplotlib avisa quando passam de 20. `desenhar` não a deve fechar, porque quem a chama ainda a quer gravar, mostrar ou testar. Fecha-a quem a pediu, quando já não precisa dela.

</details>

</details>

## 10. Descobre quando saiu o enxame · 20 min

Uma balança pesa uma colmeia todas as noites. `colmeia.csv`, no formato do Excel, guarda o dia e os quilos. Quando um enxame sai, a colmeia perde cerca de 2 kg num só dia.

Em `colmeia.py`, um ficheiro novo, escreve três funções.

- `ler(caminho)` devolve um dicionário, de cada dia para o peso em gramas, e a lista com os números das linhas recusadas. O dia é um inteiro a partir de 1. O peso vai de 10 a 80 kg, com vírgula ou ponto, e `round(quilos * 1000)` dá as gramas mais próximas. Recusa qualquer outro valor e as linhas com campos a mais ou a menos. Ignora as vazias. Se um dia se repetir, vale a última linha aceite. O cabeçalho está sempre certo.
- `maior_queda(pesos)` recebe esse dicionário. Entre cada medição e a seguinte, por ordem dos dias, procura a maior descida. Devolve o par com os dois dias. Num empate, vale o primeiro par. Se o peso nunca desce, devolve `None`.
- `desenhar(pesos)` devolve uma figura em quilos, com o gráfico que escolheres. Uma segunda linha, vermelha, une os dois dias da maior queda, se houver.

O programa principal mostra as linhas recusadas, grava `colmeia.png` e abre a figura. Escreve os testes em `test_colmeia.py`.

Que gráfico escolheste? Porquê?

___

Olha para a figura. Em que dia saiu o enxame? A função e a figura dão a mesma resposta?

___

- [ ] Vi a figura e li os números dos dois eixos.

<details><summary>Consultar dica</summary>

Escreve primeiro uma função que trata de uma só linha e lança `ValueError`, como na ficha 14. Um campo em falta vale `None`. Em `maior_queda`, ordena os dias e guarda a maior descida até ao momento. Que valor inicial faz com que uma subida nunca ganhe? Na figura, repara na distância entre os pontos vermelhos. Quantas noites passaram?

<details><summary>Ver solução</summary>

Este é um módulo possível, em `colmeia.py`.

```python
import csv
from pathlib import Path

import matplotlib.pyplot as plt


def medicao(linha):
  """Devolve o dia e as gramas. Lança ValueError se a linha não servir."""
  if None in linha or None in linha.values():
    raise ValueError("número errado de campos")
  dia = int(linha["dia"])
  quilos = float(linha["peso"].replace(",", "."))
  if dia < 1 or not 10 <= quilos <= 80:
    raise ValueError("valor fora dos limites")
  return dia, round(quilos * 1000)


def ler(caminho):
  """Devolve o peso de cada dia, em gramas, e as linhas recusadas."""
  pesos = {}
  recusadas = []
  with caminho.open(encoding="utf-8-sig", newline="") as f:
    leitor = csv.DictReader(f, delimiter=";")
    for linha in leitor:
      try:
        dia, gramas = medicao(linha)
      except ValueError:
        recusadas.append(leitor.line_num)
      else:
        pesos[dia] = gramas
  return pesos, recusadas


def maior_queda(pesos):
  """Devolve os dois dias entre os quais o peso mais desceu, ou None."""
  dias = sorted(pesos)
  par = None
  maior = 0
  for antes, depois in zip(dias, dias[1:]):
    descida = pesos[antes] - pesos[depois]
    if descida > maior:
      maior = descida
      par = antes, depois
  return par


def desenhar(pesos):
  """Devolve uma figura com o peso e a maior queda a vermelho."""
  fig, ax = plt.subplots()
  dias = sorted(pesos)
  ax.plot(dias, [pesos[dia] / 1000 for dia in dias], marker="o", label="Peso")
  par = maior_queda(pesos)
  if par is not None:
    quilos = [pesos[dia] / 1000 for dia in par]
    ax.plot(par, quilos, marker="o", color="red", label="Maior queda")
  ax.set_xlabel("Dia")
  ax.set_ylabel("Peso da colmeia (kg)")
  ax.legend()
  return fig


if __name__ == "__main__":
  pesos, recusadas = ler(Path("colmeia.csv"))
  print("Linhas recusadas", recusadas)
  print("Maior queda", maior_queda(pesos))
  figura = desenhar(pesos)
  figura.savefig("colmeia.png")
  plt.show()
```

Estes são os testes, em `test_colmeia.py`.

```python
import matplotlib.pyplot as plt
from colmeia import desenhar, ler, maior_queda


def escrever(caminho, linhas):
  """Grava um CSV do Excel com estas linhas de dados."""
  texto = "\n".join(["dia;peso"] + linhas) + "\n"
  caminho.write_text(texto, encoding="utf-8-sig")


def test_ler(tmp_path):
  p = tmp_path / "c.csv"
  escrever(p, ["3;30,5", "1;29.25", "", "3;31", "3;erro", "2;10", "4;80"])
  assert ler(p) == ({3: 31000, 1: 29250, 2: 10000, 4: 80000}, [6])


def test_gramas_mais_proximas(tmp_path):
  p = tmp_path / "c.csv"
  escrever(p, ["1;32,3", "2;32,001"])
  assert ler(p) == ({1: 32300, 2: 32001}, [])


def test_linhas_recusadas(tmp_path):
  p = tmp_path / "c.csv"
  linhas = ["0;30", "1;9,9", "1;80,1", "1", "1;", ";30", "1;30;x", "1,5;30", "1;nan"]
  escrever(p, linhas)
  assert ler(p) == ({}, [2, 3, 4, 5, 6, 7, 8, 9, 10])


def test_maior_queda():
  assert maior_queda({1: 5000, 2: 4000, 3: 4500, 4: 3000}) == (3, 4)
  assert maior_queda({9: 1000, 2: 4000, 5: 3500}) == (5, 9)
  assert maior_queda({1: 5000, 2: 4000, 3: 3000}) == (1, 2)
  assert maior_queda({1: 5001, 2: 5000}) == (1, 2)


def test_sem_queda():
  for pesos in [{}, {1: 5000}, {1: 5000, 2: 5000, 3: 6000}]:
    assert maior_queda(pesos) is None


def test_figura():
  fig = desenhar({3: 20000, 1: 30000, 2: 31500})
  ax = fig.axes[0]
  assert list(ax.lines[0].get_xdata()) == [1, 2, 3]
  assert list(ax.lines[0].get_ydata()) == [30, 31.5, 20]
  assert list(ax.lines[1].get_xdata()) == [2, 3]
  assert list(ax.lines[1].get_ydata()) == [31.5, 20]
  assert "kg" in ax.get_ylabel()
  plt.close(fig)


def test_figura_sem_queda():
  fig = desenhar({1: 30000, 2: 31000})
  assert len(fig.axes[0].lines) == 1
  plt.close(fig)
```

São recusadas as linhas 7, 13, 16, 17, 18 e 25. O 364 é um 36,4 sem a vírgula. Sem o limite de 80 kg, esse ponto esmagava todos os outros no fundo da figura.

Uma linha serve bem, porque os dias têm uma ordem e queres ver a evolução. O eixo não precisa de começar em 0. Os pontos mostram as noites com medição.

A função responde `(13, 17)`, uma descida de 2,6 kg. Na figura, o segmento vermelho atravessa quatro dias. Não há medições nas noites 14, 15 e 16 e não se sabe como o peso desceu. Pode ter sido um pouco por dia. Entre as noites 8 e 9, a colmeia perdeu 2,2 kg num só dia. É o sinal mais claro de um enxame, no dia 9.

A função está certa e os testes passam. Respondeu à pergunta que lhe fizeste, a maior descida entre duas medições. A pergunta sobre o enxame era outra, a maior descida num só dia. Foi a figura que te mostrou a diferença. Escreve também a dúvida. Outro enxame pode ter saído entre os dias 14 e 17.

`float("nan")` não dá erro. Mas nenhuma comparação com ele é verdadeira e a linha também é recusada.

O peso em gramas evita comparar números decimais. `37.0 - 34.8` não dá exatamente 2.2 e um empate podia perder-se.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Desenha quatro listas com os mesmos números · 15 min

Duas listas com a mesma média e o mesmo desvio padrão podem ser muito diferentes. Vais fabricar quatro.

Em `quatro.py`, um ficheiro novo, escreve duas funções.

- `acertar(valores, centro, dispersao)` devolve uma lista nova com a mesma forma, a média `centro` e o desvio padrão `dispersao`. Usa `mean` e `pstdev`. `dispersao` é positiva. Se os valores forem todos iguais, dá `ValueError`.
- `desenhar(listas)` recebe quatro listas e devolve uma figura com `plt.subplots(2, 2)`, uma lista por zona, todas com a mesma escala. `sharex=True` faz no eixo horizontal o que `sharey=True` faz no vertical.

Inventa quatro listas de oito valores, uma que sobe, uma que salta, uma com um só valor extremo e outra à tua escolha. Acerta-as todas para média 50 e desvio 10. Testa com `pytest.approx`.

Um relatório só traz a média e o desvio de cada lista. O que fica por saber?

___

<details><summary>Consultar dica</summary>

Tira a média a todos os valores. Que média têm agora? Se depois multiplicares todos por 3, o que acontece ao desvio? Por quanto tens de multiplicar para chegar ao desvio que queres? No fim, soma `centro`. `fig.axes` tem as quatro zonas numa só lista e `zip` junta cada uma à sua lista de valores.

<details><summary>Ver solução</summary>

```python
from statistics import mean, pstdev

import matplotlib.pyplot as plt

FORMAS = [
  [1, 2, 3, 4, 5, 6, 7, 8],
  [1, 9, 1, 9, 1, 9, 1, 9],
  [1, 1, 1, 1, 1, 1, 1, 9],
  [1, 4, 6, 7, 7, 6, 4, 1],
]


def acertar(valores, centro, dispersao):
  """Devolve uma lista com a mesma forma e com essa média e esse desvio."""
  desvio = pstdev(valores)
  if desvio == 0:
    raise ValueError("os valores são todos iguais")
  media = mean(valores)
  return [centro + (valor - media) * dispersao / desvio for valor in valores]


def desenhar(listas):
  """Devolve uma figura com quatro zonas, todas com a mesma escala."""
  fig, eixos = plt.subplots(2, 2, sharex=True, sharey=True)
  for ax, valores in zip(fig.axes, listas):
    ax.plot(range(1, len(valores) + 1), valores, marker="o")
  return fig


if __name__ == "__main__":
  figura = desenhar([acertar(forma, 50, 10) for forma in FORMAS])
  figura.savefig("quatro.png")
  plt.show()
```

```python
from statistics import mean, pstdev

import matplotlib.pyplot as plt
import pytest
from quatro import FORMAS, acertar, desenhar


def test_media_e_desvio():
  for forma in FORMAS:
    lista = acertar(forma, 50, 10)
    assert len(lista) == len(forma)
    assert mean(lista) == pytest.approx(50)
    assert pstdev(lista) == pytest.approx(10)


def test_mesma_forma():
  assert acertar([1, 3], 50, 10) == pytest.approx([40, 60])
  assert acertar([3, 1], 50, 10) == pytest.approx([60, 40])


def test_todos_iguais():
  with pytest.raises(ValueError):
    acertar([4, 4, 4], 50, 10)


def test_quatro_zonas():
  fig = desenhar([[1, 2], [3, 4], [5, 6], [7, 80]])
  desenhados = [list(ax.lines[0].get_ydata()) for ax in fig.axes]
  limites = {ax.get_ylim() for ax in fig.axes}
  plt.close(fig)
  assert desenhados == [[1, 2], [3, 4], [5, 6], [7, 80]]
  assert len(limites) == 1
```

As quatro zonas mostram uma subida constante, um ziguezague, uma linha deitada com um salto no fim e um arco. A média e o desvio são iguais nas quatro.

Fica por saber a ordem, a forma e se há valores extremos. Dois números resumem uma lista e deitam fora o resto. Desenha os dados antes de confiares no resumo.

</details>

</details>

### B. Não inventes a neve que falta · 10 min

Executa `neve.py`. Quanta neve parece haver no dia 7? ____ Quanta mediram? ____________

1. Escreve `com_falhas(medicoes)`. Recebe um dicionário, de cada dia para um valor, com pelo menos um dia. Devolve duas listas, com todos os dias do primeiro ao último e com os seus valores. Um dia sem medição tem `None`.
2. Usa-a em `desenhar`. O Matplotlib interrompe a linha em cada `None`. Falta um dia medido na figura? Qual? ____ Resolve. Num teste, `get_marker()` dá o marcador de uma linha.

Um colega usou 0 em vez de `None`. Que história contava o gráfico?

___

<details><summary>Consultar dica</summary>

O método `get` dos dicionários já devolve `None` quando falta uma chave. Uma linha precisa de dois pontos seguidos. Que dia está sozinho entre duas falhas? Como mostraste as medições no exercício 1?

<details><summary>Ver solução</summary>

No dia 7 parecem estar 36 cm. Ninguém mediu.

```python
def com_falhas(medicoes):
  """Devolve todos os dias e os seus valores, com None nos que faltam."""
  dias = list(range(min(medicoes), max(medicoes) + 1))
  return dias, [medicoes.get(dia) for dia in dias]


def desenhar(medicoes):
  """Devolve uma figura com a altura da neve em cada dia."""
  fig, ax = plt.subplots()
  dias, valores = com_falhas(medicoes)
  ax.plot(dias, valores, marker="o")
  ax.set_xlabel("Dia de janeiro")
  ax.set_ylabel("Neve (cm)")
  return fig
```

```python
import matplotlib.pyplot as plt
from neve import com_falhas, desenhar


def test_com_falhas():
  assert com_falhas({5: 0, 2: 7}) == ([2, 3, 4, 5], [7, None, None, 0])
  assert com_falhas({4: 9}) == ([4], [9])


def test_figura():
  fig = desenhar({1: 5, 3: 6, 4: 8})
  linha = fig.axes[0].lines[0]
  assert list(linha.get_xdata()) == [1, 2, 3, 4]
  assert list(linha.get_ydata()) == [5, None, 6, 8]
  assert linha.get_marker() == "o"
  plt.close(fig)
```

Sem `marker="o"`, o dia 9 desaparece. Tem uma falha de cada lado e não há segmento que o mostre. A linha perdia uma medição verdadeira sem nenhum aviso.

Com 0, a neve desaparecia toda no dia 6, voltava no 9 e desaparecia outra vez no 10. Zero é um valor medido e `None` diz que não sabes. O teste tem um dia com 0 para confirmar que os distingues.

</details>

</details>

### C. Corrige os círculos das tartarugas · 10 min

`ninhos.py` mostra com círculos quantos ninhos há em três praias. O argumento `s` de `scatter` recebe a **área** de cada ponto.

1. A praia do Sul tem 40 ninhos e a do Norte 10. Quantas vezes mais ninhos tem? ____ Quantas vezes maior é a área do círculo? ____
2. Escreve `areas(valores, maior)`. Devolve uma lista de áreas proporcionais aos valores, em que o maior valor fica com a área `maior`. Os valores não são negativos. Se forem todos 0, ou se não houver nenhum, as áreas também são 0 ou a lista fica vazia.
3. Usa-a com `maior=2000`. `ax.collections[0].get_sizes()` dá as áreas desenhadas. Testa.

Que gráfico escolhias para estes dados? Porquê?

___

<details><summary>Consultar dica</summary>

Que conta faz o programa a cada número antes de o entregar a `s`? Para `areas`, que fração do maior valor é cada um? Multiplica essa fração por `maior`. Que divisão falha se todos forem 0?

<details><summary>Ver solução</summary>

Tem 4 vezes mais ninhos e o círculo tem 16 vezes mais área. O programa eleva o número ao quadrado. Quem o escreveu queria um diâmetro proporcional aos ninhos. Mas quem olha compara a mancha toda.

```python
def areas(valores, maior):
  """Devolve áreas proporcionais aos valores. A maior de todas é maior."""
  if not any(valores):
    return [0 for valor in valores]
  topo = max(valores)
  return [valor / topo * maior for valor in valores]


def desenhar(praias, ninhos):
  """Devolve uma figura com um círculo para cada praia."""
  fig, ax = plt.subplots()
  ax.scatter(praias, [1, 1, 1], s=areas(ninhos, 2000))
  ax.margins(0.2)
  ax.set_title("Ninhos de tartaruga em cada praia")
  return fig
```

```python
import matplotlib.pyplot as plt
from ninhos import areas, desenhar


def test_areas():
  assert areas([10, 20, 40], 2000) == [500, 1000, 2000]
  assert areas([0, 5], 100) == [0, 100]
  assert areas([0, 0], 100) == [0, 0]
  assert areas([], 100) == []


def test_figura():
  fig = desenhar(["Norte", "Centro", "Sul"], [10, 20, 40])
  tamanhos = list(fig.axes[0].collections[0].get_sizes())
  plt.close(fig)
  assert tamanhos == [500, 1000, 2000]
```

Um gráfico de barras é melhor. São três categorias e é mais fácil comparar comprimentos do que áreas. Além disso, o eixo vertical destes círculos não quer dizer nada. Os círculos servem quando os outros dois eixos já estão ocupados, por exemplo num mapa.

</details>

</details>
