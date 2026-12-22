# 27 · Projeto final — Análise e visualização de dados

*Semana 14 · Aula A · 90 min*

**Projeto · 3 de 4.** O motor de pesquisa já responde a quem procura. Hoje és tu que perguntas. Que palavras dominam o catálogo? Vais contar, conferir, desenhar e escrever só o que os dados permitem dizer.

Clica em **Começar**. Trabalhas em `semana14/a`, que traz prontos os módulos da ficha 25. No fim, copias só os ficheiros novos para o projeto, em `semana13/a`. Se não acabaste a ficha 25, guarda primeiro os teus módulos com outro nome e copia também `texto.py`, `indice.py` e `catalogo.py`.

Escreve os testes em `test_analise.py`, se nada for dito em contrário. Se não conseguires avançar, copia a solução e continua.

## 1. Escolhe a medida · 5 min

Executa `medidas.py`. Mostra dois números para cada palavra.

O que conta o primeiro? ____________________ E o segundo? ____________________ Qual deles sabe o índice, sem os títulos? ____________

Para cada pergunta, escolhe a medida. Se estes dados não chegarem, escreve o que falta.

| Pergunta | Medida, ou o que falta |
| --- | --- |
| Em quantos títulos está `passo`? | |
| Que palavra se escreve mais vezes no catálogo? | |
| O interesse por Python está a crescer? | |
| Os leitores preferem jogos ou mapas? | |

<details><summary>Consultar dica</summary>

Procura `passo` em `titulos.txt` e conta das duas maneiras. O que faz um conjunto a um número repetido? Nas duas últimas perguntas, procura no ficheiro uma data ou um leitor.

<details><summary>Ver solução</summary>

```text
python 5 5
passo 5 8
de 7 8
```

O primeiro número conta títulos e o segundo conta ocorrências. `Passo a passo` vale 1 no primeiro e 2 no segundo. O índice só sabe responder ao primeiro. Guarda um conjunto de números para cada palavra e o mesmo número não entra duas vezes. As ocorrências têm de vir dos títulos.

A primeira pergunta pede títulos e a segunda pede ocorrências. As outras duas não têm resposta aqui. Para saber se o interesse cresce, faltam as datas. Para saber o que os leitores preferem, faltam as leituras ou as vendas. O catálogo só diz que títulos existem.

Escreve a pergunta antes de fazeres a conta. As duas medidas estão certas e respondem a perguntas diferentes.

</details>

</details>

## 2. Conta o trabalho escondido · 10 min

Executa `analise.py`. `contagens` diz em quantos títulos está cada palavra e passa no teste. Mas devia ler `indice.dados` uma só vez, porque cada leitura copia o índice inteiro.

1. O catálogo tem 81 palavras diferentes. Quantas cópias faz `contagens`? ____
2. Prova-o. No teste, escreve uma classe `IndiceFalso` com uma propriedade `dados`, que conta as leituras e devolve um dicionário pequeno. `contagens` aceita qualquer objeto que tenha `dados`. O teste tem de falhar.
3. Corrige `contagens`.
4. Confere sem o índice. A soma de todas as contagens tem de ser igual a que soma, feita só com os títulos? ____________________ Escreve esse teste com `titulos.txt`.

Se o catálogo tivesse dez vezes mais palavras, quantas vezes mais trabalho fazia a versão antiga?

___

**Para avançar:** a tua versão lê uma vez e a soma dá 143.

<details><summary>Consultar dica</summary>

Uma propriedade é um método, por isso pode mudar um atributo antes do `return`. Quantas vezes se calcula a expressão de um `for`? E a que está dentro dele? No passo 4, com quanto contribui `Passo a passo` para a soma? Que função retira as palavras repetidas de uma lista?

<details><summary>Ver solução</summary>

São 82 cópias, uma no `for` e outra por cada palavra.

```python
def contagens(indice: Indice) -> dict[str, int]:
  """Diz em quantos títulos está cada palavra. Lê o índice uma só vez."""
  return {palavra: len(numeros) for palavra, numeros in indice.dados.items()}
```

```python
from pathlib import Path

from analise import contagens
from catalogo import construir, ler_titulos
from texto import palavras


class IndiceFalso:
  """Faz de índice e conta quantas vezes lhe leem os dados."""

  def __init__(self):
    self.leituras = 0

  @property
  def dados(self):
    self.leituras += 1
    return {"sol": {1, 2}, "lua": {2}}


def test_le_o_indice_uma_vez():
  indice = IndiceFalso()
  assert contagens(indice) == {"sol": 2, "lua": 1}
  assert indice.leituras == 1


def test_soma_das_contagens():
  titulos = ler_titulos(Path("titulos.txt"))
  dados = contagens(construir(titulos))
  assert sum(dados.values()) == sum(len(set(palavras(titulo))) for titulo in titulos)
```

Cada título contribui com as suas palavras diferentes. A soma é 143. Com `len(palavras(titulo))`, sem o conjunto, dava 147, que é o número de ocorrências.

As duas versões devolvem o mesmo dicionário. Nenhum teste que só olhe para o resultado as distingue. Com dez vezes mais palavras, há dez vezes mais cópias e cada uma é dez vezes maior. São perto de 100 vezes mais trabalho.

