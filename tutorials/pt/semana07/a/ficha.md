# 13 · Ficheiros, caminhos e tratamento de exceções

*Semana 07 · Aula A · 90 min*

As variáveis desaparecem quando o programa acaba. Os ficheiros ficam. Só que um ficheiro pode faltar, estar vazio ou ter linhas estragadas, e um programa distraído apaga o trabalho de um mês. Hoje vais ler e escrever ficheiros e decidir o que acontece quando alguma coisa falha.

Clica em **Começar**. Abre os ficheiros desta aula em `semana07/a`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**. Se estragares um ficheiro `.txt` entregue, elimina-o no explorador e volta a clicar em **Começar**, que copia os que faltam.

## 1. Monta caminhos · 5 min

Um `Path` representa um caminho. `/` junta as partes, também no Windows. Já não precisas das `\\` da ficha 6.

```python
>>> from pathlib import Path
>>> copia = Path("fotos") / "praia.tar.gz"
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `copia.name` | | |
| `copia.suffix` | | |
| `copia.stem` | | |
| `copia.parent == Path("fotos")` | | |
| `copia.exists()` | | |
| `"fotos" / "praia.txt"` | | |

Com `copia.parent` e `copia.stem`, escreve o caminho de `praia.tar.txt` na mesma pasta. ______________________________

<details><summary>Consultar dica</summary>

Compara com a função `extensao` da ficha 6. Qual dos pontos conta? Na última pergunta há um `/` e um `+`. Qual deles se faz primeiro?

<details><summary>Ver solução</summary>

Os resultados são `'praia.tar.gz'`, `'.gz'`, `'praia.tar'`, `True`, `False` e `TypeError`. `suffix` é o que vem do último ponto em diante, com o ponto, e `stem` é o resto do nome. Criar um `Path` não cria o ficheiro. Entre dois textos, `/` não junta nada. Pelo menos um dos lados tem de ser um `Path`.

```python
>>> copia.parent / (copia.stem + ".txt")
```

Sem parênteses, o `/` faz-se antes do `+` e dá `TypeError`, porque não podes somar um texto a um `Path`. A consola mostra `WindowsPath('fotos/praia.tar.txt')` no Windows e `PosixPath('fotos/praia.tar.txt')` nos outros sistemas.

</details>

</details>

## 2. Encontra a pasta de trabalho · 5 min

Um caminho **relativo** parte da **pasta de trabalho**, que `Path.cwd()` mostra. Com **Ctrl+R** e **Ctrl+T**, é a do ficheiro que executas. `caminho.resolve()` dá o caminho completo.

1. Executa `rota.py`. `titulos.txt` está no explorador, mas o programa não o encontra. Mostra o caminho completo. O que está errado? ____________________
2. Corrige o caminho.
3. Executa um programa da ficha 10. Depois, na consola, importa `Path` e vê se `Path("titulos.txt")` existe. ____ Em que pasta está a consola? ____________

<details><summary>Consultar dica</summary>

Lê o caminho completo da esquerda para a direita. Alguma pasta aparece duas vezes? No passo 3, `Path.cwd()` responde por ti.

<details><summary>Ver solução</summary>

O caminho completo acaba em `semana07/a/semana07/a/titulos.txt`. O programa já corre dentro de `semana07/a` e procura lá outra pasta `semana07`. Basta o nome do ficheiro.

```python
from pathlib import Path

caminho = Path("titulos.txt")
print("Existe?", caminho.exists())
print(caminho.resolve())
```

No passo 3 obténs `False`. A consola fica na pasta do último programa executado, `semana05/b`. O mesmo caminho relativo indica ficheiros diferentes em pastas diferentes. Quando um ficheiro «desaparece», mostra `caminho.resolve()` antes de mudares o código.

</details>

</details>

## 3. Lê linha a linha · 10 min

`open` abre um ficheiro. Cada leitura continua onde a anterior parou. `readline` lê uma linha e `read` lê o que falta.

```python
>>> f = Path("titulos.txt").open(encoding="utf-8")
```

Vê `titulos.txt` no editor. Prevê e executa pela ordem.

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `f.readline()` | | |
| `f.readline()` | | |
| `f.readline() == "Árvores e pesquisa"` | | |
| `f.read()` | | |
| `f.read()` | | |
| `f.close()` | | |
| `f.read()` | | |

`with` fecha o ficheiro no fim do bloco, mesmo que haja um erro. Um `for` lê uma linha em cada volta.

```python
with Path("titulos.txt").open(encoding="utf-8") as f:
  for linha in f:
    print(len(linha))
