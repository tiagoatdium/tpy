# 26 · Projeto final — Implementação da pesquisa na consola

*Semana 13 · Aula B · 90 min*

**Projeto · 2 de 4.** Hoje o motor de pesquisa ganha uma consola. Recebes uma que já funciona, mas está toda numa função e responde mal a quem se engana. Vais testá-la sem teclado, dividi-la e melhorá-la.

Clica em **Começar**. Trabalhas em `semana13/b`, que traz prontos os módulos da ficha 25. No fim, copias só os ficheiros novos para o projeto, em `semana13/a`. Podes fazer esta ficha mesmo que não tenhas acabado a anterior. Se não conseguires avançar, copia a solução e continua.

## 1. Experimenta a consola · 5 min

Executa `consola.py` e escreve cada linha da tabela.

| Escreves | O que aparece | Era isso que querias? |
| --- | --- | --- |
| `python algoritmos` | | |
| `redes` | | |
| `...` | | |
| Três espaços | | |
| `ajuda` | | |
| `AJUDA` | | |
| Só Enter | | |

Lê `executar`. Que quatro tarefas diferentes faz? ______________________________

Testaste `pesquisar` com `assert`. Por que não podes testar `executar` da mesma forma?

___

<details><summary>Consultar dica</summary>

Procura as linhas que falam com a pessoa, as que decidem o que ela quer, a que procura e as que compõem o texto. Para a última pergunta, pensa no que `executar` devolve e em quem lhe dá as consultas.

<details><summary>Ver solução</summary>

```text
python algoritmos  1 títulos
                   1. Algoritmos em Python
redes              Sem resultados
...                Sem resultados
três espaços       Sem resultados
ajuda              Escreve palavras. Só Enter termina.
AJUDA              Sem resultados
só Enter           a sessão termina
```

`1 títulos` está mal escrito. `...` e os espaços não são pesquisas sem resultados, porque não pedem nenhuma palavra. E ninguém consegue pesquisar a palavra `ajuda`. Se reparaste noutra coisa estranha, guarda-a para o exercício 5.

`executar` conversa, interpreta a linha, pesquisa e compõe a resposta. Não devolve nada e espera por uma pessoa. Um teste não tem valor para comparar nem quem escreva.

</details>

</details>

## 2. Testa sem teclado · 10 min

Uma função é um valor, como viste em `key=segundo`, na ficha 11. Podes passá-la a outra.

```python
def dobro(ler):
  return 2 * int(ler("Número? "))
```

`dobro(input)` pergunta a uma pessoa. `dobro(lambda pergunta: "7")` dá 14 sem perguntar. Que erro dá `dobro(input())`, se responderes `7`? ____________

1. Em `executar`, junta os parâmetros `ler=input` e `escrever=print`, por esta ordem. Usa-os em vez de `input` e `print`. Com **Ctrl+R**, nada muda.
2. Lê `sessao`, em `test_consola.py`. Clica nesse ficheiro e usa **Ctrl+T**.
3. Escreve testes para as sete linhas do exercício 1. Fixa o que a consola faz **hoje**, mesmo que seja estranho. Escolhe títulos inventados.

De onde vêm as linhas que `executar` lê no teste? E para onde vão as que escreve? ____________________ Se a sessão não parasse na linha vazia, o que acontecia ao teste?

___

**Para avançar:** passam os testes de `test_consola.py`.

<details><summary>Consultar dica</summary>

Com parênteses, `input()` já é a resposta. Segue a lista `teclas` em papel. O que retira `pop(0)` em cada volta? O que dá numa lista vazia? Para verificares que a sessão termina, põe uma linha depois da vazia e vê se sobrou.

<details><summary>Ver solução</summary>

`dobro(input())` dá `TypeError`, porque tenta chamar o texto `"7"`.

```python
def executar(indice, titulos, ler=input, escrever=print):
  """Responde a uma pesquisa de cada vez."""
  while True:
    linha = ler("Pesquisa? ")
    if linha == "":
      return
    if linha == "ajuda":
      escrever(AJUDA)
    else:
      numeros = indice.pesquisar(linha)
      if numeros:
        escrever(f"{len(numeros)} títulos")
        for i, numero in enumerate(numeros, start=1):
          escrever(f"{i}. {titulos[numero - 1]}")
      else:
        escrever("Sem resultados")
```

```python
from consola import AJUDA, executar


def test_um_titulo():
  assert sessao(["lua", ""], ["Sol", "Lua"]) == "1 títulos\n1. Lua"


def test_sem_resultados():
  for linha in ["rio", "...", "   ", "AJUDA"]:
    assert sessao([linha, ""], ["Sol", "Lua"]) == "Sem resultados"


def test_ajuda():
  assert sessao(["ajuda", ""], ["Uma ajuda"]) == AJUDA


def test_linha_vazia_termina():
  teclas = ["", "sol"]
  assert sessao(teclas, ["Sol"]) == ""
  assert teclas == ["sol"]


def test_varias_pesquisas():
  teclas = ["rio", "ajuda", "sol", ""]
  assert sessao(teclas, ["Sol"]) == f"Sem resultados\n{AJUDA}\n1 títulos\n1. Sol"
```

`teclas.pop(0)` faz de teclado e `ecra.append` faz de ecrã. `append` recebe um texto, tal como `print`.

Se a sessão não parasse, `pop` numa lista vazia dava `IndexError`. O teste falhava logo, em vez de ficar à espera.

