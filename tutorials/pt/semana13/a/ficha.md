# 25 · Projeto final — Arquitetura e integração de módulos

*Semana 13 · Aula A · 90 min*

**Projeto · 1 de 4.** Nas últimas quatro fichas vais construir um motor de pesquisa para um catálogo de títulos. Hoje divides o trabalho por módulos, escreves o contrato de cada um e procuras erros que só aparecem quando os juntas.

Clica em **Começar**. `semana13/a` é a pasta do projeto até ao fim do curso e as fichas 26 a 28 juntam-lhe mais ficheiros. Clica no código de um ficheiro `test_*.py` antes de usares **Ctrl+T**. Cada exercício continua o anterior e acaba com o que tem de funcionar antes de avançares. Se não conseguires avançar, copia a solução e continua.

## 1. Divide o trabalho por módulos · 10 min

Executa e lê `tudo.py`. Pesquisa em `titulos.txt`, num só ficheiro. O número de um título é o da sua linha.

Vais dividi-lo por três módulos. `catalogo.py` trata do ficheiro, `indice.py` guarda e procura palavras, e `consola.py`, na ficha 26, fala com o utilizador. Um bom módulo sabe pouco sobre os outros.

| Decisão | `catalogo.py` | `indice.py` | `consola.py` |
| --- | --- | --- | --- |
| O que faz | | | |
| O que não precisa de saber | | | |
| Que módulos importa | | | |

Experimenta a tua divisão com quatro pedidos.

| Pedido | O que muda |
| --- | --- |
| Os títulos passam a vir de um CSV | |
| A resposta passa de `[1, 2]` para `1, 2` | |
| O índice guarda listas em vez de conjuntos | |
| `python` também encontra `Python,` com vírgula | |

Que regra sobre o texto está escrita duas vezes em `tudo.py`? ____________________ O que acontece se mudares só uma?

___

<details><summary>Consultar dica</summary>

Para cada linha de `tudo.py`, pergunta que módulo a devia ter. Quem recebe um índice já pronto precisa de saber de onde vieram os títulos? Para a última pergunta, compara o que o programa faz a um título com o que faz à consulta.

<details><summary>Ver solução</summary>

Esta é uma divisão possível.

```text
catalogo.py  lê o ficheiro e numera os títulos
             não sabe como o índice guarda as palavras nem quem pergunta
             importa indice.py
indice.py    guarda em que títulos está cada palavra e responde
             não sabe que há um ficheiro nem uma consola
             não importa nenhum módulo do projeto
consola.py   lê consultas e mostra respostas
             não sabe de onde vieram os títulos nem como se procura
             recebe um índice pronto e não importa catalogo.py
```

O CSV só muda `catalogo.py`. O formato da resposta só muda `consola.py`. As listas só mudam `indice.py`. Quando um pedido muda um só módulo, a divisão é boa para esse pedido.

A vírgula é diferente. A regra `.lower().split()` está escrita duas vezes, uma para os títulos e outra para a consulta. Se mudares só uma, o índice guarda palavras que a consulta nunca procura. Não há nenhum erro, só respostas em falta. O exercício 7 trata disso.

</details>

</details>

## 2. Escreve os tipos no contrato · 5 min

Uma **anotação de tipo** diz o que uma função recebe e devolve.

```python
def repetir(texto: str, vezes: int) -> list[str]:
  return [texto] * vezes
```

`-> None` diz que não devolve nada. `dict[str, int]` vai de textos para inteiros.

Em `indice.py` está a classe da ficha 20. Anota `dados`, `adicionar`, `linhas` e `pesquisar`. `self` não se anota. Executa e cria `i = Indice()`.

| Instrução, pela ordem | Previsão | Valor ou erro |
| --- | --- | --- |
| `i.adicionar("1", "Sol")` | | |
| `i.pesquisar("sol")` | | |
| `i.adicionar(2, "Sol")` | | |
| `i.pesquisar("sol")` | | |

Em que linha está o engano? ____ E o erro? ____ O que mostra `help(Indice.adicionar)`? ____________

**Para avançar:** `test_indice.py` passa.

<details><summary>Consultar dica</summary>

Que valores guarda o dicionário do índice? Escreve primeiro o tipo do conjunto e depois o do dicionário que o contém. Na tabela, o Python compara as anotações com os argumentos? Pensa no que `sorted` faz a um texto e a um inteiro.

<details><summary>Ver solução</summary>

```python
  @property
  def dados(self) -> dict[str, set[int]]:

  def adicionar(self, numero: int, titulo: str) -> None:

  def linhas(self, palavra: str) -> set[int]:

  def pesquisar(self, consulta: str) -> list[int]:
```

A primeira chamada não mostra nada, apesar de `"1"` não ser um `int`. A segunda dá `['1']`. A terceira não mostra nada e a quarta dá `TypeError`, porque `sorted` não consegue comparar um texto com um inteiro.

O engano está na primeira linha e o erro só aparece na quarta. O Python não verifica as anotações quando o programa corre. Servem para quem lê e aparecem no `help`. Dizem de que tipo são os valores. O resto do contrato continua na docstring e nos testes.