```

`procurar`, em `leitura.py`, passa nos dois testes de `test_leitura.py`.

1. Executa `leitura.py`. Por que não encontra um título que está no ficheiro? Escreve um teste que falhe e corrige a função.
2. Alguém trocou `==` por `in`. Junta um teste que apanhe essa versão.

O que tinha de especial o ficheiro dos testes entregues? ____________________

<details><summary>Consultar dica</summary>

Cada linha traz o `\n` consigo. O que distingue uma linha vazia do fim do ficheiro? Para o passo 1, recorda o método que retira espaços e mudanças de linha das pontas. Para o passo 2, pensa num título que faça parte de outro.

<details><summary>Ver solução</summary>

Os resultados são `'Programação em Python\n'`, `'\n'`, `False`, `'Índices\n'`, `''`, nada e `ValueError`. A linha vazia ainda tem o seu `\n`. No fim do ficheiro já não há nada e `read` devolve um texto vazio, sem erro. Para ler outra vez, abre o ficheiro de novo. Depois do `close`, ler dá erro.

```python
def procurar(caminho, titulo):
  """Devolve o número da primeira linha igual ao título ou None."""
  with caminho.open(encoding="utf-8") as f:
    for numero, linha in enumerate(f, start=1):
      if linha.strip() == titulo:
        return numero
  return None