A soma confere tudo de uma vez, mas não vê dois enganos que se compensem. É mais uma razão para manter o catálogo pequeno, contado à mão.

</details>

</details>

## 3. Escolhe as primeiras · 10 min

Em `analise.py`, escreve duas funções.

- `ocorrencias(titulos: list[str]) -> dict[str, int]` diz quantas vezes se escreve cada palavra em todos os títulos.
- `principais(dados: dict[str, int], quantas: int = 5) -> list[str]` devolve as palavras com os números mais altos, do maior para o menor. Nos empates, vale a ordem de `sorted`.

Testa-as com um catálogo pequeno. Depois, executa e compara na consola.

| Chamada | Palavras |
| --- | --- |
| `principais(dados)` | |
| `principais(ocorrencias(titulos))` | |
| `Counter(dados).most_common(5)` | |

A primeira e a terceira usam os mesmos números. Por que não dão as mesmas cinco palavras? ____________________ Qual das duas preferes num relatório?

___

`sorted(["zebra", "árvores"])` põe `árvores` no fim. Em que casos muda isto a resposta de `principais`? Onde deves avisar quem a usa?

___

**Para avançar:** `principais(dados)` dá `a`, `de`, `e`, `para` e `dados`.

<details><summary>Consultar dica</summary>

Junta os títulos num só texto e recorda quem conta por ti, na ficha 11. Para ordenar por dois critérios, a `key` devolve um tuplo. Para a terceira linha, importa `Counter` na consola. Por que ordem deixa `most_common` as palavras empatadas?

<details><summary>Ver solução</summary>

Junta `from collections import Counter` e `from texto import palavras` no início de `analise.py`.

```python
def ocorrencias(titulos: list[str]) -> dict[str, int]:
  """Diz quantas vezes se escreve cada palavra, em todos os títulos."""
  return dict(Counter(palavras(" ".join(titulos))))


def principais(dados: dict[str, int], quantas: int = 5) -> list[str]:
  """Devolve as palavras com os números mais altos.

  Nos empates, vale a ordem de sorted, que põe as letras com acento no fim.
  """
  return sorted(dados, key=lambda palavra: (-dados[palavra], palavra))[:quantas]
```

```python
from analise import contagens, ocorrencias, principais


def test_ocorrencias():
  titulos = ["Passo a passo", "", "A passo de caracol"]
  assert ocorrencias(titulos) == {"passo": 3, "a": 2, "de": 1, "caracol": 1}
  assert ocorrencias([]) == {}


def test_principais():
  dados = {"zebra": 1, "árvores": 1, "sol": 3, "arte": 1, "lua": 2}
  assert principais(dados) == ["sol", "lua", "arte", "zebra", "árvores"]
  assert principais(dados, 3) == ["sol", "lua", "arte"]
  assert principais({"rio": 1, "mar": 1}, 9) == ["mar", "rio"]
```

A segunda chamada dá `a`, `de`, `passo`, `e` e `para`. As três primeiras estão escritas oito vezes cada.

A terceira dá pares, com `a`, `e`, `de`, `para` e `python`. `dados` e `python` estão ambas em cinco títulos e só cabe uma. `most_common` deixa os empates pela ordem em que entraram no dicionário, e `python` é a primeira palavra do ficheiro. Se mudares a ordem dos títulos, a resposta pode mudar. Num relatório, prefere `principais`. A mesma pergunta dá sempre a mesma resposta.

Os acentos só contam nos empates. Mudam a ordem e podem deixar uma palavra de fora. A regra está na docstring e num teste, e assim deixa de ser um acaso. Se quisesses a ordem de um dicionário português, a `key` tinha de comparar as palavras sem acentos.

</details>

</details>

## 4. Decide o que ignorar · 10 min

A resposta anterior está certa. O que ficaste a saber sobre o tema do catálogo? ____________________

Precisas de uma lista de palavras a ignorar. Onde a aplicas? Prevê cada pesquisa.

| Sítio | `passo a passo` | `para` |
| --- | --- | --- |
| `palavras`, em `texto.py` | | |
| `Indice.adicionar`, em `indice.py` | | |
| `principais`, em `analise.py` | | |

1. Escreve a tua regra num comentário **antes** de veres o resultado. Que palavras não dizem de que trata um título?
2. Em `analise.py`, cria o conjunto `IGNORAR` com as palavras do catálogo que seguem a regra.
3. Junta a `principais` o parâmetro `ignorar: set[str] = IGNORAR`. `quantas` conta só as que ficam.
4. Escreve um teste que falhe se alguém aplicar a lista em `texto.py` ou em `indice.py`. Confirma. Faz `palavras` ignorar uma das palavras que testaste, vê o teste falhar e desfaz.

Um colega viu o resultado e ignorou também `passo`, «porque não é um tema». Que palavra entra na figura? ____________ O que lhe perguntas?

___

**Para avançar:** `principais(dados)` dá `dados`, `passo`, `python`, `chuva` e `jogos`.

<details><summary>Consultar dica</summary>

`palavras` trata os títulos e também as consultas. `adicionar` só trata os títulos. O que devolve `pesquisar` se uma das palavras pedidas não estiver no índice? Para o teste, pesquisa palavras da tua lista. Para os outros testes não dependerem dela, podes passar `set()`.

<details><summary>Ver solução</summary>

Ficaste a saber que está em português. `a` e `de` aparecem em quase todos os textos.