</details>

</details>

## 3. Lê os títulos · 10 min

Em `catalogo.py`, completa `ler_titulos(caminho: Path) -> list[str]`. O nome de uma classe também serve de tipo.

- Cada linha dá um título, sem `\n` nem espaços nas pontas.
- Uma linha vazia, ou só com espaços, dá `""`.
- Se o ficheiro tiver a marca do Excel, ela não faz parte do título.
- Um ficheiro em falta dá `FileNotFoundError`.

Decide pelo contrato, antes de programares.

| Conteúdo do ficheiro | Lista |
| --- | --- |
| `"Sol\nLua"` | |
| `"Sol\n\n Lua \n"` | |
| `""` | |
| `"\n"` | |

Em `test_catalogo.py`, testa a tabela, a marca e o ficheiro em falta.

O contrato tem uma lacuna. O que acontece com um ficheiro em `cp1252` e acentos? ____________________ Decide se a função deve tratar esse caso e escreve a frase que falta.

___

**Para avançar:** `test_catalogo.py` passa.

<details><summary>Consultar dica</summary>

Um ciclo sobre o ficheiro dá uma linha de cada vez, incluindo as vazias. Que método limpa as pontas? Que codificação da ficha 14 retira a marca e também lê ficheiros sem ela? Para a lacuna, pergunta quem sabe o que mostrar ao utilizador.

<details><summary>Ver solução</summary>

```python
def ler_titulos(caminho: Path) -> list[str]:
  """Devolve um título por linha. Uma linha vazia dá um título vazio."""
  with caminho.open(encoding="utf-8-sig") as f:
    return [linha.strip() for linha in f]
```

As listas são `['Sol', 'Lua']`, `['Sol', '', 'Lua']`, `[]` e `['']`. O último ficheiro tem uma linha, que está vazia.

```python
import pytest
from catalogo import ler_titulos, palavras


def test_casos_dificeis(tmp_path):
  p = tmp_path / "titulos.txt"
  casos = [
    ("Sol\nLua", ["Sol", "Lua"]),
    ("Sol\n\n Lua \n", ["Sol", "", "Lua"]),
    ("Sol\n  \nLua\n", ["Sol", "", "Lua"]),
    ("", []),
    ("\n", [""]),
  ]
  for conteudo, esperado in casos:
    for codificacao in ["utf-8", "utf-8-sig"]:
      p.write_text(conteudo, encoding=codificacao)
      assert ler_titulos(p) == esperado


def test_ficheiro_em_falta(tmp_path):
  with pytest.raises(FileNotFoundError):
    ler_titulos(tmp_path / "ausente.txt")
```

Com `"utf-8"`, o primeiro título ficava `'\ufeffSol'`. No ecrã parece igual e `sol` não o encontrava.

Com acentos em `cp1252`, aparece `UnicodeDecodeError`. Uma boa frase é «um ficheiro que não esteja em UTF-8 dá `UnicodeDecodeError`». A função não sabe se quem a chama quer mostrar uma mensagem ou tentar outro ficheiro. Deixa passar o erro, como faz com o ficheiro em falta.

</details>

</details>

## 4. Numera os títulos · 5 min

Um **teste unitário** verifica uma função sozinha. Um **teste de integração** verifica vários módulos juntos, como o de `test_integracao.py`.

1. Completa `construir(titulos: list[str]) -> Indice`. O primeiro título tem o número 1 e os vazios também contam. Anota `carregar`.
2. Junta um teste de integração, com uma linha vazia entre dois títulos.
3. Executa `catalogo.py` e confere com o ficheiro. Que linhas faltam em `PYTHON`? ____ E em `dados dados`? ____ O exercício 6 trata disto.

Se `ler_titulos` retirasse os títulos vazios, `construir` deixava de cumprir o seu contrato? E as respostas do programa?

___

**Para avançar:** passam os testes de `test_integracao.py`.

<details><summary>Consultar dica</summary>

`construir` recebe uma lista e não sabe que houve um ficheiro. `enumerate` dá-te o número. Para conferires, procura a palavra em `titulos.txt` e repara no caráter que vem logo a seguir.

<details><summary>Ver solução</summary>

```python
def construir(titulos: list[str]) -> Indice:
  """Devolve um índice com os títulos numerados a partir de 1."""
  indice = Indice()
  for numero, titulo in enumerate(titulos, start=1):
    indice.adicionar(numero, titulo)
  return indice


def carregar(caminho: Path) -> Indice:
  """Lê o ficheiro e devolve o índice."""
  return construir(ler_titulos(caminho))
```

```python
def test_linha_vazia_no_meio(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Sol\n\nLua\n", encoding="utf-8")
  indice = carregar(p)
  assert indice.pesquisar("sol") == [1]
  assert indice.pesquisar("lua") == [3]
```

`PYTHON` dá `[1, 2, 27, 31]` e falta a linha 9. `dados dados` dá `[3, 12, 22]` e faltam a 8 e a 32. Nas três, a palavra tem pontuação colada.

