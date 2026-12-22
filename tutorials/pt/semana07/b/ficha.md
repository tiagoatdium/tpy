# 14 · Leitura e escrita de dados em CSV e JSON

*Semana 07 · Aula B · 90 min*

Os dados passam de programa em programa. Saem de uma folha de cálculo e entram num jogo ou num site. Hoje vais ler e escrever os dois formatos mais comuns, desconfiar do que recebes e conferir o que entregas.

Clica em **Começar**. Abre os ficheiros desta aula em `semana07/b`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**. Os programas só leem os ficheiros entregues. Escrevem sempre noutros.

## 1. Descobre a vírgula que pertence ao título · 5 min

Num ficheiro **CSV**, cada linha é um registo e as vírgulas separam os campos. Um campo com vírgulas fica entre aspas. `csv.reader` separa os campos de um ficheiro ou de uma lista de linhas.

```python
>>> import csv
>>> linha = '9,"Python, passo a passo"'
```

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `len(linha.split(","))` | | |
| `list(csv.reader([linha]))` | | |
| `list(csv.reader(['2,"Diz ""olá"""']))` | | |
| `list(csv.reader(['3, "Sim, não"']))` | | |

Que linha de um CSV tem o número 4 e o título `Ler, "ouvir" e ver`? ____________________

<details><summary>Consultar dica</summary>

Conta as vírgulas da linha. Quantas separam campos? Na terceira expressão, vê o que ficou no lugar de duas aspas seguidas. Na quarta, qual é o primeiro caráter do segundo campo?

<details><summary>Ver solução</summary>

Este é o resultado de cada linha.

```text
3
[['9', 'Python, passo a passo']]
[['2', 'Diz "olá"']]
[['3', ' "Sim', ' não"']]
```

`split` não sabe o que são aspas e corta o título. O leitor de CSV respeita-as e retira-as. Dentro de um campo entre aspas, duas aspas seguidas valem uma.

Na última linha, o segundo campo começa por um espaço. As aspas só protegem as vírgulas se forem o primeiro caráter do campo.

```python
>>> list(csv.reader(['4,"Ler, ""ouvir"" e ver"']))
```

</details>

</details>

## 2. Soma números que vieram de um CSV · 5 min

`csv.DictReader` usa a primeira linha, o **cabeçalho**, como chaves e dá um dicionário por registo. `newline=""` deixa as mudanças de linha ao módulo `csv`.

Executa `catalogo.py` e preenche «Antes» na consola. Depois, em `ler_csv`, converte cada `id` para inteiro e repete.

| Expressão | Previsão | Antes | Depois |
| --- | --- | --- | --- |
| `max(livro["id"] for livro in livros)` | | | |
| `sum(livro["id"] for livro in livros)` | | | |

Que resultado de «Antes» é mais perigoso? Porquê? ____________________

Em `test_catalogo.py`, testa um ficheiro só com cabeçalho. `test_grava` só passa no exercício 6.

<details><summary>Consultar dica</summary>

De que tipo são os valores que o programa mostrou? Recorda como o Python compara `"9"` com `"10"`. Para converter, percorre os registos depois de os teres na lista.

<details><summary>Ver solução</summary>

Antes, `max` dá `'9'` e `sum` dá `TypeError`. Depois, dão `10` e `21`.

Num CSV só há texto. `'9'` é maior do que `'10'` porque o primeiro caráter decide. Este resultado é o mais perigoso, porque o programa continua com um valor errado. O `TypeError` obriga-te a olhar.

```python
def ler_csv(caminho):
  """Devolve os livros, um dicionário por linha, com o id inteiro."""
  with caminho.open(encoding="utf-8", newline="") as f:
    registos = list(csv.DictReader(f))
  for registo in registos:
    registo["id"] = int(registo["id"])
  return registos
```

```python
def test_so_cabecalho(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("id,titulo\n", encoding="utf-8")
  assert ler_csv(p) == []
```

O `DictReader` só lê o ficheiro à medida que o percorres. Se criasses a lista fora do `with`, o ficheiro já estava fechado e aparecia `ValueError`.

</details>

</details>

## 3. Abre um ficheiro do Excel · 10 min

O Excel em português separa os campos com `;`, porque a vírgula já serve para os cêntimos. `gastos.csv` imita um ficheiro gravado por ele.

1. Executa `gastos.py`. Quantas chaves tem o registo que aparece? ____ Por que não houve um erro? ____________________
2. Junta `delimiter=";"` aos argumentos de `DictReader` e executa. Na consola, que erro dá `gastos[0]["item"]`? ____________ O que tem a chave a mais? ____________

O Excel pode pôr uma marca invisível, `\ufeff`, no início do ficheiro. A codificação `"utf-8-sig"` retira-a ao ler, se lá estiver, e põe-na ao escrever.

3. Corrige `ler`. Escreve `total(gastos)`, que soma a coluna `valor`. O que dá `float("12,50")`? ____________
4. Em `test_gastos.py`, um ficheiro novo, testa `total` e testa `ler` com a marca e sem ela.