Em `texto.py`, `passo a passo` ainda encontra os cinco títulos, porque a consulta também perde o `a`. Mas `para` fica sem palavras e não encontra nada. Em `indice.py`, as duas pesquisas falham. O índice deixa de ter `a` e a consulta continua a pedi-la. Em `analise.py`, nada muda para quem pesquisa.

```python
# Palavras que só ligam outras: artigos, preposições, conjunções e «que».
IGNORAR = {
  "a", "à", "até", "com", "da", "das", "de", "dos",
  "e", "em", "na", "o", "para", "que", "uma",
}


def principais(
  dados: dict[str, int], quantas: int = 5, ignorar: set[str] = IGNORAR
) -> list[str]:
  """Devolve as palavras com os números mais altos, sem as ignoradas.

  Nos empates, vale a ordem de sorted, que põe as letras com acento no fim.
  """
  ficam = [palavra for palavra in dados if palavra not in ignorar]
  return sorted(ficam, key=lambda palavra: (-dados[palavra], palavra))[:quantas]
```

```python
def test_ignorar():
  dados = {"de": 9, "sol": 3, "mar": 2, "lua": 1}
  assert principais(dados, 2) == ["sol", "mar"]
  assert principais(dados, 2, set()) == ["de", "sol"]
  assert principais(dados, 2, {"sol", "de"}) == ["mar", "lua"]


def test_a_pesquisa_nao_ignora():
  indice = construir(["Passo a passo", "Jogos para dois"])
  assert indice.pesquisar("passo a passo") == [1]
  assert indice.pesquisar("a") == [1]
  assert indice.pesquisar("para") == [2]
  assert contagens(indice)["a"] == 1
```

A lista serve uma pergunta desta análise. O índice serve todas. `contagens` também fica completa, para que se possa conferir o que foi deixado de fora.

Se um teste do exercício 3 usar `a` ou `de`, passa a falhar. Não é um erro. O contrato mudou e esse teste tem de passar `set()`.

`IGNORAR` é partilhado por todas as chamadas, como a lista da ficha 10. Aqui não faz mal, porque nenhuma função o altera.

Sem `passo`, entra `mapas`. Pergunta ao colega que regra seguiu e se a escrevia antes de ver a figura. `passo` não é um tema, mas `cada` e `como` também não e ficaram. Uma lista feita para chegar ao resultado que queres não é uma análise. Outra regra pode ser boa. Escreve-a e aplica-a a todas as palavras.

</details>

</details>

## 5. Confere a percentagem de um colega · 10 min

`percentagem.py` diz que `python` está em 14.7% dos títulos. Parece bem e os testes passam. O contrato é este.

- Um título é uma linha com pelo menos uma palavra.
- O resultado tem uma casa decimal.
- Sem títulos, dá `ValueError`.

1. Faz a conta para `python` com lápis. ____ em ____ títulos, ou seja, ____%.
2. Que frases do contrato quebra o código? ____________________
3. Em `test_percentagem.py`, escreve um teste para cada uma. Têm de falhar. Depois, corrige.

Por que não deram os testes entregues pelo erro?

___

Outro colega dividiu 5 por 143, a soma das contagens, e obteve 3.5%. A que pergunta responde esse número?

___

As percentagens das 81 palavras somam mais de 400%. É um erro? Porquê?

___

**Para avançar:** `chuva` dá 12.1.

<details><summary>Consultar dica</summary>

Uma percentagem é uma parte de um total. A parte está certa. Quem entra no total? Olha para a linha 10 de `titulos.txt`. Para a última pergunta, em quantas palavras conta um só título?

<details><summary>Ver solução</summary>

São 5 em 33, perto de 15.2%. O catálogo tem 34 linhas, mas a linha 10 está vazia. O código divide por todas as linhas e, sem nenhuma, dá `ZeroDivisionError` em vez de `ValueError`.

```python
def percentagem(indice: Indice, titulos: list[str], palavra: str) -> float:
  """Devolve a percentagem de títulos com a palavra, com uma casa decimal.

  Uma linha sem palavras não é um título. Sem títulos, dá ValueError.
  """
  total = sum(1 for titulo in titulos if palavras(titulo))
  if total == 0:
    raise ValueError("não há títulos")
  return round(100 * len(indice.linhas(palavra)) / total, 1)
```

Precisas de `from texto import palavras`. Nos testes, junta `import pytest`.

```python
def test_linhas_sem_palavras():
  titulos = ["Sol", "", "Lua", "..."]
  assert percentagem(construir(titulos), titulos, "sol") == 50


def test_sem_titulos():
  for titulos in [[], ["", " - "]]:
    with pytest.raises(ValueError):
      percentagem(construir(titulos), titulos, "sol")
```

Os testes entregues não têm linhas vazias. Nesses catálogos, contar linhas e contar títulos dá o mesmo. O erro é de meio ponto e ninguém o nota a olhar. Num ficheiro com metade das linhas vazias, todas as percentagens ficavam a metade.

Os 3.5% respondem a outra pergunta. Se contares cada palavra uma vez por título, que parte dessas palavras é `python`? A conta está certa e a frase «3.5% dos títulos» está errada. Escreve sempre de que total é a percentagem.