Sem os títulos vazios, `construir` e `Indice` continuavam a cumprir os seus contratos, mas `lua` dava `[2]`. A culpa era de `ler_titulos`, que perdia informação de que outro módulo precisava. Até o teste entregue de `ler_titulos` passava, porque não tem linhas vazias. Um teste de `construir` com uma lista escrita à mão também não o mostrava.

</details>

</details>

## 5. Revê o código de um colega · 10 min

`colega.py` tem outra versão de `carregar` e passa nos testes de `test_colega.py`. O contrato é este.

- Devolve um índice novo, só com os títulos desse ficheiro.
- O número de um título é o da sua linha.
- Um ficheiro em falta dá `FileNotFoundError`.

O código quebra as três frases. Descobre onde, só a ler.

| Código | O que falha | O que vê quem usa o programa |
| --- | --- | --- |
| | | |
| | | |
| | | |

1. Em `test_colega.py`, escreve um teste para cada falha. Confirma que os três falham.
2. Não corrijas `colega.py`. Depois, no teste, troca o `import` por `from catalogo import carregar`.

Que falha é a pior? Porquê?

___

**Para avançar:** a tua versão de `carregar` passa nos cinco testes.

<details><summary>Consultar dica</summary>

Quando é criado um valor por omissão, em cada chamada ou uma só vez? Recorda a mesa da ficha 10. O que retira `strip` a um texto que começa por `\n`? Imagina também que alguém escreve mal o nome do ficheiro. O que recebe?

<details><summary>Ver solução</summary>

`indice: Indice = Indice()` cria um só índice, quando o Python lê o `def`. Todas as chamadas juntam títulos ao mesmo. Quem carregar dois catálogos recebe respostas misturadas.

`texto.strip()` retira também as linhas vazias do início. Todos os números descem e a resposta indica o título errado.

`except OSError` devolve um índice sem os títulos pedidos. Quem se enganou no nome do ficheiro vê todas as pesquisas sem resultados e pensa que o catálogo não tem nada.

```python
import pytest
from colega import carregar


def test_dois_ficheiros(tmp_path):
  a = tmp_path / "a.txt"
  b = tmp_path / "b.txt"
  a.write_text("Vento\n", encoding="utf-8")
  b.write_text("Neve\n", encoding="utf-8")
  carregar(a)
  assert carregar(b).pesquisar("vento") == []


def test_linha_vazia_no_inicio(tmp_path):
  p = tmp_path / "c.txt"
  p.write_text("\n\nPonte\n", encoding="utf-8")
  assert carregar(p).pesquisar("ponte") == [3]


def test_ficheiro_em_falta(tmp_path):
  with pytest.raises(FileNotFoundError):
    carregar(tmp_path / "ausente.txt")
```

Os testes entregues usavam palavras diferentes e não davam pela partilha. A linha vazia estava no meio, onde `strip` não chega.

Podes defender qualquer das três. Nenhuma mostra um erro. A do ficheiro em falta é a mais fácil de provocar e a partilha é a mais difícil de encontrar, porque cada catálogo funciona sozinho.

Os mesmos testes servem para as duas versões, porque só dependem do contrato.

</details>

</details>

## 6. Decide o que é uma palavra · 10 min

No exercício 4, o índice guardou `python,` com a vírgula. A docstring de `palavras` não diz o que é uma palavra. O hífen, por exemplo, pode separar, desaparecer ou ficar. Aplica cada regra ao título «O guarda-chuva que falava» e à consulta. Quais o encontram?

| O hífen | `guarda-chuva` | `chuva` | `guardachuva` |
| --- | --- | --- | --- |
| Separa | | | |
| Desaparece | | | |
| Fica | | | |

Qual preferes? Porquê?

___

No projeto, só pertencem às palavras os caracteres em que `isalnum` dá `True`. Qualquer outro separa, como um espaço.

1. Em `catalogo.py`, reescreve `palavras(texto: str) -> list[str]` e a docstring. A ordem e as repetições mantêm-se.
2. Testa vírgulas, hífenes, maiúsculas com acento e um texto só com pontuação.
3. Em `construir`, passa a `adicionar` o texto `" ".join(palavras(titulo))`.

Que título fica mal servido por esta regra? ____________________

**Para avançar:** `PYTHON` dá `[1, 2, 9, 27, 31]`.

<details><summary>Consultar dica</summary>

Constrói um texto novo, caráter a caráter. O que pões no lugar de uma vírgula para que `split` faça o resto? Para a última pergunta, pensa em nomes em que um símbolo faz diferença, como os de algumas linguagens de programação.

<details><summary>Ver solução</summary>

Se o hífen separa, `guarda-chuva` e `chuva` encontram o título. Se desaparece, encontram-no `guarda-chuva` e `guardachuva`. Se fica, só `guarda-chuva`. Separar permite encontrar o título por qualquer das partes.

```python
def palavras(texto: str) -> list[str]:
  """Devolve as palavras em minúsculas, só com letras e algarismos.

  Qualquer outro caráter separa palavras. Mantém a ordem e as repetições.
  """
  limpo = ""
  for c in texto.lower():
    if c.isalnum():
      limpo += c
    else:
      limpo += " "
  return limpo.split()
```