Alguém escreveu `1.250`, com o ponto dos milhares. Que valor lhe dá a tua função? ____

<details><summary>Consultar dica</summary>

Que caráter procura o `DictReader` quando não lhe dizes nada? Compara a chave que o programa mostrou com `'item'`, letra a letra. Antes de converter um valor, troca a vírgula pelo ponto. Para criar um ficheiro com a marca num teste, escolhe a codificação em `write_text`.

<details><summary>Ver solução</summary>

O registo tem uma só chave, `'\ufeffitem;valor'`. O `DictReader` procurou vírgulas e não encontrou nenhuma. Uma tabela com uma só coluna é válida e ninguém avisa. Desconfia quando vires uma chave com `;` lá dentro.

Com `delimiter=";"`, aparece `KeyError`. A chave é `'\ufeffitem'`. O editor do tpy não mostra a marca, mas ela conta como um caráter do nome.

```python
def ler(caminho):
  """Devolve os gastos, um dicionário por linha."""
  with caminho.open(encoding="utf-8-sig", newline="") as f:
    return list(csv.DictReader(f, delimiter=";"))


def total(gastos):
  """Soma os valores, escritos com vírgula decimal."""
  return sum(float(gasto["valor"].replace(",", ".")) for gasto in gastos)
```

```python
import pytest
from gastos import ler, total


def test_com_marca_e_sem_marca(tmp_path):
  p = tmp_path / "a.csv"
  for codificacao in ["utf-8-sig", "utf-8"]:
    p.write_text("item;valor\nChá;1,50\n", encoding=codificacao)
    assert ler(p) == [{"item": "Chá", "valor": "1,50"}]


def test_total():
  gastos = [{"item": "Chá", "valor": "1,50"}, {"item": "Pão", "valor": "2"}]
  assert total(gastos) == pytest.approx(3.5)
```

`float("12,50")` dá `ValueError`. O total de `gastos.csv` é 27.3.

A `1.250` dá o valor `1.25`, sem erro. A função não pode adivinhar se o ponto separa os milhares ou os cêntimos. Pergunta a quem fez o ficheiro.

</details>

</details>

## 4. Fica com as linhas boas · 15 min

`animais.csv` tem a idade, em anos, dos animais de um abrigo. Importa `csv` na consola e vê o que acontece a linhas com campos a menos ou a mais.

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `list(csv.DictReader(["nome,idade", "Nuvem"]))` | | |
| `list(csv.DictReader(["nome,idade", "Nuvem,2,5"]))` | | |
| `int(None)` | | |

Os campos a mais ficam na chave `None`.

1. Em `abrigo.py`, completa `animal(linha)`. Devolve um dicionário com o nome e a idade inteira ou lança `ValueError` com a razão, `falta a idade`, `há campos a mais` ou `dois não é uma idade`. Zero é uma idade e -1 não.
2. Em `test_abrigo.py`, junta os teus testes. Que erro revela cada um?

___

3. `ler` recolhe as mensagens. Executa e compara os números com os do ficheiro. Quais estão errados? ____________ Se guardares o `DictReader` em `leitor`, `leitor.line_num` é o número da última linha lida. Escreve um teste que falhe e corrige `ler`.

Se o cabeçalho for `nome,anos`, que erro lança `ler`? ____________ Por que não o deves apanhar linha a linha? ____________________

<details><summary>Consultar dica</summary>

Trata dos campos a mais e do campo em falta antes de chamares `int`. Como perguntas se um dicionário tem uma chave? No passo 3, procura a linha que existe no ficheiro e que o `DictReader` nunca te entrega.

<details><summary>Ver solução</summary>

Este é o resultado de cada linha da tabela.

```text
[{'nome': 'Nuvem', 'idade': None}]
[{'nome': 'Nuvem', 'idade': '2', None: ['5']}]
TypeError
```

Na segunda, alguém escreveu 2,5 anos com vírgula. Sem a verificação, a Nuvem ficava com 2 anos e ninguém reparava. Na primeira, `int(None)` dá `TypeError` e um `except ValueError` não o apanha.

```python
def animal(linha):
  """Devolve o nome e a idade de uma linha. Lança ValueError com a razão."""
  if None in linha:
    raise ValueError("há campos a mais")
  texto = linha["idade"]
  if not texto:
    raise ValueError("falta a idade")
  try:
    idade = int(texto)
  except ValueError:
    raise ValueError(f"{texto} não é uma idade")
  if idade < 0:
    raise ValueError(f"{texto} não é uma idade")
  return {"nome": linha["nome"], "idade": idade}


def ler(caminho):
  """Devolve os animais certos e as mensagens de erro."""
  certos = []
  erros = []
  with caminho.open(encoding="utf-8", newline="") as f:
    leitor = csv.DictReader(f)
    for linha in leitor:
      try:
        certos.append(animal(linha))
      except ValueError as erro:
        erros.append(f"linha {leitor.line_num}: {erro}")
  return certos, erros
```

No teste, importa também `pytest` e `animal`.