A soma acima de 100% não é um erro. Cada título tem várias palavras e conta em todas elas. Só somam 100% as partes que não se sobrepõem.

</details>

</details>

## 6. Grava para outros conferirem · 10 min

Quem repetir a tua análise tem de obter os mesmos ficheiros. Em `analise.py`, escreve duas funções.

- `guardar(dados: dict, destino: Path) -> None` grava o dicionário em JSON e em UTF-8, com acentos legíveis e `indent=2`. Dois dicionários iguais dão ficheiros iguais, mesmo que tenham as chaves por outra ordem. Se a conversão falhar, o ficheiro anterior fica como estava. `sort_keys=True`, em `dumps`, escreve as chaves pela ordem de `sorted`.
- `onde(indice: Indice) -> dict[str, list[int]]` diz em que títulos está cada palavra, com os números por ordem crescente.

Na consola, que erro dá `guardar(indice.dados, Path("onde.json"))`? ____________ Porquê? ____________________

1. Testa cada frase.
2. No programa principal, grava `contagens.json` e `onde.json`. Abre-os e confere `chuva` com os títulos.

Um colega usou `list` em vez de `sorted` em `onde`. Os testes dele, com os títulos 1, 2 e 3, passaram. Experimenta `list({1, 2, 3})` e `list({4, 28, 14, 7})`. O que concluis sobre esses testes?

___

**Para avançar:** gravar duas vezes dá o mesmo texto.

<details><summary>Consultar dica</summary>

Recorda as opções da ficha 14 e o jogo que se perdeu a meio da gravação. `==` entre dicionários ignora a ordem das chaves. Como comparas os dois ficheiros sem perder essa diferença? Para o último teste de `onde`, junta títulos a um `Indice` com números altos e fora de ordem.

<details><summary>Ver solução</summary>

Dá `TypeError`, porque o JSON não tem conjuntos. `onde` troca cada um por uma lista.

```python
def guardar(dados: dict, destino: Path) -> None:
  """Grava em JSON, com as chaves por ordem. Se falhar, não toca no ficheiro."""
  texto = json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True)
  destino.write_text(texto, encoding="utf-8")


def onde(indice: Indice) -> dict[str, list[int]]:
  """Diz em que títulos está cada palavra, com os números por ordem."""
  return {palavra: sorted(numeros) for palavra, numeros in indice.dados.items()}
```

Precisas de `import json`. No fim do programa principal, junta estas linhas.

```python
  guardar(dados, Path("contagens.json"))
  guardar(onde(indice), Path("onde.json"))
```

Nos testes, junta `import json`, `import pytest` e `from indice import Indice`.

```python
def test_guardar(tmp_path):
  p = tmp_path / "a.json"
  guardar({"céu": 3, "ar": 1}, p)
  texto = p.read_text(encoding="utf-8")
  assert json.loads(texto) == {"céu": 3, "ar": 1}
  assert texto == '{\n  "ar": 1,\n  "céu": 3\n}'


def test_dicionarios_iguais_ficheiros_iguais(tmp_path):
  a = tmp_path / "a.json"
  b = tmp_path / "b.json"
  guardar({"sol": 2, "lua": 1}, a)
  guardar({"lua": 1, "sol": 2}, b)
  assert a.read_text(encoding="utf-8") == b.read_text(encoding="utf-8")


def test_erro_nao_apaga_o_anterior(tmp_path):
  p = tmp_path / "a.json"
  p.write_text("anterior", encoding="utf-8")
  with pytest.raises(TypeError):
    guardar({"sol": {1, 2}}, p)
  assert p.read_text(encoding="utf-8") == "anterior"


def test_onde():
  indice = Indice()
  for numero in [4, 28, 14, 7]:
    indice.adicionar(numero, "Chuva")
  indice.adicionar(7, "Sol")
  assert onde(indice) == {"chuva": [4, 7, 14, 28], "sol": [7]}
```

`chuva` está nos títulos 4, 7, 14 e 28. Em `contagens.json` vale 4.

`list({1, 2, 3})` sai por ordem e a outra não. A ordem de um conjunto não é garantida. Os testes do colega passavam por acaso e, neste catálogo, `list` já dá listas desordenadas. Escolhe dados que possam mostrar o erro.

`onde.json` é a prova de `contagens.json`. Quem duvidar de um número vai aos títulos.

</details>

</details>

## 7. Desenha a resposta · 10 min

`ax.barh(nomes, valores)` desenha barras deitadas. Os nomes ficam no eixo vertical, com espaço para palavras compridas. A primeira barra fica em baixo e `ax.invert_yaxis()` passa-a para cima.

Escreve `grafico(dados: dict[str, int], titulo: str = "Palavras em mais títulos")`, que devolve uma figura.

- Uma barra por palavra de `principais(dados)`, com a primeira em cima.
- O título recebido e o eixo horizontal identificado. `ax.locator_params(axis="x", integer=True)` só põe marcas em números inteiros.
- Sem palavras, a figura não tem barras.

| Para testar | O que dá |
| --- | --- |
| `[b.get_width() for b in ax.patches]` | O comprimento das barras |
| `[r.get_text() for r in ax.get_yticklabels()]` | Os nomes |
| `ax.yaxis_inverted()` | Se a ordem foi invertida |