```python
def construir(titulos: list[str]) -> Indice:
  """Devolve um índice com os títulos numerados a partir de 1."""
  indice = Indice()
  for numero, titulo in enumerate(titulos, start=1):
    indice.adicionar(numero, " ".join(palavras(titulo)))
  return indice
```

```python
def test_pontuacao():
  assert palavras("Python, passo a passo!") == ["python", "passo", "a", "passo"]
  assert palavras("Sol,mar") == ["sol", "mar"]
  assert palavras("O guarda-chuva") == ["o", "guarda", "chuva"]
  assert palavras("ÁRVORES (2)") == ["árvores", "2"]
  assert palavras(" ... - ") == []
```

`replace(",", "")` resolvia a vírgula, mas `Sol,mar` ficava uma só palavra e faltavam todos os outros sinais.

«Guia de C++» fica com a palavra `c`, tal como «Guia de C». Nenhuma regra serve para tudo. Importa escolher uma, escrevê-la e aplicá-la sempre.

</details>

</details>

## 7. Descobre o erro entre dois módulos · 10 min

Todos os testes passam. Executa `catalogo.py` e experimenta na consola.

| Expressão | Resultado |
| --- | --- |
| `indice.pesquisar("guarda chuva")` | |
| `indice.pesquisar("guarda-chuva")` | |

Por que são diferentes? ____________________

1. Em `test_integracao.py`, escreve um teste em que cada título com palavras, usado como consulta, se encontra a si próprio. Tem de falhar.
2. A regra só pode existir num sítio. Em `indice.py`, junta `from catalogo import palavras` e executa `catalogo.py`. Que erro aparece? ____________ É uma **importação circular**. Que módulos se importam um ao outro? ____________________ Desfaz.
3. Muda `palavras` para `texto.py`, um ficheiro novo. `catalogo.py` e `indice.py` importam-na de lá.
4. Usa-a nos três métodos de `Indice` que tratam texto. `linhas` devolve um conjunto vazio se o texto não tiver exatamente uma palavra. `construir` volta a passar o título original.

**Para avançar:** passam todos os testes, sem mudares os que já existiam.

<details><summary>Consultar dica</summary>

Segue a consulta `guarda-chuva` dentro de `pesquisar`. Que palavra procura no dicionário? No passo 2, quem importa quem? Desenha as setas entre os ficheiros. No passo 3, `texto.py` não precisa de importar nenhum módulo do projeto.

<details><summary>Ver solução</summary>

Dão `[7, 28]` e `[]`. `construir` guardou `guarda` e `chuva`. `Indice` ainda usa a regra antiga e procura `guarda-chuva` como uma só palavra. Cada módulo cumpre o que os seus testes pedem e nenhum teste junta um título e uma consulta com pontuação.

```python
from catalogo import carregar, construir


def test_cada_titulo_encontra_se():
  titulos = ["Python, passo a passo", "Guarda-chuva", "", "ÁRVORES!", "Sol/mar"]
  indice = construir(titulos)
  for numero, titulo in enumerate(titulos, start=1):
    if titulo:
      assert numero in indice.pesquisar(titulo)
```

No passo 2 aparece `ImportError`. `catalogo.py` importa `indice.py`, que por sua vez importa `catalogo.py`. Um dos módulos ainda vai a meio quando o outro lhe pede um nome que não existe. A regra não pertence a nenhum dos dois. Fica num módulo que ambos podem importar. A mensagem pode aconselhar-te a mudar o nome do ficheiro. Aqui não é esse o problema.

`texto.py` tem só a função.

```python
# Diz o que é uma palavra.


def palavras(texto: str) -> list[str]:
  """Devolve as palavras em minúsculas, só com letras e algarismos.

  Qualquer outro caráter separa palavras. Mantém a ordem e as repetições.
  """
  limpo = ""
  for c in texto.lower():
    if c.isalnum():
      limpo += c
    else:
      limpo += " "
  return limpo.split()
```

Este é `indice.py`.

```python
# Guarda em que títulos aparece cada palavra e responde às consultas.
import copy

from texto import palavras


class Indice:
  """Um índice invertido, de cada palavra para os números dos títulos."""

  def __init__(self):
    self._dados = {}

  @property
  def dados(self) -> dict[str, set[int]]:
    """Uma cópia do dicionário, de cada palavra para os números."""
    return copy.deepcopy(self._dados)

  def adicionar(self, numero: int, titulo: str) -> None:
    """Acrescenta o número a cada palavra do título."""
    for palavra in palavras(titulo):
      if palavra not in self._dados:
        self._dados[palavra] = set()
      self._dados[palavra].add(numero)

  def linhas(self, palavra: str) -> set[int]:
    """Devolve um conjunto novo com os números dos títulos com a palavra.

    Se o texto não tiver exatamente uma palavra, o conjunto fica vazio.
    """
    partes = palavras(palavra)
    if len(partes) != 1:
      return set()
    return self._dados.get(partes[0], set()).copy()

  def pesquisar(self, consulta: str) -> list[int]:
    """Devolve, por ordem, os números dos títulos com todas as palavras."""
    pedidas = palavras(consulta)
    if not pedidas:
      return []
    resultado = self.linhas(pedidas[0])
    for palavra in pedidas[1:]:
      resultado &= self.linhas(palavra)
    return sorted(resultado)
```