```python
def test_zero_e_uma_idade():
  assert animal({"nome": "Bolota", "idade": "0"}) == {"nome": "Bolota", "idade": 0}


def test_idades_erradas():
  for texto in ["-1", "dois"]:
    with pytest.raises(ValueError, match=f"{texto} não é uma idade"):
      animal({"nome": "Bolota", "idade": texto})


def test_campos_a_menos_e_a_mais():
  for texto in ["", None]:
    with pytest.raises(ValueError, match="falta a idade"):
      animal({"nome": "Bolota", "idade": texto})
  with pytest.raises(ValueError, match="há campos a mais"):
    animal({"nome": "Bolota", "idade": "2", None: ["5"]})


def test_linha_vazia_conta(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("nome,idade\n\nBolota,dois\n", encoding="utf-8")
  assert ler(p) == ([], ["linha 3: dois não é uma idade"])


def test_coluna_em_falta(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("nome,anos\nBolota,2\n", encoding="utf-8")
  with pytest.raises(KeyError):
    ler(p)
```

As mensagens diziam 4 e 5, mas os erros estão nas linhas 5 e 6. O `DictReader` salta as linhas vazias e o `enumerate` não as conta. O teste entregue não tem nenhuma.

Com o cabeçalho errado aparece `KeyError`. O problema é do ficheiro inteiro. Se o apanhasses em cada linha, repetias a mesma razão para todos os animais.

</details>

</details>

## 5. Entrega uma tabela sem a partir · 10 min

Em `aves.py`, `exportar` junta os campos com vírgulas e `importar` volta a lê-los. O teste de `test_aves.py` passa. `csv.DictWriter` escreve um dicionário por linha e põe as aspas necessárias. `fieldnames` dá as colunas, por ordem. `csv.writer` faz o mesmo com listas.

```python
with caminho.open("w", encoding="utf-8", newline="") as f:
  tabela = csv.DictWriter(f, fieldnames=["nome", "idade"])
  tabela.writeheader()
  tabela.writerow({"nome": "Nuvem", "idade": 2})
```

1. Descobre uma nota que parta a tabela. Escreve o teste e corrige `exportar`.
2. O módulo `csv` acaba cada linha com `\r\n`. No Windows, sem `newline=""`, o Python troca esse `\n` por outro `\r\n`. `newline="\r\n"` faz a mesma troca em qualquer computador. Usa-o em `exportar`, executa e abre `aves.csv`. O que vês? ____________ Que testes falham? ____________
3. Escreve um teste que apanhe este erro. Depois, repõe `newline=""`.
4. Na consola, quantas aves dá `[ave for ave in importar(Path("aves.csv")) if ave["rara"]]`? ____ Corrige a condição. ____________________

<details><summary>Consultar dica</summary>

Que caráter tem significado num CSV e também aparece em frases? No passo 3, `importar` é um leitor de CSV e perdoa demasiado. Lê o ficheiro com `read_text` e compara as linhas. No passo 4, vê de que tipo é o valor de `rara` depois de voltar.

<details><summary>Ver solução</summary>

Uma nota com uma vírgula fica cortada. Uma mudança de linha dentro da nota ou aspas logo no início também a estragam.

```python
def exportar(aves, caminho):
  """Grava as aves num CSV com cabeçalho."""
  with caminho.open("w", encoding="utf-8", newline="") as f:
    tabela = csv.DictWriter(f, fieldnames=["nome", "rara", "nota"])
    tabela.writeheader()
    for ave in aves:
      tabela.writerow(ave)
```

```python
def test_nota_com_virgula_e_aspas(tmp_path):
  p = tmp_path / "a.csv"
  nota = '"Olá", disse o papagaio'
  exportar([{"nome": "Papagaio", "rara": True, "nota": nota}], p)
  assert importar(p) == [{"nome": "Papagaio", "rara": "True", "nota": nota}]


def test_linhas_do_ficheiro(tmp_path):
  p = tmp_path / "a.csv"
  exportar([{"nome": "Melro", "rara": False, "nota": "Canta cedo"}], p)
  linhas = p.read_text(encoding="utf-8").splitlines()
  assert linhas == ["nome,rara,nota", "Melro,False,Canta cedo"]
```

Com `newline="\r\n"`, aparece uma linha vazia depois de cada registo. Nenhum teste de ida e volta falha, porque o `DictReader` salta as linhas vazias. Outro programa pode não as saltar. O próprio `csv.reader` devolve-as como listas vazias. Uma ida e volta só prova que as tuas duas funções se entendem. Confere também o conteúdo do ficheiro.

A lista dá as 2 aves. `rara` voltou como texto e `"False"` não é um texto vazio. Por isso, conta como verdadeiro. A condição certa é `ave["rara"] == "True"`.

</details>

</details>

## 6. Prevê o que o JSON muda · 10 min

O formato **JSON** guarda texto, números, listas e dicionários, uns dentro dos outros. `json.dumps(dados)` devolve esse texto e `json.loads(texto)` reconstrói os dados.