Estes testes não dizem que a consola está bem. Dizem o que ela faz, para notares qualquer mudança.

</details>

</details>

## 3. Divide sem mudar nada · 15 min

**Refatorizar** é mudar a organização do código sem mudar o que ele faz. Os testes do exercício 2 avisam-te se te enganares. Nenhum pode mudar.

Divide `executar`. `tuple[str, str]` é o tipo de um par de textos.

- `interpretar(linha: str) -> tuple[str, str]` devolve o que a pessoa quer e o texto a pesquisar. São `("fim", "")`, `("ajuda", "")` ou `("pesquisa", linha)`.
- `apresentar(numeros: list[int], titulos: list[str]) -> str` devolve a resposta completa num só texto, com `\n` entre as linhas.
- `resposta(indice: Indice, consulta: str, titulos: list[str]) -> str` pesquisa e usa `apresentar`.
- `executar` é a única que usa `ler` e `escrever`.

Tira uma função de cada vez e usa **Ctrl+T** a seguir. Depois, testa `interpretar` e `apresentar` diretamente, sem `sessao`.

Antes, cada linha tinha o seu `escrever`. Agora há um por resposta. Por que não falham os testes? ____________________

Um colega aproveitou para usar `linha.strip()` em `interpretar`. Que testes falham? ____________ A mudança é boa. Por que não a deves fazer agora?

___

**Para avançar:** passam os testes antigos, sem alterações, e os novos.

<details><summary>Consultar dica</summary>

Começa por `apresentar`, que não depende das outras. Junta as linhas numa lista e devolve-as com `join`. Em `executar`, um par pode ir para duas variáveis. Para a primeira pergunta, vê o que `sessao` faz à lista `ecra` antes de a devolver.

<details><summary>Ver solução</summary>

Junta `from indice import Indice` no início de `consola.py`.

```python
def interpretar(linha: str) -> tuple[str, str]:
  """Devolve o que a pessoa quer e o texto a pesquisar."""
  if linha == "":
    return "fim", ""
  if linha == "ajuda":
    return "ajuda", ""
  return "pesquisa", linha


def apresentar(numeros: list[int], titulos: list[str]) -> str:
  """Devolve o texto que mostra estes títulos."""
  if not numeros:
    return "Sem resultados"
  linhas = [f"{len(numeros)} títulos"]
  for i, numero in enumerate(numeros, start=1):
    linhas.append(f"{i}. {titulos[numero - 1]}")
  return "\n".join(linhas)


def resposta(indice: Indice, consulta: str, titulos: list[str]) -> str:
  """Pesquisa e devolve o texto a mostrar."""
  return apresentar(indice.pesquisar(consulta), titulos)


def executar(indice: Indice, titulos: list[str], ler=input, escrever=print) -> None:
  """Responde a uma pesquisa de cada vez, até uma linha vazia."""
  while True:
    tipo, texto = interpretar(ler("Pesquisa? "))
    if tipo == "fim":
      return
    if tipo == "ajuda":
      escrever(AJUDA)
    else:
      escrever(resposta(indice, texto, titulos))
```

```python
from consola import AJUDA, apresentar, executar, interpretar


def test_interpretar():
  assert interpretar("") == ("fim", "")
  assert interpretar("ajuda") == ("ajuda", "")
  assert interpretar("   ") == ("pesquisa", "   ")
  assert interpretar("Sol e mar") == ("pesquisa", "Sol e mar")


def test_apresentar():
  assert apresentar([], ["Sol"]) == "Sem resultados"
  assert apresentar([1, 2], ["Sol", "Lua"]) == "2 títulos\n1. Sol\n2. Lua"
```

`sessao` junta tudo com `\n`. Compara o que a pessoa vê e não quantas vezes se chamou `escrever`. Por isso, deixa-te mudar o interior.

Com `strip`, os três espaços terminam a sessão e falham os dois testes que os fixam, `test_sem_resultados` e `test_interpretar`. Se mudares a organização e o comportamento ao mesmo tempo, um teste que falha pode ser um engano ou uma melhoria, e não sabes qual. Primeiro divide, depois melhora.

</details>

</details>

## 4. Percebe quem se engana · 10 min

Agora muda o comportamento de propósito. `interpretar` passa a ter estas regras.

- Os espaços nas pontas não contam. Se não sobrar nada, é `("fim", "")`.
- Um texto que comece por `:` é um comando. O nome aceita maiúsculas e espaços à volta. `:ajuda` dá `("ajuda", "")`. Qualquer outro dá `("erro", "Não conheço esse comando")`.
- Um texto sem palavras dá `("erro", "Escreve pelo menos uma palavra")`.
- O resto é uma pesquisa, com o texto sem espaços nas pontas.

`executar` mostra o texto do erro e continua.

| Linha | `interpretar` devolve |
| --- | --- |
| `"   "` | |
| `"..."` | |
| `" :AJUDA "` | |
| `":"` | |
| `":redes"` | |
| `" ajuda"` | |

1. Muda primeiro os testes. Quais deixam de estar certos? ____________________
2. Muda o código e a mensagem de ajuda, que deve falar de `:ajuda`.

O que acontece à sessão se testares primeiro se há palavras e só depois se a linha está vazia?

___

**Para avançar:** a consola responde de forma diferente a `...` e a `redes`.

<details><summary>Consultar dica</summary>