1. Testa e fecha a figura em cada teste.
2. O programa principal grava `palavras.png` com um título que diga a conclusão. Depois, mostra a figura.
3. Na consola, executa `grafico({"constelações": 2}).savefig("teste.png")`. Abre o ficheiro. Que defeito vês? ____________________ Corrige com `plt.subplots(layout="constrained")`.

Por que não apanharam os teus testes esse defeito?

___

<details><summary>Consultar dica</summary>

Guarda as palavras de `principais` numa lista e usa-a para os nomes e para os valores. Se percorreres `dados`, que barras aparecem? Para o título, lê os números das primeiras palavras. Alguma ganha sozinha?

<details><summary>Ver solução</summary>

Precisas de `import matplotlib.pyplot as plt`, também nos testes.

```python
def grafico(dados: dict[str, int], titulo: str = "Palavras em mais títulos"):
  """Devolve uma figura com as palavras principais, da maior para a menor."""
  fig, ax = plt.subplots(layout="constrained")
  nomes = principais(dados)
  ax.barh(nomes, [dados[palavra] for palavra in nomes])
  ax.invert_yaxis()
  ax.locator_params(axis="x", integer=True)
  ax.set_xlabel("Número de títulos")
  ax.set_title(titulo)
  return fig
```

O programa principal acaba assim.

```python
  figura = grafico(dados, "dados, passo e python estão em 5 títulos cada")
  figura.savefig("palavras.png")
  plt.show()
```

```python
def test_grafico():
  fig = grafico({"lua": 1, "de": 9, "sol": 2, "ar": 1}, "O sol ganha")
  ax = fig.axes[0]
  assert [b.get_width() for b in ax.patches] == [2, 1, 1]
  assert [r.get_text() for r in ax.get_yticklabels()] == ["sol", "ar", "lua"]
  assert ax.yaxis_inverted()
  assert ax.get_xlim()[0] == 0
  assert all(marca == int(marca) for marca in ax.get_xticks())
  assert ax.get_title() == "O sol ganha"
  assert ax.get_xlabel() == "Número de títulos"
  plt.close(fig)


def test_grafico_sem_palavras():
  fig = grafico({})
  assert len(fig.axes[0].patches) == 0
  plt.close(fig)
```

Vês cinco barras deitadas que começam em 0. As três de cima, `dados`, `passo` e `python`, chegam a 5. `chuva` chega a 4 e `jogos` a 3.

«Python é a palavra mais usada» era um título falso. Há um empate de três. Os nomes ficam em minúsculas, como no índice.

Sem `layout="constrained"`, as primeiras letras de `constelações` ficam fora da folha. Os testes leem o nome guardado na figura, que está completo. Não sabem o que se vê. Abre sempre a imagem.

</details>

</details>

## 8. Corrige as conclusões · 5 min

Um colega escreveu estas frases por baixo da figura. Confere-as com `principais(dados, 8)` e os títulos. Reescreve-as para dizerem só o que os dados mostram.

| Frase | A tua versão |
| --- | --- |
| Há mais títulos de jogos do que de mapas | |
| A chuva é um dos temas principais | |
| Só cinco títulos tratam de programação | |

Que limite devias escrever ao lado da figura? ____________________

**Junta ao projeto.** Copia `analise.py` e `test_analise.py` para `semana13/a`.

**Para avançar:** passam lá os testes de `test_analise.py`.

<details><summary>Consultar dica</summary>

Que palavra ficou em sexto lugar e com que número? Lê os quatro títulos com `chuva`. Procura também um título sobre programação sem a palavra `python`. Uma palavra e um assunto são a mesma coisa?

<details><summary>Ver solução</summary>

- `jogos` e `mapas` estão em três títulos cada. A figura só mostra cinco palavras e o desempate deixou `mapas` de fora. Uma palavra que falta na figura não é uma palavra rara.
- A palavra `chuva` está em quatro títulos, sobre jogos, um guarda-chuva que falava e água para guardar. É a mesma palavra e não o mesmo tema.
- A palavra `python` está em cinco títulos. «Algoritmos e dados» também pode tratar de programação e não a tem. Contaste palavras, não assuntos.

Um bom limite é «as cinco palavras em mais títulos, sem as de ligação. `mapas` empata com `jogos`».

As contas estavam todas certas. O erro estava nas frases. Uma boa conclusão diz o que foi contado, em quantos títulos e o que ficou de fora.

Os dois ficheiros têm nomes novos e não tapam nenhum das fichas 25 e 26. Só quem copia os três módulos precisa de guardar os seus. Se ainda não tens a pasta `semana13/a`, clica primeiro em **Começar** na ficha 25.

</details>

</details>

## 9. Encontra títulos parecidos · 20 min

Quem gostou de um título quer ver outros parecidos. Em `semelhantes.py`, um ficheiro novo, escreve duas funções.

- `semelhanca(a: str, b: str, ignorar: set[str]) -> float` divide o número de palavras comuns aos dois títulos pelo número de palavras diferentes que há nos dois juntos. As repetidas contam uma vez e as de `ignorar` não contam. Se não sobrar nenhuma, devolve 0. `semelhanca("Sol e mar", "Mar e lua", {"e"})` dá 1/3.
- `mais_parecidos(titulos: list[str], quantos: int, ignorar: set[str]) -> list[tuple[int, int]]` devolve até `quantos` pares de números de títulos, do mais semelhante para o menos. Cada par aparece uma só vez, com o número menor primeiro. Nos empates, vale a ordem de `sorted` entre os pares. Só entram títulos com semelhança acima de 0.