```

```python
def test_titulo_seguido_de_outro(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Árvores\nRedes\nÁrvores\n", encoding="utf-8")
  assert procurar(p, "Árvores") == 1


def test_titulo_dentro_de_outro(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Redes locais\nRedes\n", encoding="utf-8")
  assert procurar(p, "Redes") == 2
```

O programa comparava `"Índices\n"` com `"Índices"`. Nos testes entregues, `Redes` é a última linha e não tem `\n` a seguir. É a única que a função inicial encontra. Com `in`, o último teste dá 1 em vez de 2. O `return` dentro do `with` também fecha o ficheiro.

</details>

</details>

## 4. Troca a codificação · 5 min

Um ficheiro guarda **bytes**, números de 0 a 255. A **codificação** diz que caracteres representam. `write_text` e `read_text` escrevem e leem o ficheiro inteiro.

```python
>>> p = Path("antigo.txt")
>>> p.write_text("Ação", encoding="utf-8")
```

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `p.read_text(encoding="cp1252")` | | |
| `p.write_text("Ação", encoding="cp1252")` | | |
| `p.read_text(encoding="utf-8")` | | |

`cp1252` é uma codificação antiga do Windows. Sem `encoding`, o tpy usa UTF-8. Fora dele, pode ser `cp1252`. Indica-a sempre.

Que engano é pior, o da primeira linha ou o da última? Porquê?

___

<details><summary>Consultar dica</summary>

Em UTF-8, `ç` e `ã` ocupam dois bytes cada. Em `cp1252`, cada byte é um caráter. Quantos caracteres esperas na primeira linha? No fim, pergunta quem repara no problema.

<details><summary>Ver solução</summary>

Os resultados são `'AÃ§Ã£o'`, `4` e `UnicodeDecodeError`. `write_text` devolve o número de caracteres que escreveu.

Na primeira linha, os seis bytes do ficheiro passam a seis caracteres. Na última, os bytes escritos em `cp1252` não formam UTF-8 válido e o Python recusa-os.

O engano da primeira linha é o pior. Não há erro e o programa continua com texto estragado. Se o gravares, estragas também o ficheiro. Quando vires `Ã§`, desconfia da codificação.

</details>

</details>

## 5. Distingue vazio de ausente · 10 min

Um ficheiro vazio existe. Abrir um que falta dá `FileNotFoundError`. Se uma linha do `try` der o erro indicado no `except`, o Python salta para lá e o programa continua. Os outros erros param o programa, como antes.

```python
try:
  posicao = nomes.index("Eva")
except ValueError:
  posicao = -1
```

1. Em `ficheiros.py`, escreve `ler(caminho)`. Devolve uma lista com as linhas, sem os `\n`, ou `None` se o ficheiro não existir. `texto.splitlines()` corta um texto pelas mudanças de linha.
2. Num teste, `tmp_path` é uma pasta vazia, nova em cada teste. Assim, nunca estragas ficheiros teus. Em `test_ficheiros.py`, junta o caso do ficheiro em falta.
3. Muda o programa principal para mostrar `Não existe`, `Vazio` ou o número de linhas. Experimenta os três casos.

Se `ler` devolvesse `[]` nos dois casos, o que perdia quem a chama? Por que não serve `if not linhas` no passo 3?

___

<details><summary>Consultar dica</summary>

Que linha pode falhar? Só essa precisa de ficar dentro do `try`. Para o teste, basta um caminho dentro de `tmp_path` onde nunca escreveste nada. No programa, pergunta primeiro por `None`.

<details><summary>Ver solução</summary>

```python
def ler(caminho):
  """Devolve a lista das linhas ou None se o ficheiro não existir."""
  try:
    texto = caminho.read_text(encoding="utf-8")
  except FileNotFoundError:
    return None
  return texto.splitlines()
```

```python
def test_ausente(tmp_path):
  assert ler(tmp_path / "ausente.txt") is None
```

```python
if __name__ == "__main__":
  linhas = ler(Path("titulos.txt"))
  if linhas is None:
    print("Não existe")
  elif linhas:
    print("Linhas", len(linhas))
  else:
    print("Vazio")
```

`titulos.txt` tem 4 linhas, porque a linha vazia também conta. Com `[]` nos dois casos, quem chama não sabia se o caminho estava errado. `None` e `[]` contam ambos como falsos e `if not linhas` junta-os outra vez.

`split("\n")` não serve. Deixa um texto vazio a mais quando o ficheiro acaba em `\n` e dá `['']` num ficheiro vazio.

</details>

</details>

## 6. Escreve sem perder dados · 10 min

O primeiro argumento de `open` é o **modo**. `"w"` escreve um ficheiro do início, `"a"` acrescenta no fim e `"x"` só cria ficheiros novos. Sem modo, `open` só lê.

`escrita.py` escreve em `teste.txt` e lê-o três vezes pelo caminho. O que aparece depois de cada letra?

| Letra | Previsão | Resultado |
| --- | --- | --- |
| A | | |
| B | | |
| C | | |

Que instrução apagou `um`? ____________ Qual levou `dois` até ao ficheiro? ____________ Na consola, que erro dá `p.open("x", encoding="utf-8")`? ____________

1. `write` não muda de linha. No fim do programa, usa `with` e `"a"` para pôr `três` numa linha própria. Que texto passaste a `write`? ____________
2. `resumir`, em `ficheiros.py`, passa agora em todos os testes, mas pode destruir dados. Descobre quando. Escreve um teste que falhe e corrige a função.

<details><summary>Consultar dica</summary>

Entre o `open` e a letra A, o programa ainda não escreveu nada. O que já aconteceu ao ficheiro? Em `resumir`, imagina que `destino` já tem um resumo antigo. Segue a função com uma origem que não existe.

<details><summary>Ver solução</summary>

Depois de A e de B não aparece nada. Depois de C aparece `dois`. `open` com `"w"` apaga logo o conteúdo, antes de escreveres. O Python junta o texto na memória e só o envia para o ficheiro mais tarde, o mais tardar no `close`. Com `with`, isso acontece no fim do bloco. Na consola não vias esta diferença, porque o tpy envia o texto no fim de cada instrução.

`"x"` dá `FileExistsError`, porque `teste.txt` já existe.

```python
with p.open("a", encoding="utf-8") as f:
  f.write("\ntrês\n")
```

`dois` não tinha `\n`. Sem o primeiro, ficava `doistrês`.

```python
def resumir(origem, destino):
  """Grava em destino o número de linhas de origem. Diz se conseguiu."""
  linhas = ler(origem)
  if linhas is None:
    return False
  with destino.open("w", encoding="utf-8") as f:
    f.write(str(len(linhas)))
  return True
```

```python
def test_resumo_antigo_fica(tmp_path):
  destino = tmp_path / "resumo.txt"
  destino.write_text("4", encoding="utf-8")
  assert not resumir(tmp_path / "ausente.txt", destino)
  assert destino.read_text(encoding="utf-8") == "4"


def test_resumo_antigo_muda(tmp_path):
  origem = tmp_path / "a.txt"
  origem.write_text("a\nb\n", encoding="utf-8")
  destino = tmp_path / "resumo.txt"
  destino.write_text("4", encoding="utf-8")
  assert resumir(origem, destino)
  assert destino.read_text(encoding="utf-8") == "2"
```

A versão inicial abria o destino antes de saber se havia alguma coisa para gravar. Quando a origem faltava, devolvia `False`, como devia, e deixava o resumo antigo vazio. O teste entregue para esse caso só via o valor devolvido. Primeiro lê e verifica. Só depois abre com `"w"`. O segundo teste confirma que um resumo antigo é substituído quando há dados. Com `"a"`, ficava `42`.

</details>

</details>

## 7. Pergunta outra vez · 10 min

Executa `andar.py` e responde `cave`. Que erro aparece depois da mensagem? ____________ Porquê? ____________________

Na ficha 6 usaste `isdigit` antes de converter. Compara.

| Texto | `isdigit()` | `int(texto)` |
| --- | --- | --- |
| `"-5"` | | |
| `"²"` | | |
| `" 7 "` | | |
| `"3.5"` | | |

`while True` repete até chegar a um `break` ou a um `return`.

```python
while True:
  nome = input("Nome? ")
  if nome:
    break
```

Um `try` pode ter um `else`, depois do `except`. Só corre se não houver erro.

O elevador vai do andar -2 ao 10. Em `andar.py`, escreve `pedir_inteiro(pergunta, minimo, maximo)`, que repete a pergunta até poder devolver um inteiro entre os dois limites. Mostra mensagens diferentes para `cave` e para `11`. Deixa no `try` só a linha que pode falhar.

Para verificar um PIN de quatro algarismos, usavas `isdigit` ou `try`? Porquê?

___

<details><summary>Consultar dica</summary>

Se `int` falhar, a atribuição chega a acontecer? Na função, o que fazes com o número no `else` depende dos limites. Se não servir, o ciclo recomeça sozinho. No PIN, pensa em `0042`.

<details><summary>Ver solução</summary>

Aparece `NameError`. A linha `andar = ...` falhou antes de criar a variável. O `except` mostrou a mensagem e o programa continuou sem ela.

Os pares da tabela são `False` e `-5`, `True` e `ValueError`, `False` e `7`, `False` e `ValueError`.

```python
def pedir_inteiro(pergunta, minimo, maximo):
  """Repete a pergunta até receber um inteiro entre os dois limites."""
  while True:
    try:
      n = int(input(pergunta))
    except ValueError:
      print("Escreve um número inteiro.")
    else:
      if minimo <= n <= maximo:
        return n
      print(f"Escolhe um andar de {minimo} a {maximo}.")


if __name__ == "__main__":
  andar = pedir_inteiro("Andar? ", -2, 10)
  print("Faltam", 10 - andar, "andares para o terraço")
```

Quando queres um número, usa `try`. O próprio `int` decide o que consegue converter, e aceita negativos e espaços nas pontas. Um PIN não é um número. É um texto com uma regra sobre os caracteres. `int("0042")` dá 42 e perde os zeros. Aí usa `isdigit` e `len`. Se depois precisares mesmo de converter, `isdigit` não chega, por causa do `²`.

</details>

</details>

## 8. Decide quem avisa · 15 min

Um `except` sem nome apanha qualquer erro, até os teus enganos. Executa `passos.py`. A mensagem é falsa, porque `passos.txt` está na pasta.

1. Retira o `try` e o `except`. O teste de `test_passos.py` já passa, porque `pytest.raises(Exception)` aceita quase qualquer erro. Executa o programa. Que erro apanhou o teste? ____________ Corrige-o. Que outro erro estava escondido? ____________

`raise` lança um erro e acaba a função. No teste, `match` procura um texto na mensagem.

```python
def levantar(saldo, valor):
  if valor > saldo:
    raise ValueError(f"faltam {valor - saldo} €")


def test_sem_saldo():
  with pytest.raises(ValueError, match="faltam 5"):
    levantar(10, 15)
```

2. Reescreve `media` com estas regras. No teste entregue, exige um `ValueError` com `linha 2`. Testa também as outras regras.

- As linhas vazias não contam para a média.
- Uma linha que não seja um inteiro lança `ValueError`, com a mensagem `linha 2: muitos`.
- Um ficheiro sem números lança `ValueError`, com a mensagem `sem dados`.
- `media` não trata o ficheiro em falta.

3. Só o programa principal usa `print`. Um `try` pode ter vários `except`. `except ValueError as erro` guarda o erro e `print(erro)` mostra a mensagem. Trata os dois erros.

Por que não deve ser `media` a mostrar a mensagem? O que perdias se ela devolvesse `None`?

___

<details><summary>Consultar dica</summary>

Uma linha vazia no fim do ficheiro também chega ao `int`. Dentro do ciclo, põe um `try` só à volta da conversão e lança o teu erro no `except`. Para a média, precisas de contar os números que somaste e não as linhas.

<details><summary>Ver solução</summary>

O teste apanhou um `NameError`, porque `lihna` está mal escrito. Passava sem a função chegar à linha `muitos`. O outro erro é o `ValueError` de `int("")`, na linha vazia do fim.

```python
from pathlib import Path


def media(caminho):
  """Devolve a média dos passos. Lança ValueError se os dados não servirem."""
  linhas = caminho.read_text(encoding="utf-8").splitlines()
  passos = []
  for numero, linha in enumerate(linhas, start=1):
    if linha.strip():
      try:
        passos.append(int(linha))
      except ValueError:
        raise ValueError(f"linha {numero}: {linha}")
  if not passos:
    raise ValueError("sem dados")
  return sum(passos) / len(passos)


if __name__ == "__main__":
  try:
    resultado = media(Path("passos.txt"))
  except FileNotFoundError:
    print("Não encontro passos.txt")
  except ValueError as erro:
    print("Dados errados,", erro)
  else:
    print("Média", resultado)
```

```python
import pytest
from passos import media


def test_linha_com_texto(tmp_path):
  p = tmp_path / "passos.txt"
  p.write_text("4200\nmuitos\n", encoding="utf-8")
  with pytest.raises(ValueError, match="linha 2: muitos"):
    media(p)


def test_linhas_vazias_nao_contam(tmp_path):
  p = tmp_path / "passos.txt"
  p.write_text("4000\n\n6000\n \n", encoding="utf-8")
  assert media(p) == 5000


def test_numero_conta_linhas_vazias(tmp_path):
  p = tmp_path / "passos.txt"
  p.write_text("4200\n\ntrês mil\n", encoding="utf-8")
  with pytest.raises(ValueError, match="linha 3: três mil"):
    media(p)


def test_sem_dados(tmp_path):
  p = tmp_path / "passos.txt"
  p.write_text("\n", encoding="utf-8")
  with pytest.raises(ValueError, match="sem dados"):
    media(p)


def test_ficheiro_em_falta(tmp_path):
  with pytest.raises(FileNotFoundError):
    media(tmp_path / "ausente.txt")
```

O programa mostra `Média 6100.0`. Com o `try` à volta de tudo, qualquer falha parecia um ficheiro em falta.

`media` não sabe se quem a chama quer mostrar uma mensagem, repetir a pergunta ou passar ao ficheiro seguinte. Por isso, lança o erro e deixa decidir. Com `None`, perdias a razão da falha e o número da linha. E quem se esquecesse de verificar continuava com um valor errado. Um erro que ninguém apanha para o programa. Devolve `None` quando a falta é uma resposta normal, como em `procurar`.

</details>

</details>

## 9. Limpa as leituras de um frigorífico · 20 min

O frigorífico de uma farmácia grava uma leitura por linha, com a hora e a temperatura. Às vezes, o sensor falha. O programa lê `frigorifico.txt` e separa as leituras certas das erradas.

```text
Ficheiro? frio.txt
Não consigo abrir
Ficheiro? frigorifico.txt
Linha 2: faltam ou sobram dados
Linha 5: 24 não é uma hora
Linha 7: quatro não é um inteiro
Leituras certas = 3
```

- Uma leitura tem dois inteiros, a hora, de 0 a 23, e a temperatura, que pode ser negativa.
- As linhas vazias não são erros, mas contam para a numeração.
- As leituras certas ficam em `frigorifico-limpo.txt`, uma por linha, na pasta do original. O original nunca muda.
- O programa pergunta até conseguir ler o ficheiro. `except OSError` apanha `FileNotFoundError` e outros erros de ficheiros, como tentar ler uma pasta. Um ficheiro que não esteja em UTF-8 também não serve.

Escolhe os nomes dos ficheiros de código. Só o programa principal usa `input` e `print`. Decide que funções lançam erros e quem os apanha.

| Função e parâmetros | O que devolve ou lança | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |

Escreve os testes antes das funções, com `tmp_path`. Um deles confirma que o original fica igual.

Alguém pôs o `for` das linhas dentro de um só `try`. Que leituras certas do exemplo se perdem?

___

- [ ] Experimentei só Enter, um ficheiro vazio, um com todas as linhas erradas e um com acentos em `cp1252`. O programa nunca terminou com um erro.

<details><summary>Consultar dica</summary>

Começa por uma função que recebe **uma** linha e lança `ValueError` com a razão. Outra percorre as linhas, apanha esse erro e junta-lhe o número. Devolve duas listas. A que grava pode calcular o destino com `parent`, `stem` e `suffix`.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `limpeza.py`.

```python
from pathlib import Path


def validar(linha):
  """Lança ValueError, com a razão, se a linha não for uma leitura."""
  partes = linha.split()
  if len(partes) != 2:
    raise ValueError("faltam ou sobram dados")
  for parte in partes:
    try:
      int(parte)
    except ValueError:
      raise ValueError(f"{parte} não é um inteiro")
  if not 0 <= int(partes[0]) <= 23:
    raise ValueError(f"{partes[0]} não é uma hora")


def separar(linhas):
  """Devolve as leituras certas e as mensagens de erro."""
  certas = []
  erros = []
  for numero, linha in enumerate(linhas, start=1):
    if linha.strip():
      try:
        validar(linha)
      except ValueError as erro:
        erros.append(f"Linha {numero}: {erro}")
      else:
        certas.append(linha)
  return certas, erros


def gravar_limpo(origem, certas):
  """Grava as leituras certas ao lado do original e devolve o caminho."""
  destino = origem.parent / f"{origem.stem}-limpo{origem.suffix}"
  with destino.open("w", encoding="utf-8") as f:
    for linha in certas:
      f.write(linha + "\n")
  return destino


if __name__ == "__main__":
  while True:
    origem = Path(input("Ficheiro? "))
    try:
      linhas = origem.read_text(encoding="utf-8").splitlines()
    except OSError:
      print("Não consigo abrir")
    except UnicodeDecodeError:
      print("Não consigo abrir")
    else:
      break
  certas, erros = separar(linhas)
  gravar_limpo(origem, certas)
  for erro in erros:
    print(erro)
  print(f"Leituras certas = {len(certas)}")
```

Estes são os testes, em `test_limpeza.py`.

```python
import pytest
from limpeza import gravar_limpo, separar, validar


def test_limites_da_hora():
  assert separar(["0 4", "23 4"]) == (["0 4", "23 4"], [])


def test_hora_fora_dos_limites():
  with pytest.raises(ValueError, match="24 não é uma hora"):
    validar("24 4")
  with pytest.raises(ValueError, match="-1 não é uma hora"):
    validar("-1 4")


def test_partes_a_menos_e_a_mais():
  with pytest.raises(ValueError, match="faltam ou sobram"):
    validar("9")
  with pytest.raises(ValueError, match="faltam ou sobram"):
    validar("9 4 5")


def test_sem_inteiro():
  with pytest.raises(ValueError, match="nove não é um inteiro"):
    validar("nove 4")
  with pytest.raises(ValueError, match="4.5 não é um inteiro"):
    validar("9 4.5")


def test_numeros_das_linhas():
  linhas = ["8 4", "9", " ", "10 -1", "24 4"]
  erros = ["Linha 2: faltam ou sobram dados", "Linha 5: 24 não é uma hora"]
  assert separar(linhas) == (["8 4", "10 -1"], erros)


def test_grava_ao_lado_do_original(tmp_path):
  origem = tmp_path / "frio.txt"
  origem.write_text("8 4\n9\n10 -1\n", encoding="utf-8")
  destino = gravar_limpo(origem, ["8 4", "10 -1"])
  assert destino == tmp_path / "frio-limpo.txt"
  assert destino.read_text(encoding="utf-8") == "8 4\n10 -1\n"
  assert origem.read_text(encoding="utf-8") == "8 4\n9\n10 -1\n"


def test_substitui_o_ficheiro_limpo_antigo(tmp_path):
  destino = tmp_path / "frio-limpo.txt"
  destino.write_text("0 4\n", encoding="utf-8")
  gravar_limpo(tmp_path / "frio.txt", ["8 4"])
  assert destino.read_text(encoding="utf-8") == "8 4\n"
```

Com um só `try` à volta do ciclo, o primeiro erro acaba com ele. Só se salvava a leitura das 8 horas. As das 10 e das 11 perdiam-se, sem nenhum aviso sobre elas. O `try` tem de ficar dentro do ciclo, para cada linha falhar sozinha.

`validar` conhece a razão, `separar` conhece o número da linha e o programa principal decide o que mostrar. Com Enter, `Path("")` é a própria pasta. Tentar lê-la não dá `FileNotFoundError`, mas dá um `OSError`. `UnicodeDecodeError` não é um `OSError` e precisa do seu próprio `except`. Com `isdigit`, a leitura `10 -1` era recusada.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Descobre quando corre o finally · 10 min

`finally` é a última parte de um `try`. Corre sempre, com ou sem erro. Lê `ordem.py`, prevê e experimenta na consola.

| Chamada | Letras | Valor ou erro |
| --- | --- | --- |
| `dividir("20")` | | |
| `dividir("x")` | | |
| `dividir("0")` | | |

1. Por que não apanha o `except` o erro da última chamada? ____________________
2. Acrescenta `return -1` no fim do bloco `finally` e repete a última chamada. O que aconteceu ao erro? ____________ Retira a linha.
3. Num ficheiro novo, `fechar.py`, escreve `contar_linhas(caminho)` **sem** `with`. Fecha o ficheiro num `finally`. Testa também um ficheiro em falta.

O que acontece no passo 3 se puseres o `open` dentro do `try` e o ficheiro faltar?

___

<details><summary>Consultar dica</summary>

Segue uma chamada de cada vez. O `return` acaba a função, mas o que corre antes de ela acabar? No passo 3, que variável precisa de existir quando chegas ao `finally`?

<details><summary>Ver solução</summary>

As chamadas mostram `A B D E` e dão `5`, mostram `A C E` e dão `0`, mostram `A B D E` e dão `ZeroDivisionError`. O `E` aparece sempre, mesmo depois de um `return`.

O `except` só vigia o bloco `try`. A divisão está no `else`. Além disso, só apanha `ValueError`. Com `return -1` no `finally`, a chamada devolve -1 e o erro desaparece. A partir do Python 3.14 aparece um `SyntaxWarning` nessa linha. Nunca ponhas um `return` num `finally`.

```python
def contar_linhas(caminho):
  """Devolve o número de linhas do ficheiro."""
  f = caminho.open(encoding="utf-8")
  try:
    return len(f.read().splitlines())
  finally:
    f.close()
```

```python
import pytest
from fechar import contar_linhas


def test_linhas(tmp_path):
  p = tmp_path / "a.txt"
  p.write_text("Índice\n\nFim\n", encoding="utf-8")
  assert contar_linhas(p) == 3


def test_ficheiro_em_falta(tmp_path):
  with pytest.raises(FileNotFoundError):
    contar_linhas(tmp_path / "ausente.txt")
```

Com o `open` dentro do `try`, a variável `f` não chega a existir. O `f.close()` do `finally` dá `UnboundLocalError`, que toma o lugar do erro verdadeiro. Quem esperava um `FileNotFoundError` já não o apanha. O `with` fecha o ficheiro por ti. Usa-o sempre que puderes.

</details>

</details>

### B. Junta uma linha sem a colar · 10 min

`acrescentar`, em `diario.py`, junta uma linha a um ficheiro. Os dois testes de `test_diario.py` passam. Mesmo assim, há ficheiros em que a linha nova se cola à anterior.

1. Descobre que ficheiros são. ____________________ Cria um no editor e confirma com `diario.py`.
2. Escreve um teste que falhe e corrige a função.
3. Testa também um ficheiro vazio. Não pode ficar com uma linha em branco no início.
4. A tua função deve tratar só o erro do ficheiro em falta. Com um diário em `cp1252`, escreve um teste que falhe se ela apanhar todos os erros.

Por que nunca encontravam o erro do passo 1 os testes que só usam `acrescentar`?

___

<details><summary>Consultar dica</summary>

Quem escreveu a última linha do ficheiro? Nem todas as pessoas carregam em Enter no fim. Antes de acrescentares, lê o que lá está. Decide o que fazer se o ficheiro ainda não existir.

<details><summary>Ver solução</summary>

São os ficheiros com texto que não acabam em `\n`.

```python
def acrescentar(caminho, linha):
  """Junta uma linha no fim do ficheiro. Cria-o se não existir."""
  try:
    texto = caminho.read_text(encoding="utf-8")
  except FileNotFoundError:
    texto = ""
  with caminho.open("a", encoding="utf-8") as f:
    if texto and not texto.endswith("\n"):
      f.write("\n")
    f.write(linha + "\n")
```

O último destes testes precisa de `import pytest` no início do ficheiro.

```python
def test_sem_mudanca_de_linha_no_fim(tmp_path):
  p = tmp_path / "diario.txt"
  p.write_text("Álgebra", encoding="utf-8")
  acrescentar(p, "Física")
  assert p.read_text(encoding="utf-8") == "Álgebra\nFísica\n"


def test_diario_vazio(tmp_path):
  p = tmp_path / "diario.txt"
  p.write_text("", encoding="utf-8")
  acrescentar(p, "seg")
  assert p.read_text(encoding="utf-8") == "seg\n"


def test_outra_codificacao(tmp_path):
  p = tmp_path / "diario.txt"
  p.write_text("Ação", encoding="cp1252")
  with pytest.raises(UnicodeDecodeError):
    acrescentar(p, "ter")
  assert p.read_text(encoding="cp1252") == "Ação"
```

`acrescentar` deixa sempre um `\n` no fim. Um ficheiro que só passou por ela está sempre em ordem. O problema vem de fora, de um editor ou de outro programa. Nos testes, cria também ficheiros que a tua função nunca criaria. Com `except Exception`, o diário em `cp1252` passava por vazio e ficava com duas codificações misturadas.

</details>

</details>

### C. Guarda cópias numeradas · 15 min

Em `copias.py`, um ficheiro novo, escreve `guardar_copia(caminho)`. A primeira cópia de `notas.txt` chama-se `notas-1.txt`, a segunda `notas-2.txt`, e assim por diante, na mesma pasta. A função usa o primeiro número livre e devolve o caminho da cópia.

Uma cópia que já existe nunca pode mudar. Usa o modo `"x"`, que lança `FileExistsError`. Se o original faltar, a função não cria nada e deixa passar o erro.

Escolhe os testes. Um deles tem de falhar se a função escrever por cima de uma cópia antiga.

Alguém usou `exists()` para escolher o nome e depois abriu com `"w"`. Quando é que isso destrói uma cópia?

___

<details><summary>Consultar dica</summary>

Lê o original antes de criares qualquer ficheiro. Depois tenta criar a cópia com o número 1. Se já existir, passa ao número seguinte e tenta outra vez. Que forma do `try` te diz que correu bem?

<details><summary>Ver solução</summary>

```python
def guardar_copia(caminho):
  """Copia o ficheiro para o primeiro nome numerado livre. Devolve o caminho."""
  texto = caminho.read_text(encoding="utf-8")
  numero = 1
  while True:
    copia = caminho.parent / f"{caminho.stem}-{numero}{caminho.suffix}"
    try:
      with copia.open("x", encoding="utf-8") as f:
        f.write(texto)
    except FileExistsError:
      numero += 1
    else:
      return copia
```

```python
import pytest
from copias import guardar_copia


def test_primeira_copia(tmp_path):
  p = tmp_path / "notas.txt"
  p.write_text("Olá\n", encoding="utf-8")
  copia = guardar_copia(p)
  assert copia == tmp_path / "notas-1.txt"
  assert copia.read_text(encoding="utf-8") == "Olá\n"
  assert p.read_text(encoding="utf-8") == "Olá\n"


def test_copias_antigas_ficam(tmp_path):
  p = tmp_path / "notas.txt"
  p.write_text("nova", encoding="utf-8")
  antiga = tmp_path / "notas-1.txt"
  antiga.write_text("antiga", encoding="utf-8")
  assert guardar_copia(p) == tmp_path / "notas-2.txt"
  assert guardar_copia(p) == tmp_path / "notas-3.txt"
  assert antiga.read_text(encoding="utf-8") == "antiga"


def test_original_em_falta(tmp_path):
  with pytest.raises(FileNotFoundError):
    guardar_copia(tmp_path / "notas.txt")
  assert not (tmp_path / "notas-1.txt").exists()
```

Entre o `exists()` e o `open`, outro programa pode criar o ficheiro. O `"w"` apagava-o. Com `"x"`, verificar e criar são um só passo.

O ciclo acaba, porque o número aumenta em cada volta e só há um número limitado de cópias na pasta. Apanha só `FileExistsError`. Com `except OSError`, uma pasta onde não podes escrever dava um ciclo sem fim.

</details>

</details>