Que função do projeto diz se um texto tem palavras? Vai da regra mais estreita para a mais larga. Para a última pergunta, quantas palavras tem uma linha vazia?

<details><summary>Ver solução</summary>

Junta `from texto import palavras` no início de `consola.py`.

```python
AJUDA = "Escreve palavras, :ajuda para esta mensagem ou só Enter para sair."


def interpretar(linha: str) -> tuple[str, str]:
  """Devolve o que a pessoa quer e o texto a pesquisar ou a mostrar."""
  texto = linha.strip()
  if not texto:
    return "fim", ""
  if texto.startswith(":"):
    if texto[1:].strip().lower() == "ajuda":
      return "ajuda", ""
    return "erro", "Não conheço esse comando"
  if not palavras(texto):
    return "erro", "Escreve pelo menos uma palavra"
  return "pesquisa", texto


def executar(indice: Indice, titulos: list[str], ler=input, escrever=print) -> None:
  """Responde a uma pesquisa de cada vez, até uma linha vazia."""
  while True:
    tipo, texto = interpretar(ler("Pesquisa? "))
    if tipo == "fim":
      return
    if tipo == "ajuda":
      escrever(AJUDA)
    elif tipo == "erro":
      escrever(texto)
    else:
      escrever(resposta(indice, texto, titulos))
```

Estes testes substituem os que têm o mesmo nome.

```python
def test_sem_resultados():
  for linha in ["rio", "AJUDA", "ajuda"]:
    assert sessao([linha, ""], ["Sol", "Lua"]) == "Sem resultados"


def test_ajuda():
  assert sessao([":ajuda", ""], ["Sol"]) == AJUDA


def test_varias_pesquisas():
  teclas = ["rio", ":ajuda", "...", "sol", "  "]
  erro = "Escreve pelo menos uma palavra"
  esperado = f"Sem resultados\n{AJUDA}\n{erro}\n1 títulos\n1. Sol"
  assert sessao(teclas, ["Sol"]) == esperado


def test_interpretar():
  comando = ("erro", "Não conheço esse comando")
  vazia = ("erro", "Escreve pelo menos uma palavra")
  casos = [
    ("", ("fim", "")),
    ("   ", ("fim", "")),
    ("...", vazia),
    (" :AJUDA ", ("ajuda", "")),
    (": ajuda", ("ajuda", "")),
    (":", comando),
    (":redes", comando),
    (" ajuda", ("pesquisa", "ajuda")),
    ("Sol: e mar ", ("pesquisa", "Sol: e mar")),
  ]
  for linha, esperado in casos:
    assert interpretar(linha) == esperado, linha
```

Deixam de estar certos os testes que usavam `ajuda`, `...` ou espaços. Mudaram porque o contrato mudou e tu decidiste-o antes.

Uma linha vazia também não tem palavras. Com a ordem trocada, dá um erro, a consola volta a perguntar e a sessão nunca acaba. Nos testes, aparece `IndexError`.

`Sem resultados` quer dizer «percebi e não encontrei». Um erro quer dizer «não percebi». Os dois pontos deixam `ajuda` livre para pesquisar.

</details>

</details>

## 5. Mostra os números certos · 10 min

Uma pessoa pesquisou `python algoritmos` e a consola mostrou `1. Algoritmos em Python`. Foi à linha 1 de `titulos.txt` e encontrou outro título.

Que linha de `apresentar` tem o erro? ____________________ Por que passa `test_dois_titulos`? ____________________

Muda primeiro os testes e depois `apresentar`.

- O número de cada título é o da sua linha no catálogo.
- A primeira linha é `1 título` ou, por exemplo, `8 títulos`. Conta todos.
- Só aparecem os primeiros cinco. Se houver mais, a última linha é, por exemplo, `e mais 3`. Guarda o limite numa constante.
- `titulos` passa a ter `None` por omissão, em `apresentar`, `resposta` e `executar`. Sem títulos, a resposta tem todos os números, como `1, 2, 9`. A ficha 28 chama `executar(indice)`.

Deixa `titulos` sem anotação, porque pode ser uma lista ou `None`.

| Consulta | Primeira linha | Última linha |
| --- | --- | --- |
| `python algoritmos` | | |
| `python` | | |
| `de` | | |

Que quantidades de títulos escolhes para testar o limite? ____________________

**Para avançar:** `python` acaba em `31. Programação de jogos em Python`.

<details><summary>Consultar dica</summary>

Nos títulos do teste entregue, que números devolve `pesquisar`? E que posições têm na lista de resultados? Escolhe um caso em que sejam diferentes. Para o limite, testa de um lado e do outro.

<details><summary>Ver solução</summary>

O erro está em `f"{i}. …"`. `i` é a posição na lista de resultados e não o número do título. No teste entregue, os resultados são os títulos 1 e 2, por esta ordem, e os dois valores são iguais. O teu teste do exercício 2 com `1. Lua` também fixou o erro. Um teste que copia a saída do programa não sabe se ela está certa.

```python
LIMITE = 5


def apresentar(numeros: list[int], titulos=None) -> str:
  """Devolve o texto que mostra estes títulos. Sem títulos, só os números."""
  if not numeros:
    return "Sem resultados"
  if titulos is None:
    return ", ".join(str(numero) for numero in numeros)
  if len(numeros) == 1:
    linhas = ["1 título"]
  else:
    linhas = [f"{len(numeros)} títulos"]
  for numero in numeros[:LIMITE]:
    linhas.append(f"{numero}. {titulos[numero - 1]}")
  if len(numeros) > LIMITE:
    linhas.append(f"e mais {len(numeros) - LIMITE}")
  return "\n".join(linhas)


def resposta(indice: Indice, consulta: str, titulos=None) -> str:
  """Pesquisa e devolve o texto a mostrar."""
  return apresentar(indice.pesquisar(consulta), titulos)
```