O programa principal mostra três pares, com os títulos e a semelhança, primeiro com `set()` e depois com `IGNORAR`.

| `ignorar` | Primeiro par | Semelhança |
| --- | --- | --- |
| `set()` | | |
| `IGNORAR` | | |

Escreve os testes em `test_semelhantes.py`, com semelhanças calculadas à mão. Que erro revelam os dois mais importantes?

___

Lê os títulos dos dois primeiros pares. Tratam do mesmo? Conclui o que esta medida mostra e o que não mostra.

___

- [ ] Copiei `semelhantes.py` e `test_semelhantes.py` para `semana13/a`. Todos os testes passam.

<details><summary>Consultar dica</summary>

Transforma cada título num conjunto e retira o que não conta. Que operações da ficha 12 dão as palavras comuns e as dos dois juntos? Para percorreres os pares, onde começa o segundo ciclo, se o primeiro vai no título 3? Guarda também a semelhança enquanto ordenas. Que sinal lhe dás?

<details><summary>Ver solução</summary>

```python
# Procura títulos parecidos pelas palavras que têm em comum.
from pathlib import Path

from analise import IGNORAR
from catalogo import ler_titulos
from texto import palavras


def semelhanca(a: str, b: str, ignorar: set[str]) -> float:
  """Divide as palavras comuns pelas palavras diferentes dos dois títulos."""
  primeiras = set(palavras(a)) - ignorar
  segundas = set(palavras(b)) - ignorar
  juntas = primeiras | segundas
  if not juntas:
    return 0
  return len(primeiras & segundas) / len(juntas)


def mais_parecidos(
  titulos: list[str], quantos: int, ignorar: set[str]
) -> list[tuple[int, int]]:
  """Devolve os pares de números de títulos, do mais semelhante para o menos."""
  pares = []
  for i in range(len(titulos)):
    for j in range(i + 1, len(titulos)):
      valor = semelhanca(titulos[i], titulos[j], ignorar)
      if valor > 0:
        pares.append((-valor, i + 1, j + 1))
  return [(a, b) for valor, a, b in sorted(pares)[:quantos]]


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  for ignorar in [set(), IGNORAR]:
    print("Palavras ignoradas:", len(ignorar))
    for a, b in mais_parecidos(titulos, 3, ignorar):
      primeiro = titulos[a - 1]
      segundo = titulos[b - 1]
      valor = semelhanca(primeiro, segundo, ignorar)
      print(f"{valor:.2f}  {a}. {primeiro}  |  {b}. {segundo}")
```

O programa mostra estes pares.

```text
Palavras ignoradas: 0
0.50  32. Ciência de dados, passo a passo  |  33. A passo de caracol
0.40  5. ÁRVORES, grafos e labirintos  |  13. Mapas e labirintos
0.40  9. Python, passo a passo  |  19. Passo a passo: pão caseiro
Palavras ignoradas: 15
0.50  7. O guarda-chuva que falava  |  28. Guarda a chuva para o verão
0.33  1. Python para todos  |  2. Algoritmos em Python
0.33  1. Python para todos  |  9. Python, passo a passo
```

Estes são os testes, em `test_semelhantes.py`.

```python
from semelhantes import mais_parecidos, semelhanca


def test_semelhanca():
  assert semelhanca("Sol e mar", "Mar e lua", {"e"}) == 1 / 3
  assert semelhanca("Sol e mar", "Mar e lua", set()) == 2 / 4
  assert semelhanca("Sol, sol e mar", "MAR", set()) == 1 / 3
  assert semelhanca("Sol", "Sol!", set()) == 1
  assert semelhanca("Sol", "Lua", set()) == 0


def test_sem_palavras():
  assert semelhanca("", "", set()) == 0
  assert semelhanca("", "Sol", set()) == 0
  assert semelhanca("De", "de", {"de"}) == 0


def test_ordem_e_empates():
  titulos = ["Sol e mar", "Lua", "", "Mar e sol", "Sol", "Lua", "Sol e rio"]
  esperado = [(1, 4), (2, 6), (1, 7), (4, 7), (1, 5), (4, 5), (5, 7)]
  assert mais_parecidos(titulos, 20, set()) == esperado
  assert mais_parecidos(titulos, 3, set()) == esperado[:3]


def test_ignorar_muda_a_ordem():
  titulos = ["O sol e o mar", "O rio e a lua", "Mar alto"]
  assert mais_parecidos(titulos, 5, set()) == [(1, 2), (1, 3)]
  assert mais_parecidos(titulos, 5, {"o", "e", "a"}) == [(1, 3)]


def test_nada_em_comum():
  assert mais_parecidos(["Sol", "", "Lua"], 3, set()) == []
  assert mais_parecidos([], 3, set()) == []
```

`test_ordem_e_empates` apanha pares repetidos, um título comparado consigo próprio, títulos vazios e números que começam em 0. `test_semelhanca` apanha quem divide pela soma dos dois tamanhos e conta duas vezes as palavras comuns.