E este é `catalogo.py`.

```python
# Lê o catálogo e constrói o índice.
from pathlib import Path

from indice import Indice
from texto import palavras


def ler_titulos(caminho: Path) -> list[str]:
  """Devolve um título por linha. Uma linha vazia dá um título vazio."""
  with caminho.open(encoding="utf-8-sig") as f:
    return [linha.strip() for linha in f]


def construir(titulos: list[str]) -> Indice:
  """Devolve um índice com os títulos numerados a partir de 1."""
  indice = Indice()
  for numero, titulo in enumerate(titulos, start=1):
    indice.adicionar(numero, titulo)
  return indice


def carregar(caminho: Path) -> Indice:
  """Lê o ficheiro e devolve o índice."""
  return construir(ler_titulos(caminho))


if __name__ == "__main__":
  indice = carregar(Path("titulos.txt"))
  for consulta in ["PYTHON", "python algoritmos", "dados dados", "python redes"]:
    print(consulta, indice.pesquisar(consulta))
```

Junta este teste a `test_indice.py`.

```python
def test_a_mesma_regra_em_todos_os_metodos():
  indice = Indice()
  indice.adicionar(1, "Guarda-chuva")
  assert indice.dados == {"guarda": {1}, "chuva": {1}}
  assert indice.linhas("CHUVA!") == {1}
  assert indice.linhas("guarda-chuva") == set()
  assert indice.linhas("...") == set()
  assert indice.pesquisar("chuva?") == [1]
```

`catalogo.py` já não usa `palavras`, mas continua a importá-la. Assim, `from catalogo import palavras` funciona nos testes que já existiam. A função mudou de casa e a interface ficou igual.

</details>

</details>

## 8. Compara com quem lê tudo · 10 min

1. Em `referencia.py`, um ficheiro novo, escreve `procurar(titulos: list[str], consulta: str) -> list[int]`. Tem o contrato de `pesquisar`, mas lê todos os títulos e não usa `Indice`.
2. Executa `sorteio.py`. Quantas consultas têm resultados? ____ Em quantas acertava um `pesquisar` que devolvesse sempre `[]`? ____
3. Muda `sortear`. Escolhe ao acaso um só título e, dele, até três palavras, por uma ordem qualquer. Um título vazio dá uma consulta vazia. E agora, quantas têm resultados? ____
4. Em `test_integracao.py`, compara as duas pesquisas em 500 consultas sorteadas a partir de `titulos.txt`.

As duas usam a mesma função `palavras`. Que erros nunca encontra esta comparação?

___

**Para avançar:** o teste passa e falha se trocares `&=` por `|=` em `pesquisar`.

<details><summary>Consultar dica</summary>

Para cada título, compara dois conjuntos com `<=`, como na ficha 12. O que faz essa comparação se a consulta não tiver palavras? Em `sortear`, `shuffle` baralha a lista das palavras e uma fatia tira as primeiras, mesmo que haja menos de três.

<details><summary>Ver solução</summary>

```python
# 8. Pesquisa sem índice, para confirmar as respostas.
from texto import palavras


def procurar(titulos: list[str], consulta: str) -> list[int]:
  """Faz o mesmo que Indice.pesquisar, mas lê todos os títulos."""
  pedidas = set(palavras(consulta))
  if not pedidas:
    return []
  numeros = []
  for numero, titulo in enumerate(titulos, start=1):
    if pedidas <= set(palavras(titulo)):
      numeros.append(numero)
  return numeros
```

```python
def sortear(titulos: list[str], gerador: Random) -> str:
  """Devolve uma consulta com até três palavras do mesmo título."""
  escolhidas = palavras(gerador.choice(titulos))
  gerador.shuffle(escolhidas)
  return " ".join(escolhidas[:gerador.randint(1, 3)])
```

```python
from pathlib import Path
from random import Random

from catalogo import carregar, construir, ler_titulos
from referencia import procurar
from sorteio import sortear


def test_igual_a_referencia():
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  gerador = Random(25)
  for i in range(500):
    consulta = sortear(titulos, gerador)
    assert indice.pesquisar(consulta) == procurar(titulos, consulta), consulta
```

Com três palavras de todo o catálogo, só 32 das 1000 consultas têm resultados. Uma função que devolvesse sempre `[]` acertava nas outras 968. Muitas repetições não chegam, se quase todas fizerem a mesma pergunta fácil.

Com palavras do mesmo título, mais de 950 têm resultados. As outras vêm da linha vazia. O número exato depende da forma como sorteias.

A comparação nunca encontra um erro em `palavras`. Se a regra perdesse os acentos ou os algarismos, as duas pesquisas falhavam da mesma maneira. Para isso tens os testes do exercício 6, com respostas escritas à mão.

</details>

</details>

## 9. Pesquisa uma frase exata · 20 min