```python
>>> import json
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `json.dumps({"pé": True, "mão": None})` | | |
| `json.loads(json.dumps((4, 2)))` | | |
| `json.loads(json.dumps({1: "ouro"}))` | | |
| `json.dumps({"sol", "mar"})` | | |
| `json.loads("{'sol': 1}")` | | |

`json.dump(dados, f)` escreve num ficheiro aberto e `json.load(f)` lê-o. Em `dump` e `dumps`, `indent=2` muda de linha e `ensure_ascii=False` conserva os acentos.

1. Completa `guardar_json`, em `catalogo.py`, com as duas opções. Executa e abre `livros.json`.
2. `test_grava` passa sem `ensure_ascii=False`? ____ Escreve um teste que exija os acentos no ficheiro.
3. Alguém testa assim. Lê `livros.csv` com `ler_csv`, grava, volta a ler o JSON e compara com o que `ler_csv` deu. Se `ler_csv` deixar os `id` em texto, este teste falha? ____ Com que devia comparar? ____________________

<details><summary>Consultar dica</summary>

O JSON só tem um tipo de lista, as chaves são sempre texto e as aspas são sempre duplas. Para o teste dos acentos, a ida e volta não serve. Procura uma palavra no texto do ficheiro.

<details><summary>Ver solução</summary>

```text
'{"p\\u00e9": true, "m\\u00e3o": null}'
[4, 2]
{'1': 'ouro'}
TypeError
JSONDecodeError
```

`True` e `None` passam a `true` e `null` e voltam iguais. O tuplo volta como lista e a chave `1` como `'1'`. Um conjunto não tem lugar no JSON. Um texto com plicas não é JSON.

`\u00e9` é outra forma de escrever `é`. O JSON está certo, mas custa a ler.

```python
def guardar_json(registos, caminho):
  """Grava os registos em JSON."""
  with caminho.open("w", encoding="utf-8") as f:
    json.dump(registos, f, ensure_ascii=False, indent=2)
```

```python
def test_acentos_no_ficheiro(tmp_path):
  p = tmp_path / "a.json"
  guardar_json([{"id": 2, "titulo": "Lógica"}], p)
  assert "Lógica" in p.read_text(encoding="utf-8")


def test_do_csv_ao_json(tmp_path):
  origem = tmp_path / "a.csv"
  destino = tmp_path / "a.json"
  origem.write_text("id,titulo\n9,Lógica\n", encoding="utf-8")
  guardar_json(ler_csv(origem), destino)
  dados = json.loads(destino.read_text(encoding="utf-8"))
  assert dados == [{"id": 9, "titulo": "Lógica"}]
```

`test_grava` passa nos dois casos, porque `json.load` percebe as duas formas.

O teste do passo 3 passa. O texto `'9'` vai e volta igual e o erro está dos dois lados da comparação. Compara com uma lista escrita à mão, com os `id` em número, como no último teste.

</details>

</details>

## 7. Continua um jogo guardado · 10 min

`jogo.py` grava um jogo para o continuares noutro dia.

1. Executa-o. Que erro aparece? ____________ O que ficou em `jogo.json`? ____________________
2. `carregar` tem de devolver um jogo **igual** ao que `guardar` recebeu. Escreve esse teste em `test_jogo.py`, um ficheiro novo, e corrige as duas funções. `tuple(lista)` cria um tuplo.
3. Se um jogo não se puder gravar, o ficheiro anterior tem de ficar como estava. Escreve um teste que falhe e corrige `guardar`.

Se só trocasses o conjunto por uma lista, que partes do jogo voltavam diferentes?

___

<details><summary>Consultar dica</summary>

Compara cada valor do jogo com a tabela do exercício 6. Monta um dicionário novo antes de gravar e outro depois de ler. No passo 3, recorda o que `open` com `"w"` faz logo ao ficheiro. Consegues descobrir o erro antes de o abrires?

<details><summary>Ver solução</summary>

Aparece `TypeError`, por causa do conjunto. O ficheiro ficou com o início do jogo e para em `"chaves": `. O jogo antigo perdeu-se e o novo não serve.

```python
def guardar(jogo, caminho):
  """Grava o jogo em JSON. Se não conseguir, não toca no ficheiro."""
  dados = {
    "casa": jogo["casa"],
    "portas": jogo["portas"],
    "chaves": list(jogo["chaves"]),
  }
  texto = json.dumps(dados)
  caminho.write_text(texto, encoding="utf-8")


def carregar(caminho):
  """Devolve o jogo tal como foi gravado."""
  with caminho.open(encoding="utf-8") as f:
    dados = json.load(f)
  return {
    "casa": tuple(dados["casa"]),
    "portas": {int(numero): estado for numero, estado in dados["portas"].items()},
    "chaves": set(dados["chaves"]),
  }
```

```python
import pytest
from jogo import carregar, guardar


def test_ida_e_volta(tmp_path):
  p = tmp_path / "jogo.json"
  jogo = {"casa": (4, 2), "portas": {12: "aberta"}, "chaves": {"latão", "prata"}}
  guardar(jogo, p)
  assert carregar(p) == jogo