Nenhum dos dois primeiros pares trata do mesmo. Com `set()`, ganham `a`, `de` e `passo`, que não dizem o assunto. Com `IGNORAR`, os dois títulos têm `guarda` e `chuva`. Mas um fala de um guarda-chuva e o outro pede-te que guardes água. O índice separou o hífen e a ligação perdeu-se.

Uma boa conclusão é «estes títulos têm metade das palavras em comum». «Estes livros são parecidos» não se pode concluir. A medida também não junta `biblioteca` com `bibliotecas`, nem sabe que estrelas e constelações são do mesmo assunto.

A tua tabela depende da tua lista. Se ignorares também `todos`, o título 1 fica só com `python` e sobe para 0.50. Diz sempre que lista usaste.

Com 34 linhas comparas 561 pares. Com o dobro das linhas, são cerca de quatro vezes mais.

</details>

</details>

## Reserva · Três desafios opcionais

Trabalha em `semana14/a`. Cada desafio tem o seu ficheiro e os seus testes. Podes copiá-los para o projeto quando passarem.

### A. Mede o comprimento dos títulos · 10 min

Os títulos do catálogo são curtos? Em `tamanhos.py`, escreve duas funções.

- `tamanhos(titulos: list[str]) -> list[int]` devolve o número de palavras de cada título, pela ordem do catálogo. As repetidas contam. Uma linha sem palavras não é um título.
- `histograma(valores: list[int])` devolve uma figura com uma barra por cada número inteiro, do menor ao maior. Há sempre pelo menos um valor. Em `hist`, `align="left"` centra cada barra no início da sua classe.

| Medida | Só os títulos | Com a linha vazia |
| --- | --- | --- |
| Média | | |
| Mediana | | |

Olha para a figura. Que tamanho é mais comum? ____ Um colega conclui que os livros em português têm títulos curtos. O que lhe respondes?

___

<details><summary>Consultar dica</summary>

Para teres uma barra só para o 3, a classe vai de 3 a 4. Quantos limites precisas para os valores de 3 a 7? Recorda o que o Matplotlib faz a um valor igual ao último limite. Para a última pergunta, quem escolheu estes títulos?

<details><summary>Ver solução</summary>

```python
# Reserva A. Mede o comprimento dos títulos.
from pathlib import Path
from statistics import mean, median

import matplotlib.pyplot as plt
from catalogo import ler_titulos
from texto import palavras


def tamanhos(titulos: list[str]) -> list[int]:
  """Devolve o número de palavras de cada título, sem as linhas vazias."""
  contados = [len(palavras(titulo)) for titulo in titulos]
  return [quantas for quantas in contados if quantas > 0]


def histograma(valores: list[int]):
  """Devolve uma figura com uma barra por cada número de palavras."""
  fig, ax = plt.subplots()
  limites = range(min(valores), max(valores) + 2)
  ax.hist(valores, bins=limites, align="left", edgecolor="white")
  ax.set_xlabel("Palavras no título")
  ax.set_ylabel("Número de títulos")
  return fig


if __name__ == "__main__":
  valores = tamanhos(ler_titulos(Path("titulos.txt")))
  print(mean(valores), median(valores))
  histograma(valores).savefig("tamanhos.png")
  plt.show()
```

```python
import matplotlib.pyplot as plt
from tamanhos import histograma, tamanhos


def test_tamanhos():
  assert tamanhos(["Passo a passo", "", "Sol", " - "]) == [3, 1]
  assert tamanhos([]) == []


def test_histograma():
  fig = histograma([3, 5, 3, 6, 5, 5])
  ax = fig.axes[0]
  assert [b.get_height() for b in ax.patches] == [2, 0, 3, 1]
  assert ax.patches[0].get_x() + ax.patches[0].get_width() / 2 == 3
  assert ax.get_xlabel() == "Palavras no título"
  assert ax.get_ylabel() == "Número de títulos"
  plt.close(fig)
```

Sem a linha vazia, a média é perto de 4.45 e a mediana é 5. Com ela, são perto de 4.32 e 4.5. Um zero que não é um título puxa as duas para baixo.

A figura tem cinco barras, de 3 a 7. A mais alta é a do 5, com 14 títulos. Só três títulos passam de cinco palavras.

O último limite passa do maior valor. Com `range(3, 8)`, os títulos de 6 e de 7 palavras ficavam na mesma barra.

São 33 títulos escolhidos para este curso. Podes dizer que, neste catálogo, mais de metade dos títulos tem pelo menos cinco palavras. Sobre os livros em português não podes dizer nada.

</details>

</details>

### B. Descobre palavras que andam juntas · 15 min

Em `juntas.py`, escreve duas funções.

- `juntas(titulos: list[str], ignorar: set[str]) -> dict[tuple[str, str], int]` diz em quantos títulos aparece cada par de palavras diferentes. As duas palavras do par ficam pela ordem de `sorted`. As de `ignorar` não contam.
- `com_texto(pares: dict[tuple[str, str], int]) -> dict[str, int]` troca cada chave por um texto, com um espaço entre as duas palavras.

1. Que erro dá `guardar(juntas(titulos, IGNORAR), destino)`? ____________ Grava antes o resultado de `com_texto`.
2. O espaço nunca faz dois pares diferentes darem a mesma chave. Porquê? ____________________
3. Que funções de `analise.py` funcionam com este dicionário, sem as mudares? ____________________