Em `executar`, só muda a primeira linha.

```python
def executar(indice: Indice, titulos=None, ler=input, escrever=print) -> None:
```

Em `test_um_titulo` e `test_varias_pesquisas`, `1 títulos` passa a `1 título`. Em `test_um_titulo`, `1. Lua` passa a `2. Lua`. Os outros testes são novos. Importa também `resposta`.

```python
def test_um_titulo():
  assert sessao(["lua", ""], ["Sol", "Lua"]) == "1 título\n2. Lua"


def test_varias_pesquisas():
  teclas = ["rio", ":ajuda", "...", "sol", "  "]
  erro = "Escreve pelo menos uma palavra"
  esperado = f"Sem resultados\n{AJUDA}\n{erro}\n1 título\n1. Sol"
  assert sessao(teclas, ["Sol"]) == esperado


def test_limite():
  titulos = ["Zero", "A", "B", "C", "D", "E", "F", "G"]
  cinco = "2. A\n3. B\n4. C\n5. D\n6. E"
  assert apresentar([2, 3, 4, 5, 6], titulos) == f"5 títulos\n{cinco}"
  assert apresentar([2, 3, 4, 5, 6, 7], titulos) == f"6 títulos\n{cinco}\ne mais 1"
  assert apresentar([2, 3, 4, 5, 6, 7, 8], titulos) == f"7 títulos\n{cinco}\ne mais 2"


def test_sem_titulos():
  assert apresentar([2, 9]) == "2, 9"
  assert apresentar([1, 2, 3, 4, 5, 6]) == "1, 2, 3, 4, 5, 6"
  assert apresentar([]) == "Sem resultados"
  assert resposta(construir(["Sol", "Lua", "Sol"]), "sol") == "1, 3"


def test_executar_so_com_o_indice():
  teclas = ["sol", ""]
  ecra = []
  executar(construir(["Sol"]), ler=lambda pergunta: teclas.pop(0), escrever=ecra.append)
  assert ecra == ["1"]
```

`python algoritmos` começa por `1 título` e acaba em `2. Algoritmos em Python`. `python` começa por `5 títulos` e não tem `e mais`. `de` começa por `7 títulos` e acaba em `e mais 2`. As quantidades 5 e 6 ficam dos dois lados do limite.

O valor por omissão deixa a função crescer sem estragar as chamadas que já existem.

</details>

</details>

## 6. Conta as leituras do ficheiro · 10 min

`quantos.py` é de um colega. `iniciar` recebe também a função que abre o ficheiro, em `abrir`. Os testes passam. Mas o contrato tem mais uma frase, «o catálogo é lido uma só vez, ao arrancar».

Para contares chamadas, define uma função dentro do teste. Ela pode usar as variáveis dele.

```python
def test_conta_chamadas():
  vistos = []

  def tamanho(texto):
    vistos.append(texto)
    return len(texto)

  assert sorted(["abc", "d"], key=tamanho) == ["d", "abc"]
  assert vistos == ["abc", "d"]
```

1. Lê `iniciar`. Quantas leituras fazem 10 pesquisas e um Enter? ____ E se saíres logo? ____
2. Em `test_quantos.py`, prova-o com uma função `abrir` tua, que não use nenhum ficheiro. O teste tem de falhar e fica assim. Não corrijas `quantos.py`.
3. Em `consola.py`, escreve `iniciar(caminho: Path, ler=input, escrever=print, abrir=ler_titulos) -> None`, que lê o catálogo e chama `executar`, com os títulos. O programa principal fica só com `iniciar(Path("titulos.txt"))`.
4. Faz a mesma prova para a tua versão, em `test_consola.py`.

Que vantagem tem a versão do colega? Em que programa a preferias?

___

**Para avançar:** a tua versão lê uma vez, com 0, 1 ou 3 pesquisas.

<details><summary>Consultar dica</summary>

A tua função `abrir` recebe o caminho, toma nota dele e devolve uma lista de títulos. Que lista esperas no fim da sessão? Na tua versão, precisas dos títulos duas vezes. Quantas vezes precisas de os ler? Para a última pergunta, pensa num ficheiro que muda durante a sessão.

<details><summary>Ver solução</summary>

São 10 leituras e nenhuma. A leitura e `construir` estão dentro do ciclo. Este teste, em `test_quantos.py`, falha com três leituras.

```python
from pathlib import Path


def test_le_uma_vez():
  lidos = []

  def abrir(caminho):
    lidos.append(caminho)
    return ["Sol", "Lua"]

  teclas = ["sol", "lua", "sol", ""]
  ecra = []
  iniciar(Path("x.txt"), lambda pergunta: teclas.pop(0), ecra.append, abrir)
  assert lidos == [Path("x.txt")]
```

Em `consola.py`, `iniciar` fica depois de `executar`.

```python
def iniciar(caminho: Path, ler=input, escrever=print, abrir=ler_titulos) -> None:
  """Lê o catálogo uma vez e responde até uma linha vazia."""
  titulos = abrir(caminho)
  executar(construir(titulos), titulos, ler, escrever)


if __name__ == "__main__":
  iniciar(Path("titulos.txt"))
```