def test_erro_nao_apaga_o_anterior(tmp_path):
  p = tmp_path / "jogo.json"
  p.write_text("anterior", encoding="utf-8")
  with pytest.raises(TypeError):
    guardar({"casa": {4, 2}, "portas": {}, "chaves": set()}, p)
  assert p.read_text(encoding="utf-8") == "anterior"
```

Voltavam diferentes a casa, que passava a lista, os números das portas, que passavam a texto, e as chaves, que ficavam numa lista. Com `(4, 2)` e `[4, 2]`, o `==` dá `False`.

`dumps` faz a conversão toda na memória. Se falhar, a função acaba antes de tocar no ficheiro.

</details>

</details>

## 8. Escolhe o formato · 5 min

Num CSV, todos os registos têm os mesmos campos e cada campo é um só valor.

| Dados | CSV ou JSON | Razão |
| --- | --- | --- |
| Chuva e temperatura de cada dia do ano | | |
| Comentários de um vídeo, com respostas a respostas | | |
| Contactos, alguns com três telefones | | |

Um festival guarda em JSON cada palco com a lista dos seus concertos. Alguém passou tudo para um CSV, com uma linha por concerto. Que palcos desaparecem? ____________________

<details><summary>Consultar dica</summary>

Em cada linha da tabela, pergunta se todos os registos têm o mesmo número de valores. No festival, imagina um palco reservado para uma banda que cancelou. Quantas linhas tem no CSV?

<details><summary>Ver solução</summary>

A chuva e a temperatura cabem num CSV. Cada dia tem os mesmos dois números. Os comentários pedem JSON, porque cada resposta pode ter outras lá dentro. Os contactos também pedem JSON, com uma lista de telefones. Num CSV, podias ter uma linha por telefone e repetir o nome.

Desaparecem os palcos sem concertos. Quem só tiver a tabela não sabe que eles existem. Importa se alguém quiser saber que palcos estão livres.

</details>

</details>

## 9. Pesa o que vai para reciclar · 20 min

`recolhas.csv` tem o formato do Excel. Cada linha diz quanto pesava, cheio, um contentor que o camião da reciclagem recolheu. `contentores.txt` tem, em JSON, o material e a **tara** de cada contentor, que é o seu peso vazio. É o conteúdo que faz o formato, não a extensão. O peso líquido é o que sobra sem a tara.

```text
Linha 4: cheio não é um número
Linha 5: X9 não está na lista
Linha 6: falta o peso
Linha 7: 35 não está entre 40 e 1000
Total = 305.50 kg
```

- Os pesos podem ter vírgula decimal. Uma linha não pode ter campos a mais.
- O mesmo contentor pode ter várias linhas. Somam-se.
- Um peso vai da tara do contentor até 1000 kg, o máximo da balança.
- `resumo.csv` tem também o formato do Excel. Cada linha tem o contentor, o material e o total líquido, com duas casas decimais. Fica primeiro o mais pesado. Num empate, decide a ordem alfabética.
- `relatorio.json` é um dicionário com o `total` de todos os contentores e a lista `erros`.
- Se faltar um ficheiro ou uma coluna, ou se o JSON estiver estragado, aparece uma mensagem e o programa não grava nada. `except ValueError` também apanha o `JSONDecodeError`.

Só o programa principal usa `print`. Escolhe os nomes.

| Função e parâmetros | O que devolve, lança ou grava | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Escreve os testes antes das funções. Um confirma que o CSV de entrada não muda. Outro confere o texto de `resumo.csv` sem o módulo `csv`.

Se gravasses e lesses `resumo.csv` com vírgulas a separar os campos, um teste de ida e volta passava. Quem dava pelo erro?

___

- [ ] Experimentei, em ficheiros novos, um CSV só com cabeçalho, outro sem a coluna `quilos` e um JSON com plicas. O programa nunca terminou com um erro.

<details><summary>Consultar dica</summary>

Lê primeiro os contentores e fica com um dicionário. O código em cada linha do CSV é a chave que te leva à tara. Uma função valida **uma** linha e lança a razão. Outra percorre o ficheiro, junta o número da linha e soma os pesos por contentor. As que gravam só recebem dados já prontos.

<details><summary>Ver solução</summary>

Este é um módulo possível, em `reciclagem.py`.

```python
import csv
import json
from pathlib import Path

MAXIMO = 1000


def liquido(linha, contentores):
  """Devolve o contentor e o peso líquido. Lança ValueError com a razão."""
  if None in linha:
    raise ValueError("há campos a mais")
  codigo = linha["contentor"]
  texto = linha["quilos"]
  if codigo not in contentores:
    raise ValueError(f"{codigo} não está na lista")
  if not texto:
    raise ValueError("falta o peso")
  try:
    peso = float(texto.replace(",", "."))
  except ValueError:
    raise ValueError(f"{texto} não é um número")
  tara = contentores[codigo]["tara"]
  if not tara <= peso <= MAXIMO:
    raise ValueError(f"{texto} não está entre {tara} e {MAXIMO}")
  return codigo, peso - tara