`guarda-chuva` também encontra «Guarda a chuva para o verão». O índice sabe que palavras há em cada título, mas não a ordem. Em `frases.py`, um ficheiro novo, escreve duas funções.

- `seguidas(todas: list[str], pedidas: list[str]) -> bool` diz se as palavras pedidas aparecem em `todas` seguidas e pela mesma ordem. Sem palavras pedidas, devolve `False`.
- `pesquisar_frase(indice: Indice, titulos: list[str], frase: str) -> list[int]` devolve, por ordem crescente, os números dos títulos com a frase. `titulos` é a lista que deu origem ao índice. Só lê os títulos que o índice indicar.

A regra das palavras é a do projeto. `"Python passo"` encontra «Python, passo a passo». Nenhuma função altera o que recebe.

O programa principal mostra as duas pesquisas para cada frase.

| Frase | `pesquisar` | `pesquisar_frase` |
| --- | --- | --- |
| `guarda-chuva` | | |
| `passo a passo` | | |
| `a passo` | | |

Planeia os testes antes de programares. Um deles falha se a função ler um título que o índice não indicou.

| Caso de teste | Erro que revela |
| --- | --- |
| | |
| | |
| | |

Um colega procura a frase com `in`, dentro do título inteiro em minúsculas. Que título do catálogo encontra por engano com `a passo`? ____________________

Outro quer `pesquisar_frase` como método de `Indice`. Que informação falta à classe?

___

- [ ] Comparei a função com uma versão lenta, em muitas frases sorteadas.

<details><summary>Consultar dica</summary>

Com três palavras pedidas, que fatia de `todas` comparas com elas, a partir de cada posição? Na segunda função, o índice dá números e a lista tem índices. Quanto tens de tirar? Para o teste dos títulos lidos, podes pôr na lista um valor que não seja um texto. Para a versão lenta, que títulos percorres?

<details><summary>Ver solução</summary>

```python
# 9. Pesquisa frases exatas.
from pathlib import Path

from catalogo import construir, ler_titulos
from indice import Indice
from texto import palavras


def seguidas(todas: list[str], pedidas: list[str]) -> bool:
  """Diz se as palavras pedidas aparecem seguidas, pela mesma ordem."""
  if not pedidas:
    return False
  for i in range(len(todas)):
    if todas[i:i + len(pedidas)] == pedidas:
      return True
  return False


def pesquisar_frase(indice: Indice, titulos: list[str], frase: str) -> list[int]:
  """Devolve, por ordem, os números dos títulos com a frase exata."""
  pedidas = palavras(frase)
  numeros = []
  for numero in indice.pesquisar(frase):
    if seguidas(palavras(titulos[numero - 1]), pedidas):
      numeros.append(numero)
  return numeros


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  for frase in ["guarda-chuva", "passo a passo", "a passo"]:
    print(frase, indice.pesquisar(frase), pesquisar_frase(indice, titulos, frase))
```

O programa mostra estes resultados.

```text
guarda-chuva [7, 28] [7]
passo a passo [9, 19, 32, 33, 34] [9, 19, 32]
a passo [9, 19, 32, 33, 34] [9, 19, 32, 33]
```

Estes são os testes, em `test_frases.py`.

```python
from pathlib import Path
from random import Random

from catalogo import construir, ler_titulos
from frases import pesquisar_frase, seguidas
from texto import palavras


def test_seguidas():
  assert seguidas(["a", "b", "c"], ["a", "b"])
  assert seguidas(["a", "b", "c"], ["b", "c"])
  assert seguidas(["a", "a", "b"], ["a", "b"])
  assert not seguidas(["a", "b", "c"], ["a", "c"])
  assert not seguidas(["a", "b"], ["b", "a"])
  assert not seguidas(["a"], ["a", "a"])


def test_seguidas_sem_palavras():
  assert not seguidas(["a"], [])
  assert not seguidas([], ["a"])
  assert not seguidas([], [])


def test_frase():
  titulos = ["Cada passo conta a dobrar", "", "A passo, de caracol", "Dá-me a passo"]
  indice = construir(titulos)
  assert pesquisar_frase(indice, titulos, "A PASSO!") == [3, 4]
  assert pesquisar_frase(indice, titulos, "passo de") == [3]
  assert pesquisar_frase(indice, titulos, "passo passo") == []
  assert pesquisar_frase(indice, titulos, " - ") == []


def test_so_le_os_titulos_indicados():
  indice = construir(["Sol", "Lua cheia", "Mar"])
  assert pesquisar_frase(indice, [None, "Lua cheia", None], "lua cheia") == [2]


def test_igual_a_versao_lenta():
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  gerador = Random(9)
  for i in range(500):
    todas = palavras(gerador.choice(titulos))
    inicio = gerador.randint(0, len(todas))
    pedidas = todas[inicio:inicio + gerador.randint(1, 3)]
    if i % 2 == 0:
      gerador.shuffle(pedidas)
    esperado = []
    for numero, titulo in enumerate(titulos, start=1):
      if seguidas(palavras(titulo), pedidas):
        esperado.append(numero)
    assert pesquisar_frase(indice, titulos, " ".join(pedidas)) == esperado
```