Junta este teste a `test_consola.py`. Importa `Path` e `iniciar`.

```python
def test_le_uma_vez():
  for pesquisas in [[], ["sol"], ["sol", "lua", "sol"]]:
    lidos = []

    def abrir(caminho):
      lidos.append(caminho)
      return ["Lua", "Sol"]

    teclas = pesquisas + [""]
    ecra = []
    iniciar(Path("x.txt"), lambda pergunta: teclas.pop(0), ecra.append, abrir)
    assert lidos == [Path("x.txt")]
    assert len(ecra) == len(pesquisas)
    if pesquisas:
      assert ecra[0] == "1 título\n2. Sol"
```

`executar(construir(abrir(caminho)), abrir(caminho))` também dava respostas certas, mas lia duas vezes.

Só `iniciar` sabe que há um ficheiro. `executar` continua a receber um índice pronto, como na divisão da ficha 25.

Comparar respostas não mostra trabalho repetido. É preciso contá-lo. Num catálogo de 34 linhas ninguém nota a diferença. Num de um milhão, cada pesquisa ficava à espera de um índice novo.

A versão do colega vê logo os títulos acrescentados durante a sessão. Servia para um catálogo que muda enquanto o programa corre. O contrato diz qual das duas queres.

</details>

</details>

## 7. Explica por que não arranca · 10 min

Muda o nome do ficheiro no programa principal para `ausente.txt` e executa. Quem usa o programa não deve ver aquilo. Repõe o nome.

Muda `iniciar`. Se não conseguir ler o catálogo, mostra uma mensagem com o caminho recebido, não pergunta nada e termina.

| Problema | Mensagem | Erro do Python |
| --- | --- | --- |
| Falta o ficheiro | `Não encontro ausente.txt` | |
| Não está em UTF-8 | `antigo.txt não está em UTF-8` | |
| Outro erro de ficheiros, como abrir uma pasta | `Não consigo abrir fotos` | |

Vários `except` leem-se de cima para baixo e só corre o primeiro que servir. Que mensagem vê quem não tem o ficheiro, se `except OSError` for o primeiro? ____________________

1. Testa os três casos com `tmp_path`.
2. `UnicodeDecodeError` é um tipo de `ValueError`. Escreve um teste que falhe se alguém usar `except ValueError`.

Por que não deve `ler_titulos` mostrar estas mensagens?

___

**Junta ao projeto.** Copia `consola.py` e `test_consola.py` para `semana13/a`. Se acabaste a ficha 25, não copies mais nada. Se não, guarda primeiro os teus ficheiros com outro nome e copia também `texto.py`, `indice.py`, `catalogo.py` e `frases.py`.

**Para avançar:** em `semana13/a`, abre `consola.py` e usa **Ctrl+T**. Os testes de `test_consola.py` passam.

<details><summary>Consultar dica</summary>

Põe no `try` só a linha que pode falhar por causa do ficheiro. Onde continua o programa quando corre bem? Recorda o `else` da ficha 13. No passo 2, a tua função `abrir` pode lançar o erro que quiseres. O que deve acontecer a um erro que não é do ficheiro?

<details><summary>Ver solução</summary>

```python
def iniciar(caminho: Path, ler=input, escrever=print, abrir=ler_titulos) -> None:
  """Lê o catálogo uma vez e responde até uma linha vazia.

  Se não conseguir ler o ficheiro, mostra porquê e termina.
  """
  try:
    titulos = abrir(caminho)
  except FileNotFoundError:
    escrever(f"Não encontro {caminho}")
  except UnicodeDecodeError:
    escrever(f"{caminho} não está em UTF-8")
  except OSError:
    escrever(f"Não consigo abrir {caminho}")
  else:
    executar(construir(titulos), titulos, ler, escrever)
```

Junta `import pytest` no início dos testes.

```python
def arranque(caminho):
  """Devolve o que aparece quando não se chega a perguntar nada."""
  ecra = []
  iniciar(caminho, ler=None, escrever=ecra.append)
  return ecra


def test_ficheiros_que_falham(tmp_path):
  ausente = tmp_path / "ausente.txt"
  assert arranque(ausente) == [f"Não encontro {ausente}"]
  antigo = tmp_path / "antigo.txt"
  antigo.write_text("Programação", encoding="cp1252")
  assert arranque(antigo) == [f"{antigo} não está em UTF-8"]
  assert arranque(tmp_path) == [f"Não consigo abrir {tmp_path}"]


def test_outros_erros_passam():
  def abrir(caminho):
    raise ValueError("engano no programa")

  with pytest.raises(ValueError, match="engano"):
    iniciar(Path("x.txt"), ler=None, escrever=None, abrir=abrir)


def test_erro_a_meio_da_sessao():
  def ler(pergunta):
    raise FileNotFoundError("outro ficheiro")

  with pytest.raises(FileNotFoundError):
    iniciar(Path("x.txt"), ler, escrever=None, abrir=lambda caminho: ["Sol"])
```

Os erros são `FileNotFoundError`, `UnicodeDecodeError` e um tipo de `OSError`. Em `arranque`, `ler` é `None`. Se `iniciar` perguntasse alguma coisa, dava `TypeError` e o teste falhava.