Quantos pares há? ____ Quantos estão em mais do que um título? ____ O que podes concluir?

___

<details><summary>Consultar dica</summary>

Se as palavras de um título estiverem ordenadas e sem repetições, os pares saem já pela ordem certa. O segundo ciclo começa depois do primeiro. Que caracteres pode ter uma palavra, segundo `texto.py`?

<details><summary>Ver solução</summary>

```python
# Reserva B. Conta os pares de palavras no mesmo título.
from pathlib import Path

from analise import IGNORAR, guardar, principais
from catalogo import ler_titulos
from texto import palavras


def juntas(titulos: list[str], ignorar: set[str]) -> dict[tuple[str, str], int]:
  """Diz em quantos títulos aparece cada par de palavras."""
  pares = {}
  for titulo in titulos:
    ordenadas = sorted(set(palavras(titulo)) - ignorar)
    for i in range(len(ordenadas)):
      for j in range(i + 1, len(ordenadas)):
        par = ordenadas[i], ordenadas[j]
        pares[par] = pares.get(par, 0) + 1
  return pares


def com_texto(pares: dict[tuple[str, str], int]) -> dict[str, int]:
  """Troca cada par por um texto, para poder ser gravado em JSON."""
  return {" ".join(par): quantos for par, quantos in pares.items()}


if __name__ == "__main__":
  pares = com_texto(juntas(ler_titulos(Path("titulos.txt")), IGNORAR))
  guardar(pares, Path("juntas.json"))
  print(len(pares), "pares")
  for par in principais(pares, 3):
    print(par, pares[par])
```

```python
from juntas import com_texto, juntas


def test_juntas():
  titulos = ["Sol e mar", "Mar, mar e sol", "", "Lua"]
  assert juntas(titulos, {"e"}) == {("mar", "sol"): 2}
  todos = {("e", "rio"): 1, ("e", "sol"): 1, ("rio", "sol"): 1}
  assert juntas(["Sol e rio"], set()) == todos


def test_com_texto():
  assert com_texto({("mar", "sol"): 2, ("a", "b"): 1}) == {"mar sol": 2, "a b": 1}
  assert com_texto({}) == {}
```

Dá `TypeError`. No JSON, a chave de um objeto não pode ser um tuplo. Uma palavra só tem letras e algarismos, por isso nunca contém o espaço. Com `"-".join`, também não havia problema. Com uma letra, havia.

`principais`, `grafico` e `guardar` funcionam, porque só pedem um dicionário de textos para números. O nome do eixo continua certo, mas o título da figura tem de mudar.

Com a lista da solução há 96 pares e só `chuva guarda` está em dois títulos. É o par que o exercício 9 já tinha encontrado. Os outros aparecem uma vez. Com tão poucos títulos, quase nada se repete e não há nenhum padrão para mostrar. Essa também é uma conclusão.

</details>

</details>

### C. Junta palavras da mesma família · 10 min

`conta` e `contar` contam em separado. Em `familias.py`, escreve `familias(indice: Indice, letras: int) -> dict[str, int]`. Junta as palavras que começam pelas mesmas `letras` letras e diz em quantos títulos está cada família. As palavras mais curtas ficam de fora. `letras` é pelo menos 1.

Um colega soma as contagens. Com `{"conta": 1, "contar": 2}`, dá 3 a `cont`.

1. Que título inventado mostra que ele se engana? ____________________
2. Escreve o teste e a função.
3. Com quatro letras, a versão dele acerta em todo o catálogo. O que prova isso?

___

Com três letras, que duas palavras sem relação ficam juntas em `con`? ____________________

<details><summary>Consultar dica</summary>

Um título com as duas palavras conta uma ou duas vezes? A soma já perdeu essa informação. Onde estão os números dos títulos? Que operação junta dois conjuntos sem repetir?

<details><summary>Ver solução</summary>

```python
# Reserva C. Conta títulos por família de palavras.
from indice import Indice


def familias(indice: Indice, letras: int) -> dict[str, int]:
  """Diz em quantos títulos há palavras que começam pelas mesmas letras."""
  numeros = {}
  for palavra, titulos in indice.dados.items():
    if len(palavra) >= letras:
      inicio = palavra[:letras]
      numeros[inicio] = numeros.get(inicio, set()) | titulos
  return {inicio: len(titulos) for inicio, titulos in numeros.items()}
```

```python
from catalogo import construir
from familias import familias


def test_familias():
  indice = construir(["Conta e contar", "Contar o sol", "Sol e solo"])
  assert familias(indice, 4) == {"cont": 2, "solo": 1}
  assert familias(indice, 3) == {"con": 2, "sol": 2}
  assert familias(indice, 1) == {"c": 2, "e": 2, "o": 1, "s": 2}
```

«Conta e contar» é um só título e a soma conta-o duas vezes. As contagens não se podem somar, porque os grupos têm títulos em comum. É preciso voltar aos conjuntos e juntá-los com `|`.

Neste catálogo, nenhum título tem duas palavras com as mesmas quatro letras iniciais. Prova que os dados não chegam para mostrar o erro e não que a versão está certa. Com uma letra, a diferença aparece logo.

Em `con` ficam `conta` e `contar` com `constelações`. Cortar palavras é uma aproximação. Diz quantas letras usaste e confere as famílias antes de tirares conclusões.

</details>

</details>