O índice faz a parte rápida e reduz o catálogo a poucos candidatos. `seguidas` confirma a ordem só nesses. No teste dos títulos lidos, os outros são `None`. Se a função os lesse, `None.lower()` dava `AttributeError`.

Com `in`, `a passo` também encontra «Cada passo conta a dobrar», porque `cada passo` acaba com esses caracteres. Compara listas de palavras e não textos.

`Indice` não guarda a ordem das palavras nem os títulos. Para ter o método, tinha de guardar também a posição de cada palavra, e o tipo de `dados` mudava para todos os módulos que o leem. `frases.py` usa o índice pela interface e não obriga a mudar nada.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Aceita consultas sem acentos · 10 min

Muita gente escreve `arvores` em vez de `árvores`. Faz com que as duas palavras se encontrem, em qualquer dos sentidos. Trata os caracteres `á à â ã é ê í ó ô õ ú ç`.

1. Antes de programares, que módulos vais mudar? ____________________
2. Escreve um teste de integração que falhe. Depois, muda o programa.
3. Que teste antigo falha agora? ____________________ Está errado o teste ou o programa? ____________________
4. O que mostra `carregar(Path("titulos.txt")).dados` de diferente? Que efeito tem isso na lista de palavras que a ficha 27 vai mostrar?

___

No fim, repõe a regra anterior. As fichas seguintes contam com os acentos.

<details><summary>Consultar dica</summary>

A regra das palavras já só existe num sítio. Um dicionário diz por que letra trocas cada caráter. O que devolve `get` com um segundo argumento quando a letra não tem acento?

<details><summary>Ver solução</summary>

Só muda `texto.py`.

```python
# Diz o que é uma palavra.
SEM_ACENTO = {
  "á": "a", "à": "a", "â": "a", "ã": "a", "é": "e", "ê": "e",
  "í": "i", "ó": "o", "ô": "o", "õ": "o", "ú": "u", "ç": "c",
}


def palavras(texto: str) -> list[str]:
  """Devolve as palavras em minúsculas, sem acentos nem pontuação."""
  limpo = ""
  for c in texto.lower():
    if c.isalnum():
      limpo += SEM_ACENTO.get(c, c)
    else:
      limpo += " "
  return limpo.split()
```

```python
def test_sem_acentos():
  indice = construir(["ÁRVORES e grafos", "Construcao", "Avó"])
  assert indice.pesquisar("arvores") == [1]
  assert indice.pesquisar("construção") == [2]
  assert indice.pesquisar("avô") == [3]
```

Falha o teste de `palavras` que esperava `árvores`. O contrato mudou de propósito e esse teste tem de mudar com ele. Quando um teste falha depois de uma mudança, pergunta primeiro qual dos dois está certo.

As chaves de `dados` ficam sem acentos, como `arvores` e `ciencia`. Uma lista ou um gráfico feito com elas mostra palavras mal escritas. E `avó` e `avô` passam a ser a mesma palavra. Ganhas respostas e perdes distinções.

Uma linha de código mudou a leitura dos títulos e a das consultas. Antes do exercício 7, tinhas de a mudar em mais do que um módulo.

</details>

</details>

### B. Muda a origem dos títulos · 10 min

O catálogo passa a vir do Excel, num CSV com `;` e as colunas `ano` e `titulo`.

Em `catalogo.py`, escreve `ler_csv(caminho: Path) -> list[str]`. Devolve um título por registo, sem espaços nas pontas. Um registo sem título dá `""`, mesmo que lhe falte o campo. Uma linha totalmente vazia não é um registo e não conta. Sem a coluna `titulo`, dá `KeyError`.

1. Testa com a marca do Excel, um título com `;` entre aspas e um registo sem título.
2. Escreve um teste de integração. O mesmo catálogo em `.txt` e em `.csv` tem de dar índices com os mesmos `dados`.
3. Que funções tiveste de mudar? ____________________

No CSV, o número de um título ainda é o da linha do ficheiro? Escreve a frase do contrato que o explica.

___

<details><summary>Consultar dica</summary>

Usa o `DictReader` com o `delimiter` e a codificação da ficha 14. Que valor dá ele a um campo que falta? Esse valor não tem `strip`. Depois de teres uma lista de títulos, que função já sabe construir o índice?

<details><summary>Ver solução</summary>

Põe `import csv` no início de `catalogo.py`.

```python
def ler_csv(caminho: Path) -> list[str]:
  """Devolve um título por registo. Um registo sem título dá ""."""
  titulos = []
  with caminho.open(encoding="utf-8-sig", newline="") as f:
    for registo in csv.DictReader(f, delimiter=";"):
      titulo = registo["titulo"]
      if titulo is None:
        titulo = ""
      titulos.append(titulo.strip())
  return titulos
```

Junta estes testes a `test_catalogo.py`. Importa também `construir` e `ler_csv`.