`FileNotFoundError` também é um tipo de `OSError`. Com `except OSError` em primeiro, a mensagem é `Não consigo abrir ausente.txt`. É verdadeira, mas ajuda menos. Põe o erro mais específico primeiro.

`except ValueError` apanhava também um engano teu, como `int("x")` dentro de `ler_titulos`, e a consola culpava o ficheiro. Uma mensagem falsa é pior do que um erro. O último teste falha se puseres `executar` dentro do `try`. Um ficheiro que faltasse a meio da sessão dava a mensagem do catálogo.

`ler_titulos` não sabe quem a chamou. Outro programa pode querer tentar outro ficheiro. `iniciar` é que fala com a pessoa.

Os ficheiros que copias têm nomes novos e não tapam nenhum da ficha 25. Só quem copia os quatro módulos precisa de guardar os seus. Se ainda não tens a pasta `semana13/a`, clica primeiro em **Começar** na ficha 25.

</details>

</details>

## 8. Sugere a palavra certa · 20 min

Quem escreve `pyton` não encontra nada. Em `sugestoes.py`, um ficheiro novo, escreve duas funções.

- `parecidas(a: str, b: str) -> bool` diz se uma só mudança transforma `a` em `b`. Uma mudança troca uma letra por outra, junta uma letra ou retira uma. Duas palavras iguais não são parecidas.
- `sugerir(indice: Indice, consulta: str) -> list[str]` procura as palavras da consulta que não estão em nenhum título. Devolve as palavras do índice parecidas com alguma delas, pela ordem de `sorted` e sem repetições.

Em `consola.py`, muda `resposta`. Se não houver resultados e houver sugestões, junta uma segunda linha, como `Talvez: conta, contar`. Nos outros casos, nada muda.

| Consulta | Sugestões no catálogo |
| --- | --- |
| `pyton` | |
| `Contas, jogo` | |
| `robo` | |
| `caracol python` | |

Planeia os testes antes de programares.

| Caso de teste | Erro que revela |
| --- | --- |
| | |
| | |
| | |

Um colega conta as letras diferentes com `zip`. Para que palavras parecidas falha? ____________________

Pesquisa `x`. As sugestões ajudam? Que regra juntavas?

___

- [ ] Copiei outra vez `consola.py` e `test_consola.py` para `semana13/a`, e também `sugestoes.py` e `test_sugestoes.py`. Todos os testes passam.

<details><summary>Consultar dica</summary>

Separa os casos pelo tamanho das palavras. Que mudança é possível se tiverem o mesmo? E se uma tiver mais uma letra, o que fazes à maior para a comparares com a outra? Em `sugerir`, `linhas` diz se uma palavra existe. Em que sítio lês `dados`, para não o copiares em cada volta?

<details><summary>Ver solução</summary>

```python
# Sugere palavras do índice para as que não existem.
from indice import Indice
from texto import palavras


def parecidas(a: str, b: str) -> bool:
  """Diz se trocar, juntar ou retirar uma letra transforma a em b."""
  if len(a) == len(b):
    return sum(1 for x, y in zip(a, b) if x != y) == 1
  if len(a) > len(b):
    maior, menor = a, b
  else:
    maior, menor = b, a
  return any(maior[:i] + maior[i + 1:] == menor for i in range(len(maior)))


def sugerir(indice: Indice, consulta: str) -> list[str]:
  """Devolve palavras do índice parecidas com as que não existem."""
  conhecidas = indice.dados
  encontradas = set()
  for pedida in palavras(consulta):
    if pedida not in conhecidas:
      for palavra in conhecidas:
        if parecidas(pedida, palavra):
          encontradas.add(palavra)
  return sorted(encontradas)
```

Em `consola.py`, junta `from sugestoes import sugerir`.

```python
def resposta(indice: Indice, consulta: str, titulos=None) -> str:
  """Pesquisa e devolve o texto a mostrar, com sugestões se não encontrar nada."""
  numeros = indice.pesquisar(consulta)
  texto = apresentar(numeros, titulos)
  if not numeros:
    sugestoes = sugerir(indice, consulta)
    if sugestoes:
      texto += "\nTalvez: " + ", ".join(sugestoes)
  return texto
```

Estes são os testes, em `test_sugestoes.py`.

```python
from catalogo import construir
from consola import resposta
from sugestoes import parecidas, sugerir


def test_parecidas():
  pares = [("rio", "rir"), ("rio", "ria"), ("sol", "solo"), ("sol", "isol"),
           ("mar", "maar"), ("a", "e"), ("a", "as")]
  for a, b in pares:
    assert parecidas(a, b), (a, b)
    assert parecidas(b, a), (b, a)


def test_nao_parecidas():
  pares = [("sol", "sol"), ("sol", "sala"), ("rio", "roi"), ("sol", "solar"),
           ("mar", "rema"), ("sol", "lua")]
  for a, b in pares:
    assert not parecidas(a, b), (a, b)
    assert not parecidas(b, a), (b, a)


def test_sugerir():
  indice = construir(["Contar a chuva", "A conta", "Jogos de rua"])
  assert sugerir(indice, "CONTAS!") == ["conta", "contar"]
  assert sugerir(indice, "jogo contas") == ["conta", "contar", "jogos"]
  assert sugerir(indice, "contaa contas") == ["conta", "contar"]
  assert sugerir(indice, "conta rua") == []
  assert sugerir(indice, "conta javali") == []
  assert sugerir(indice, "...") == []


def test_resposta():
  indice = construir(["Conta", "Contar", "Jogos"])
  assert resposta(indice, "contas") == "Sem resultados\nTalvez: conta, contar"
  assert resposta(indice, "javali") == "Sem resultados"
  assert resposta(indice, "conta jogos") == "Sem resultados"
  assert resposta(indice, "conta") == "1"
```