def somar(caminho, contentores):
  """Devolve o total líquido de cada contentor e as mensagens de erro."""
  totais = {}
  erros = []
  with caminho.open(encoding="utf-8-sig", newline="") as f:
    leitor = csv.DictReader(f, delimiter=";")
    for linha in leitor:
      try:
        codigo, peso = liquido(linha, contentores)
      except ValueError as erro:
        erros.append(f"Linha {leitor.line_num}: {erro}")
      else:
        totais[codigo] = totais.get(codigo, 0) + peso
  return totais, erros


def gravar_resumo(totais, contentores, caminho):
  """Grava uma linha por contentor, do mais pesado para o mais leve."""
  codigos = sorted(totais, key=lambda codigo: (-totais[codigo], codigo))
  with caminho.open("w", encoding="utf-8-sig", newline="") as f:
    campos = ["contentor", "material", "quilos"]
    tabela = csv.DictWriter(f, fieldnames=campos, delimiter=";")
    tabela.writeheader()
    for codigo in codigos:
      material = contentores[codigo]["material"]
      quilos = f"{totais[codigo]:.2f}".replace(".", ",")
      tabela.writerow({"contentor": codigo, "material": material, "quilos": quilos})


def gravar_relatorio(totais, erros, caminho):
  """Grava o total e os erros em JSON."""
  relatorio = {"total": sum(totais.values()), "erros": erros}
  with caminho.open("w", encoding="utf-8") as f:
    json.dump(relatorio, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
  try:
    contentores = json.loads(Path("contentores.txt").read_text(encoding="utf-8"))
    totais, erros = somar(Path("recolhas.csv"), contentores)
  except OSError:
    print("Não consigo abrir um dos ficheiros")
  except KeyError as erro:
    print("Falta a coluna", erro)
  except ValueError as erro:
    print("Não consigo ler os dados,", erro)
  else:
    gravar_resumo(totais, contentores, Path("resumo.csv"))
    gravar_relatorio(totais, erros, Path("relatorio.json"))
    for erro in erros:
      print(erro)
    print(f"Total = {sum(totais.values()):.2f} kg")
```

Estes são os testes, em `test_reciclagem.py`.

```python
import json

import pytest
from reciclagem import gravar_relatorio, gravar_resumo, liquido, somar

CONTENTORES = {
  "V1": {"material": "vidro", "tara": 40},
  "V2": {"material": "vidro", "tara": 40},
  "P1": {"material": "cartão", "tara": 25.5},
}


def test_limites_do_peso():
  for texto, peso in [("40", 0), ("40,5", 0.5), ("1000", 960)]:
    assert liquido({"contentor": "V1", "quilos": texto}, CONTENTORES) == ("V1", peso)
  for texto in ["39,5", "1000,5"]:
    with pytest.raises(ValueError, match="não está entre 40 e 1000"):
      liquido({"contentor": "V1", "quilos": texto}, CONTENTORES)


def test_linhas_erradas():
  casos = [
    ("X9", "60", "X9 não está na lista"),
    ("V1", "cheio", "cheio não é um número"),
    ("V1", "", "falta o peso"),
    ("V1", None, "falta o peso"),
  ]
  for codigo, texto, razao in casos:
    with pytest.raises(ValueError, match=razao):
      liquido({"contentor": codigo, "quilos": texto}, CONTENTORES)
  with pytest.raises(ValueError, match="há campos a mais"):
    liquido({"contentor": "V1", "quilos": "60", None: ["5"]}, CONTENTORES)


def test_somar(tmp_path):
  p = tmp_path / "a.csv"
  linhas = "contentor;quilos\nV1;50,5\n\nV1;x\nV1;60\nP1;30\n"
  p.write_text(linhas, encoding="utf-8-sig")
  assert somar(p, CONTENTORES) == ({"V1": 30.5, "P1": 4.5}, ["Linha 4: x não é um número"])
  assert p.read_text(encoding="utf-8-sig") == linhas


def test_so_cabecalho(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("contentor;quilos\n", encoding="utf-8")
  assert somar(p, CONTENTORES) == ({}, [])


def test_coluna_em_falta(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("contentor;peso\nV1;60\n", encoding="utf-8")
  with pytest.raises(KeyError):
    somar(p, CONTENTORES)


def test_texto_do_resumo(tmp_path):
  p = tmp_path / "resumo.csv"
  gravar_resumo({"P1": 0.25, "V2": 4, "V1": 4}, CONTENTORES, p)
  assert p.read_text(encoding="utf-8").splitlines() == [
    "\ufeffcontentor;material;quilos",
    "V1;vidro;4,00",
    "V2;vidro;4,00",
    "P1;cartão;0,25",
  ]


def test_relatorio(tmp_path):
  p = tmp_path / "relatorio.json"
  erros = ["Linha 4: há campos a mais"]
  gravar_relatorio({"V1": 4, "P1": 0.5}, erros, p)
  texto = p.read_text(encoding="utf-8")
  assert json.loads(texto) == {"total": 4.5, "erros": erros}
  assert "há campos" in texto
```

Com vírgulas, as tuas duas funções entendiam-se e o teste passava. Quem abrisse o ficheiro no Excel em português via tudo numa só coluna. O teste que confere o texto apanhava o erro.

O dicionário dos contentores responde logo à pergunta «que tara tem o V1?». Com uma lista, tinhas de a percorrer em cada linha do CSV.

O programa lê e valida tudo antes de abrir os dois ficheiros de saída. Se a leitura falhar, os relatórios de ontem continuam lá.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Repara um ficheiro escrito à mão · 10 min

`tema.txt` devia ter JSON com as definições de um editor, mas alguém o escreveu à mão e errou três vezes.

Em `definicoes.py`, escreve `carregar(caminho)`. Devolve as definições. Se o ficheiro não existir, devolve `{"cor": "azul", "letra": 12}`. Se tiver um erro, lança `ValueError` com o número da linha, como `linha 7`. Um `json.JSONDecodeError` guarda esse número em `erro.lineno`.

Num programa principal, usa `carregar` para reparar `tema.txt`, um erro de cada vez.

| Linha indicada | O que corrigiste |
| --- | --- |
| | |
| | |
| | |

Por que não devolves também os valores iniciais quando o ficheiro tem um erro?

___

<details><summary>Consultar dica</summary>

São dois `except` diferentes, um para o ficheiro em falta e outro para `json.JSONDecodeError`. Ao reparar, procura também na linha anterior à indicada. O Python só repara numa vírgula em falta quando encontra o que vem a seguir.

<details><summary>Ver solução</summary>

```python
import json
from pathlib import Path


def carregar(caminho):
  """Devolve as definições, ou as iniciais se o ficheiro não existir."""
  try:
    return json.loads(caminho.read_text(encoding="utf-8"))
  except FileNotFoundError:
    return {"cor": "azul", "letra": 12}
  except json.JSONDecodeError as erro:
    raise ValueError(f"linha {erro.lineno}")


if __name__ == "__main__":
  print(carregar(Path("tema.txt")))
```

```python
import pytest
from definicoes import carregar


def test_definicoes_certas(tmp_path):
  p = tmp_path / "tema.txt"
  p.write_text('{"cor": "âmbar"}', encoding="utf-8")
  assert carregar(p) == {"cor": "âmbar"}


def test_sem_ficheiro(tmp_path):
  assert carregar(tmp_path / "tema.txt") == {"cor": "azul", "letra": 12}


def test_linha_do_erro(tmp_path):
  p = tmp_path / "tema.txt"
  p.write_text('{\n  "cor": verde\n}', encoding="utf-8")
  with pytest.raises(ValueError, match="linha 2"):
    carregar(p)
```

A linha 2 tem plicas em vez de aspas. Depois, o Python indica a linha 4, mas a vírgula falta no fim da linha 3. Por fim, indica outra vez a linha 4, porque em JSON se escreve `true`, com minúscula.

Se devolvesses os valores iniciais, quem escreveu o ficheiro não sabia que tinha um erro. E se o programa gravasse as definições ao sair, apagava as que lá estavam.

</details>

</details>

### B. Leva um festival ao Excel e de volta · 15 min

O programa de um festival está em JSON e queres abri-lo no Excel.

```text
[
  {"palco": "Rio", "concertos": [
    {"banda": "Maré", "hora": 21},
    {"banda": "Cinza", "hora": 23}]},
  {"palco": "Pinhal", "concertos": []}
]
```

Em `festival.py`, escreve duas funções.

- `tabela(festival)` recebe os dados já lidos e devolve uma lista com um dicionário por concerto, com `palco`, `banda` e `hora`. Não altera `festival`.
- `agrupar(linhas)` faz o contrário. Recebe as linhas que vieram de um CSV e devolve os palcos, cada um com os seus concertos. Os palcos e os concertos ficam pela ordem em que aparecem.

`agrupar(tabela(f)) == f` é verdade no exemplo sem o palco `Pinhal`. Inventa dois festivais em que seja falso, por razões diferentes.

___

<details><summary>Consultar dica</summary>

Em `tabela`, precisas de dois ciclos, um dentro do outro. Cria um dicionário novo para cada linha, em vez de juntares o palco ao concerto que recebeste. Em `agrupar`, agrupa como na ficha 11, com o nome do palco como chave. De que tipo é a hora quando vem de um CSV?

<details><summary>Ver solução</summary>

```python
def tabela(festival):
  """Devolve um dicionário por concerto, com o nome do palco repetido."""
  linhas = []
  for palco in festival:
    for concerto in palco["concertos"]:
      linhas.append({
        "palco": palco["palco"],
        "banda": concerto["banda"],
        "hora": concerto["hora"],
      })
  return linhas
```

```python
def agrupar(linhas):
  """Devolve os palcos, cada um com a lista dos seus concertos."""
  palcos = {}
  for linha in linhas:
    nome = linha["palco"]
    if nome not in palcos:
      palcos[nome] = []
    palcos[nome].append({"banda": linha["banda"], "hora": int(linha["hora"])})
  return [{"palco": nome, "concertos": palcos[nome]} for nome in palcos]
```

Estes são os testes, em `test_festival.py`.

```python
from festival import agrupar, tabela


def exemplo():
  concertos = [{"banda": "Maré", "hora": 21}, {"banda": "Cinza", "hora": 23}]
  return [{"palco": "Rio", "concertos": concertos}, {"palco": "Pinhal", "concertos": []}]


def test_uma_linha_por_concerto():
  assert tabela(exemplo()) == [
    {"palco": "Rio", "banda": "Maré", "hora": 21},
    {"palco": "Rio", "banda": "Cinza", "hora": 23},
  ]


def test_nao_altera():
  festival = exemplo()
  tabela(festival)
  assert festival == exemplo()


def test_agrupar_linhas_de_um_csv():
  linhas = [
    {"palco": "Rio", "banda": "Maré", "hora": "21"},
    {"palco": "Mata", "banda": "Eco", "hora": "22"},
    {"palco": "Rio", "banda": "Cinza", "hora": "23"},
  ]
  rio = [{"banda": "Maré", "hora": 21}, {"banda": "Cinza", "hora": 23}]
  assert agrupar(linhas) == [
    {"palco": "Rio", "concertos": rio},
    {"palco": "Mata", "concertos": [{"banda": "Eco", "hora": 22}]},
  ]


def test_ida_e_volta():
  festival = exemplo()[:1]
  assert agrupar(tabela(festival)) == festival
```

Com `concerto["palco"] = ...`, `tabela` alterava os dicionários do festival.

A igualdade falha com um palco sem concertos, que desaparece, e com dois palcos do mesmo nome, que se juntam num só. O teste com a hora em texto é preciso. A ida e volta não passa por um ficheiro e a hora nunca deixa de ser um número.

</details>

</details>

### C. Compara duas versões de um catálogo · 15 min

Alguém te devolveu o catálogo com alterações. Em `versoes.py`, escreve `comparar(antes, depois)`. Recebe duas listas como as de `ler_csv` e devolve um dicionário com três partes.

- `novos` e `retirados` têm os `id` dos livros que entraram e dos que saíram.
- `alterados` diz, para cada livro que mudou de título, qual era e qual é.

Tudo fica por ordem do `id`. Escolhe a estrutura de `alterados` de modo que o resultado volte **igual** depois de `guardar_json` e `json.load`. Testa isso também.

Que estrutura natural não resiste à ida e volta?

___

<details><summary>Consultar dica</summary>

Transforma cada lista num dicionário do `id` para o título. As chaves dos dois dicionários formam conjuntos e as operações da ficha 12 fazem o resto. Para `alterados`, recorda o que o JSON faz às chaves que são números.

<details><summary>Ver solução</summary>

```python
def titulos(registos):
  """Devolve um dicionário do id para o título."""
  return {registo["id"]: registo["titulo"] for registo in registos}


def comparar(antes, depois):
  """Devolve os livros que entraram, saíram ou mudaram de título."""
  velhos = titulos(antes)
  atuais = titulos(depois)
  alterados = []
  for numero in sorted(set(velhos) & set(atuais)):
    if velhos[numero] != atuais[numero]:
      alterados.append({"id": numero, "antes": velhos[numero], "depois": atuais[numero]})
  return {
    "novos": sorted(set(atuais) - set(velhos)),
    "retirados": sorted(set(velhos) - set(atuais)),
    "alterados": alterados,
  }
```

```python
import json

from catalogo import guardar_json
from versoes import comparar


def livros(pares):
  """Transforma pares (id, título) numa lista de registos."""
  return [{"id": numero, "titulo": titulo} for numero, titulo in pares]


def test_comparar():
  antes = livros([(48, "Redes"), (40, "Mapas"), (9, "Jogos"), (3, "Sons"), (17, "Cor")])
  depois = livros([(40, "Mapas 2"), (9, "Jogos 2"), (3, "Sons"), (65, "Luz"), (2, "Som")])
  assert comparar(antes, depois) == {
    "novos": [2, 65],
    "retirados": [17, 48],
    "alterados": [
      {"id": 9, "antes": "Jogos", "depois": "Jogos 2"},
      {"id": 40, "antes": "Mapas", "depois": "Mapas 2"},
    ],
  }


def test_ida_e_volta(tmp_path):
  p = tmp_path / "a.json"
  resultado = comparar(livros([(9, "Jogos")]), livros([(9, "Jogos 2")]))
  guardar_json(resultado, p)
  assert json.loads(p.read_text(encoding="utf-8")) == resultado


def test_sem_diferencas():
  iguais = livros([(1, "Redes")])
  assert comparar(iguais, iguais) == {"novos": [], "retirados": [], "alterados": []}
```

Um dicionário com o `id` como chave, como `{9: ["Jogos", "Jogos 2"]}`, volta com a chave `'9'`. Uma lista de dicionários guarda o `id` como valor e ele continua a ser um número. Um tuplo com os dois títulos também não servia, porque voltava como lista.

</details>

</details>