```python
def test_csv(tmp_path):
  p = tmp_path / "a.csv"
  linhas = 'ano;titulo\n2001; Sol \n2002;\n2003\n\n2004;"Lua; mar"\n'
  for codificacao in ["utf-8", "utf-8-sig"]:
    p.write_text(linhas, encoding=codificacao)
    assert ler_csv(p) == ["Sol", "", "", "Lua; mar"]


def test_csv_sem_coluna(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("ano;nome\n2001;Sol\n", encoding="utf-8")
  with pytest.raises(KeyError):
    ler_csv(p)


def test_txt_e_csv(tmp_path):
  a = tmp_path / "a.txt"
  b = tmp_path / "b.csv"
  a.write_text("Sol\n\nLua\n", encoding="utf-8")
  b.write_text("titulo;ano\nSol;2001\n;2002\nLua;2003\n", encoding="utf-8-sig")
  dados = construir(ler_csv(b)).dados
  assert dados == construir(ler_titulos(a)).dados
  assert dados == {"sol": {1}, "lua": {3}}
```

Nenhuma função existente mudou. Só escreveste uma nova. `construir` recebe uma lista de títulos e não sabe de onde veio.

O número já não é o da linha. O cabeçalho ocupa a primeira e as linhas vazias não contam. Uma boa frase é «o número de um título é a posição do seu registo, a partir de 1».

O último `assert` compara com um resultado escrito à mão. Sem ele, dois índices vazios também eram iguais.

</details>

</details>

### C. Procura pelo início da palavra · 15 min

Quem escreve `dese` quer encontrar `desenhar` e `desenham`. Em `inicios.py`, um ficheiro novo, escreve duas funções.

- `comecadas(indice: Indice, inicio: str) -> list[str]` devolve, pela ordem de `sorted`, as palavras do índice que começam assim. As maiúsculas não importam. Se `inicio` não tiver exatamente uma palavra, devolve `[]`.
- `pesquisar_inicio(indice: Indice, inicio: str) -> list[int]` devolve, por ordem crescente e sem repetições, os números dos títulos com alguma dessas palavras.

1. Escreve os testes. Inclui um título com duas palavras que comecem da mesma forma.
2. No catálogo, que palavras começam por `cont`? ____________ E que títulos as têm? ____________

Um colega escreveu `indice.pesquisar("dese*")` e não encontrou nada. O que aconteceu ao `*`? E por que não deves ler `indice.dados` dentro do ciclo?

___

<details><summary>Consultar dica</summary>

Percorrer um dicionário dá as suas chaves. Que método diz se um texto começa por outro? Para a segunda função, junta os conjuntos que `linhas` devolve. Para a última pergunta, recorda o que faz a propriedade `dados` cada vez que a lês.

<details><summary>Ver solução</summary>

```python
# Pesquisa pelo início das palavras.
from indice import Indice
from texto import palavras


def comecadas(indice: Indice, inicio: str) -> list[str]:
  """Devolve, por ordem, as palavras do índice que começam assim."""
  partes = palavras(inicio)
  if len(partes) != 1:
    return []
  return sorted(palavra for palavra in indice.dados if palavra.startswith(partes[0]))


def pesquisar_inicio(indice: Indice, inicio: str) -> list[int]:
  """Devolve, por ordem, os números dos títulos com essas palavras."""
  numeros = set()
  for palavra in comecadas(indice, inicio):
    numeros.update(indice.linhas(palavra))
  return sorted(numeros)
```

Estes são os testes, em `test_inicios.py`.

```python
from catalogo import construir
from indice import Indice
from inicios import comecadas, pesquisar_inicio


def exemplo():
  return construir(["Mapa dos mares", "Um rio", "MARÉ e mar", "Amar", "Mares"])


def test_comecadas():
  assert comecadas(exemplo(), "MAR") == ["mar", "mares", "maré"]
  assert comecadas(exemplo(), "x") == []


def test_sem_uma_palavra():
  for inicio in ["", " - ", "mar e"]:
    assert comecadas(exemplo(), inicio) == []
    assert pesquisar_inicio(exemplo(), inicio) == []


def test_pesquisar_inicio():
  assert pesquisar_inicio(exemplo(), "mar") == [1, 3, 5]
  assert pesquisar_inicio(exemplo(), "ma") == [1, 3, 5]
  assert pesquisar_inicio(exemplo(), "um") == [2]


def test_ordem_dos_numeros():
  indice = Indice()
  indice.adicionar(40, "Mar")
  indice.adicionar(9, "Maré")
  assert pesquisar_inicio(indice, "mar") == [9, 40]
```

Por `cont` começam `conta` e `contar`, nos títulos 8, 18 e 34.

O `*` não é letra nem algarismo. `palavras` troca-o por um espaço e o índice procura a palavra inteira `dese`, que não existe. Para dares um significado especial a um símbolo, tens de o ler antes de aplicares a regra.

Cada leitura de `indice.dados` copia o dicionário e todos os conjuntos. Num `for`, a expressão só é calculada uma vez, no início. Dentro do ciclo, fazias uma cópia por cada palavra.

Um início vazio encontrava todas as palavras, porque qualquer texto começa por `""`. A verificação do número de palavras evita-o.

</details>

</details>