`pyton` sugere `python`. `Contas, jogo` sugere `conta`, `contar` e `jogos`. `robo` não sugere nada, porque chegar a `robôs` pede duas mudanças. `caracol python` também não, porque as duas palavras existem, mas não no mesmo título.

`zip` compara posições e para na palavra mais curta. Falha quando falta ou sobra uma letra. Entre `pyton` e `python`, todas as posições depois do `t` ficam desencontradas. Entre `jogo` e `jogos`, não vê nenhuma diferença.

`x` sugere `a`, `e`, `o` e `à`, que não servem para nada. Uma regra possível é só sugerir para palavras com quatro letras ou mais.

</details>

</details>

## Reserva · Três desafios opcionais

Trabalha em `semana13/b`. Só copies para o projeto quando passarem todos os testes de `test_consola.py` e `test_sugestoes.py`.

### A. Procura uma frase entre aspas · 15 min

`"passo a passo"`, com aspas, deve encontrar só os títulos com essa frase. `pesquisar_frase`, em `frases.py`, já a procura. Junta estas regras a `interpretar`.

- Só interessa um texto que comece por `"`, depois de retirados os espaços das pontas. Noutra posição, uma aspa conta como pontuação.
- O texto tem de acabar noutra aspa e não pode ter mais nenhuma. Se não, dá `("erro", "Fecha as aspas no fim da frase")`.
- Entre as aspas tem de haver palavras. Se não, dá o erro do costume.
- Uma frase certa dá `("frase", texto)`, com o texto sem as aspas.

Escreve `resposta_frase(indice: Indice, titulos, frase: str) -> str` e muda `executar`. Se `titulos` for `None`, a resposta é `Sem os títulos não procuro frases`. As frases não têm sugestões.

| Linha | `interpretar` devolve |
| --- | --- |
| `"passo a passo"` | |
| `"a passo` | |
| `"` | |
| `""` | |
| `o "passo"` | |

Um colega só verifica `startswith` e `endswith`. Que linha da tabela o engana? ____________________

<details><summary>Consultar dica</summary>

Quantas aspas tem uma frase certa? Conta-as. Nas tuas verificações, o primeiro e o último caráter podem ser o mesmo? Em Python, podes escrever um texto com aspas dentro de plicas.

<details><summary>Ver solução</summary>

```python
def interpretar(linha: str) -> tuple[str, str]:
  """Devolve o que a pessoa quer e o texto a pesquisar ou a mostrar."""
  texto = linha.strip()
  tipo = "pesquisa"
  if not texto:
    return "fim", ""
  if texto.startswith(":"):
    if texto[1:].strip().lower() == "ajuda":
      return "ajuda", ""
    return "erro", "Não conheço esse comando"
  if texto.startswith('"'):
    if texto.count('"') != 2 or not texto.endswith('"'):
      return "erro", "Fecha as aspas no fim da frase"
    tipo = "frase"
    texto = texto[1:-1]
  if not palavras(texto):
    return "erro", "Escreve pelo menos uma palavra"
  return tipo, texto


def resposta_frase(indice: Indice, titulos, frase: str) -> str:
  """Pesquisa a frase exata e devolve o texto a mostrar."""
  if titulos is None:
    return "Sem os títulos não procuro frases"
  return apresentar(pesquisar_frase(indice, titulos, frase), titulos)
```

Junta `from frases import pesquisar_frase` e, em `executar`, mais um caso antes do `else`.

```python
    elif tipo == "frase":
      escrever(resposta_frase(indice, titulos, texto))
```

```python
def test_interpretar_aspas():
  aspas = ("erro", "Fecha as aspas no fim da frase")
  casos = [
    (' "A passo" ', ("frase", "A passo")),
    ('"a passo', aspas),
    ('"', aspas),
    ('"a" e "b"', aspas),
    ('"a" passo', aspas),
    ('""', ("erro", "Escreve pelo menos uma palavra")),
    ('"..."', ("erro", "Escreve pelo menos uma palavra")),
    ('o "passo"', ("pesquisa", 'o "passo"')),
  ]
  for linha, esperado in casos:
    assert interpretar(linha) == esperado, linha


def test_sessao_com_frase():
  titulos = ["Passo a passo", "A passo e passo"]
  assert sessao(['"passo a"', ""], titulos) == "1 título\n1. Passo a passo"
  assert sessao(["passo a", ""], titulos).startswith("2 títulos")


def test_frase_sem_titulos():
  indice = construir(["Sol"])
  assert resposta_frase(indice, None, "sol") == "Sem os títulos não procuro frases"
```

Uma aspa sozinha começa e acaba com o mesmo caráter. As duas verificações passam e `texto[1:-1]` dá um texto vazio. A pessoa recebia a mensagem errada.

Só mudou quem lê a linha. `frases.py` e `apresentar` serviram tal como estavam.

</details>

</details>

### B. Mostra o histórico · 10 min

`:historico` mostra as pesquisas desta sessão, da mais antiga para a mais recente.

```text
1. python
2. redes
```

- Só contam pesquisas, com ou sem resultados. Os comandos e os erros não contam.
- A mesma pesquisa duas vezes seguidas conta uma vez. As maiúsculas fazem diferença.
- Sem pesquisas, mostra `Ainda não pesquisaste`.
- Cada chamada a `executar` começa com o histórico vazio.

Que função tem de guardar o histórico? ____________________ Escreve uma função que devolva o texto a mostrar e testa-a sem `sessao`. Depois testa uma sessão completa e duas sessões seguidas.

Um colega juntou o parâmetro `historico=[]` a `executar`. Que teste o apanha?

___

<details><summary>Consultar dica</summary>

Quem sabe quando começa e quando acaba uma sessão? Antes de juntares uma pesquisa, com que elemento a comparas? E se ainda não houver nenhum? Para a última pergunta, recorda a mesa da ficha 10.

<details><summary>Ver solução</summary>

Em `interpretar`, o comando passa a ter dois nomes.

```python
  if texto.startswith(":"):
    comando = texto[1:].strip().lower()
    if comando in ["ajuda", "historico"]:
      return comando, ""
    return "erro", "Não conheço esse comando"
```

```python
def mostrar_historico(historico: list[str]) -> str:
  """Devolve as pesquisas numeradas, uma por linha."""
  if not historico:
    return "Ainda não pesquisaste"
  return "\n".join(f"{i}. {texto}" for i, texto in enumerate(historico, start=1))


def executar(indice: Indice, titulos=None, ler=input, escrever=print) -> None:
  """Responde a uma pesquisa de cada vez, até uma linha vazia."""
  historico = []
  while True:
    tipo, texto = interpretar(ler("Pesquisa? "))
    if tipo == "fim":
      return
    if tipo == "ajuda":
      escrever(AJUDA)
    elif tipo == "historico":
      escrever(mostrar_historico(historico))
    elif tipo == "erro":
      escrever(texto)
    else:
      if historico[-1:] != [texto]:
        historico.append(texto)
      escrever(resposta(indice, texto, titulos))
```

```python
def test_mostrar_historico():
  assert mostrar_historico([]) == "Ainda não pesquisaste"
  assert mostrar_historico(["sol", "Sol"]) == "1. sol\n2. Sol"


def test_sessao_com_historico():
  teclas = ["rio", "rio ", ":ajuda", "...", "mar", "rio", ":historico", ""]
  assert sessao(teclas, ["Sol"]).endswith("\n1. rio\n2. mar\n3. rio")


def test_historico_novo_em_cada_sessao():
  for i in range(2):
    teclas = [":historico", "rio", ""]
    esperado = "Ainda não pesquisaste\nSem resultados"
    assert sessao(teclas, ["Sol"]) == esperado
```

`executar` guarda a lista, porque é a sua sessão. Com `historico=[]`, todas as sessões partilhavam a mesma lista e a segunda já começava com `rio`. O último teste apanha esse erro.

`historico[-1:]` dá uma lista com o último elemento, ou vazia se não houver nenhum. `historico[-1]` dava `IndexError` na primeira pesquisa. A palavra `historico`, sem os dois pontos, continua a ser uma pesquisa.

</details>

</details>

### C. Aceita letras trocadas de lugar · 10 min

`pyhton` é um engano comum, mas não dá sugestões. Porquê? ____________________

Muda `parecidas` para aceitar também a troca de lugar de duas letras **seguidas**. Uma palavra continua a não ser parecida consigo própria.

1. Escreve primeiro os testes. Inclui `passo` com `passo` e duas letras trocadas que não estejam seguidas.
2. Confirma na consola que `pyhton` já sugere `python`.

Quem queria `contar` e escreveu `conta` recebe sugestões? ____ Porquê?

___

<details><summary>Consultar dica</summary>

Quantas posições mudam quando duas letras trocam de lugar? Constrói cada troca com fatias. O que acontece a `passo` se trocares os dois `s`?

<details><summary>Ver solução</summary>

Trocar `ht` por `th` muda duas posições. A regra antiga só aceita uma.

```python
def parecidas(a: str, b: str) -> bool:
  """Diz se uma mudança transforma a em b.

  Uma mudança troca, junta ou retira uma letra, ou troca de lugar duas seguidas.
  """
  if a == b:
    return False
  if len(a) == len(b):
    if sum(1 for x, y in zip(a, b) if x != y) == 1:
      return True
    return any(a[:i] + a[i + 1] + a[i] + a[i + 2:] == b for i in range(len(a) - 1))
  if len(a) > len(b):
    maior, menor = a, b
  else:
    maior, menor = b, a
  return any(maior[:i] + maior[i + 1:] == menor for i in range(len(maior)))
```

```python
def test_letras_trocadas():
  for a, b in [("pyhton", "python"), ("oslo", "solo"), ("mra", "mar"), ("ab", "ba")]:
    assert parecidas(a, b), (a, b)
    assert parecidas(b, a), (b, a)
  for a, b in [("passo", "passo"), ("ram", "mar"), ("abcd", "badc")]:
    assert not parecidas(a, b), (a, b)
```

Trocar os dois `s` de `passo` dá a mesma palavra. Sem a primeira verificação, `passo` era parecida consigo própria.

O teste antigo que usava `rio` e `roi` passa a falhar, porque o contrato mudou. Retira esse par.

`conta` existe no catálogo e tem resultados. A consola não sabe que querias outra palavra. As sugestões só tratam enganos que dão uma palavra desconhecida.

</details>

</details>
