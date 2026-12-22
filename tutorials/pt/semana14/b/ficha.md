# 28 · Projeto final — Testes de regressão, revisão e demonstração

*Semana 14 · Aula B · 90 min*

**Projeto · 4 de 4.** O motor de pesquisa está quase pronto. Hoje recebes uma queixa vaga, código sem explicação e três propostas de mudança. Decides com provas, fechas o programa e mostra-lo a alguém.

Clica em **Começar**. Trabalhas em `semana14/b`, que traz prontos os módulos das fichas 25 a 27. Só voltas ao projeto, em `semana13/a`, no exercício 8. Podes fazer esta ficha mesmo que não tenhas acabado as anteriores. Se não conseguires avançar, copia a solução e continua.

## 1. Transforma uma queixa num teste · 10 min

`pesquisar_lote`, em `main.py`, responde a uma lista de consultas e guarda as respostas que já calculou. Uma pessoa queixa-se. «Às vezes perde títulos. Ontem estava bem e hoje só juntei consultas à lista.»

1. **Reproduz.** Executa `main.py` e compara com `procurar(titulos, consulta)`, de `referencia.py`. Que consulta perde títulos? ____________
2. **Reduz.** Retira consultas da lista enquanto a falha continuar. Quais sobram? ____________________
3. **Explica.** Que linha as confunde, e porquê? ______________________________
4. **Prova.** Em `test_main.py`, escreve um teste de regressão com essas consultas e títulos inventados. O nome diz o que protege. Vê-o falhar por causa da resposta trocada.
5. **Corrige** a causa, sem retirar o dicionário, e repete todos os testes.

Um colega fez outra correção. Se a resposta guardada estiver vazia, pesquisa de novo. O teu teste passa. Que lote mostra que a causa continua lá? ____________________ Junta-o ao teste.

**Para avançar:** as oito respostas são iguais às de `procurar`.

<details><summary>Consultar dica</summary>

Pesquisa na consola só a consulta que falha, com `pesquisar_lote(indice, [...])`. Depois, experimenta metade da lista de cada vez, sempre com ela no fim. Quando tiveres só duas, calcula em papel a `chave` de cada uma. Para o colega, o que acontece se a primeira resposta não estiver vazia?

<details><summary>Ver solução</summary>

`como` dá `[]` e devia dar `[14]`. Sozinha, dá a resposta certa. Bastam `com o` e `como`, por esta ordem.

`sorted` dá `["com", "o"]` e `["como"]`. `"".join` transforma as duas listas em `como`. A segunda consulta recebe a resposta da primeira, que está vazia. Cada passo parece certo e só a sequência falha.

```python
    chave = " ".join(sorted(palavras(consulta)))
```

Uma palavra nunca tem espaços. Com um espaço entre elas, listas diferentes dão sempre chaves diferentes.

```python
def test_com_o_e_como_nao_partilham_a_resposta():
  indice = construir(["Como nasce um rio", "Sol"])
  assert pesquisar_lote(indice, ["com o", "como"]) == [[], [1]]
  assert pesquisar_lote(indice, ["como", "com o"]) == [[1], []]
```

A correção do colega trata o sintoma, que é uma resposta vazia. Com `["como", "com o"]`, a resposta guardada é `[1]` e `com o` recebe um título que não tem as duas palavras. Desta vez, a pesquisa não perde títulos, inventa-os.

Também podias retirar o dicionário e pesquisar sempre. Com oito consultas, ninguém notava a diferença. O teste serve para as duas versões, porque só depende do contrato. Se alguém voltar a guardar respostas, continua a proteger-te.

</details>

</details>

## 2. Lê código que ninguém explicou · 10 min

`util.py` tem uma função sem docstring e com nomes que não ajudam. Descobre o que faz antes de lhe mexeres. Executa-o e experimenta na consola.

| Chamada | Resultado |
| --- | --- |
| `proc(indice, "jogos dados python")` | |
| `proc(indice, "jogos dados python", 1)` | |
| | |
| | |

1. Usa as duas linhas livres para esclarecer dúvidas tuas. O que guarda `r`? ____________________
2. Escreve o contrato numa frase, sem falar do código.

___

3. Procura uma consulta com uma resposta que o contrato não explique. ____________________ É um erro?
4. Testa `proc` em `test_util.py`, um ficheiro novo. Fixa o que não deve mudar e o caso que decidiste.
5. Reescreve-a como `com_algumas(indice: Indice, consulta: str, minimo: int = 2) -> list[int]`, com docstring e nomes claros. Muda o nome também nos testes.

Juntavas esta função ao projeto? Porquê?

___

**Para avançar:** quem ler só a docstring consegue prever as linhas da tabela.

<details><summary>Consultar dica</summary>

Segue `r` em papel com uma consulta de duas palavras. Que chaves tem e o que conta cada valor? Vai a `titulos.txt` ver o que têm em comum os títulos que aparecem. Para o caso estranho, recorda as consultas difíceis da ficha 25. Quantas palavras diferentes tem cada uma?

<details><summary>Ver solução</summary>

A primeira chamada dá `[31]`. A segunda dá `[1, 2, 3, 4, 8, 9, 12, 22, 27, 30, 31, 32]`. `r` guarda, para cada título, quantas palavras da consulta tem.

O contrato é «devolve, por ordem, os números dos títulos com pelo menos `z` palavras da consulta». É menos exigente do que `pesquisar`, que pede todas.

`proc(indice, "python")` dá `[]`, porque uma só palavra nunca chega a duas. É estranho, mas o contrato explica-o. `proc(indice, "python python")` dá `[1, 2, 9, 27, 31]`. A mesma palavra contou duas vezes. O contrato não o diz e `pesquisar` ignora as repetições. Decidimos que é um erro e que só contam palavras diferentes.

```python
# 2. Pesquisa títulos com algumas das palavras.
from indice import Indice
from texto import palavras


def com_algumas(indice: Indice, consulta: str, minimo: int = 2) -> list[int]:
  """Devolve, por ordem, os títulos com pelo menos minimo palavras da consulta.

  Uma palavra repetida conta uma vez. Um título sem nenhuma nunca aparece.
  """
  quantas = {}
  for palavra in set(palavras(consulta)):
    for numero in indice.linhas(palavra):
      quantas[numero] = quantas.get(numero, 0) + 1
  return sorted(numero for numero in quantas if quantas[numero] >= minimo)
```

```python
from catalogo import construir
from util import com_algumas

TITULOS = ["Sol e mar", "Lua", "Mar, lua e rio", "Rio"]


def test_pelo_menos_duas():
  indice = construir(TITULOS)
  assert com_algumas(indice, "SOL mar rio") == [1, 3]
  assert com_algumas(indice, "sol") == []


def test_outro_minimo():
  indice = construir(TITULOS)
  assert com_algumas(indice, "rio lua", 1) == [2, 3, 4]
  assert com_algumas(indice, "mar lua rio", 3) == [3]
  assert com_algumas(indice, "neve", 0) == []


def test_ordem_dos_numeros():
  indice = Indice()
  for numero in [28, 4, 14, 7]:
    indice.adicionar(numero, "Chuva e sol")
  assert com_algumas(indice, "sol chuva") == [4, 7, 14, 28]


def test_palavra_repetida_conta_uma_vez():
  assert com_algumas(construir(TITULOS), "sol sol") == []
```

Junta `from indice import Indice` aos testes. O último falha com `proc` e os outros passam. Assim sabes que só mudaste o que decidiste mudar.

Não a juntávamos ao projeto. Está certa, mas ninguém a pediu e nenhum módulo a chama. Código sem uso também tem de ser lido, testado e corrigido. Podia servir para responder quando nenhum título tem todas as palavras. Nesse caso, escreve primeiro esse pedido.

</details>

</details>

## 3. Estraga para avaliar os testes · 10 min

Os testes de `test_motor.py` passam. Que enganos deixam escapar? Faz um estrago de cada vez, clica em `test_motor.py`, usa **Ctrl+T** e desfaz.

| Ficheiro | Troca | Por | Testes que falham |
| --- | --- | --- | --- |
| `catalogo.py` | `start=1` | `start=0` | |
| `texto.py` | `c.isalnum()` | `c.isalpha()` | |
| `indice.py` | `sorted(resultado)` | `list(resultado)` | |
| `indice.py` | `pedidas[1:]` | `pedidas` | |
| `main.py` | `guardadas[chave][:]` | `guardadas[chave]` | |

1. Que estrago nunca muda uma resposta? ____________________ Porquê?

___

2. Escreve um teste para cada um dos outros que passaram. Falha com o estrago e passa sem ele.

Um colega diz que a bateria é boa porque tem cinco testes e passam todos. O que lhe respondes?

___

**Para avançar:** desfizeste tudo e todos os testes passam.

<details><summary>Consultar dica</summary>

Que caracteres aceita `isalnum` e `isalpha` recusa? Que números escolheste na ficha 27 para um conjunto sair desordenado? Para `main.py`, pede a mesma consulta duas vezes e altera uma das respostas. Para a primeira pergunta, o que dá um conjunto cruzado consigo próprio?

<details><summary>Ver solução</summary>

Só o primeiro estrago é apanhado, por `test_uma_palavra`, `test_todas_as_palavras` e `test_lote`. Os outros quatro passam.

`pedidas` em vez de `pedidas[1:]` nunca muda uma resposta. Cruza outra vez os títulos da primeira palavra consigo próprios e nenhum sai. Só dá mais trabalho. Nenhum teste de respostas o pode apanhar.

```python
from indice import Indice


def test_algarismos_sao_palavras():
  assert palavras("100 dias") == ["100", "dias"]


def test_numeros_altos_por_ordem():
  indice = Indice()
  for numero in [28, 4, 14, 7]:
    indice.adicionar(numero, "Chuva")
  assert indice.pesquisar("chuva") == [4, 7, 14, 28]


def test_respostas_do_lote_sao_independentes():
  respostas = pesquisar_lote(construir(TITULOS), ["sol", "SOL"])
  respostas[0].clear()
  assert respostas == [[], [1, 4]]
```

Com números de 1 a 4, `list` dá o conjunto já por ordem e o engano não se vê. Sem `[:]`, as duas respostas são a mesma lista. Quem retirar um título de uma perde-o na outra, e a queixa do exercício 1 volta por outro caminho.

O número de testes não diz nada. Conta os enganos que eles apanham. Um teste que nunca viste falhar ainda não provou que serve.

</details>

</details>

## 4. Aceita ou rejeita três mudanças · 10 min

Três colegas querem mudar o motor. Há pelo menos uma mudança certa e uma errada.

**A.** Em `linhas`, de `indice.py`. «Sem a cópia é mais rápido. E `pesquisar` já devolve uma lista nova.»

```python
# Antes
    return self._dados.get(partes[0], set()).copy()
# Depois
    return self._dados.get(partes[0], set())
```

**B.** Em `construir`, de `catalogo.py`. «Uma linha vazia não tem palavras. Não precisa de ir ao índice.»

```python
# Antes
    indice.adicionar(numero, titulo)
# Depois
    if titulo:
      indice.adicionar(numero, titulo)
```

**C.** Em `pesquisar`, de `indice.py`. «Fica mais curto e já trata a consulta vazia.»

```python
# Antes
    pedidas = palavras(consulta)
    if not pedidas:
      return []
    resultado = self.linhas(pedidas[0])
    for palavra in pedidas[1:]:
      resultado &= self.linhas(palavra)
    return sorted(resultado)
# Depois
    resultado = set()
    for palavra in palavras(consulta):
      if resultado:
        resultado &= self.linhas(palavra)
      else:
        resultado = self.linhas(palavra)
    return sorted(resultado)
```

Decide só a ler. Depois aplica uma de cada vez. Os cinco testes entregues em `test_motor.py` passam com as três.

| Mudança | Aceitas? | Caso que o prova |
| --- | --- | --- |
| A | | |
| B | | |
| C | | |

Por cada mudança rejeitada, junta a `test_motor.py` um teste que falhe com ela e desfá-la.

**Para avançar:** todos os testes passam sem as mudanças rejeitadas.

<details><summary>Consultar dica</summary>

Em A, procura em `indice.py` quem usa o que `linhas` devolve e se o altera. Em B, que números recebem os títulos depois de uma linha vazia? Em C, um conjunto vazio conta como falso. Quando fica `resultado` vazio, sem ser no início?

<details><summary>Ver solução</summary>

**A está errada.** `pesquisar` faz `resultado &= …` sobre o que `linhas` lhe dá. Sem a cópia, esse é o conjunto do próprio índice. Depois de `python algoritmos`, a palavra `python` fica só com o título 2 e a pesquisa seguinte perde os outros quatro. É o erro da ficha 12. Voltou sem ninguém mexer na linha do `&=`.

**B está certa.** `enumerate` conta todas as linhas, mesmo as que o `if` salta. Os números não mudam. `adicionar` com um título vazio já não fazia nada, porque `palavras("")` é `[]`. Confirma que `construir(titulos).dados` fica igual. Aceita-a ou responde que não vale mais uma linha. As duas decisões são boas. «Está errada» não é.

**C está errada.** Quando o cruzamento fica vazio, `if resultado` dá falso e a palavra seguinte recomeça a pesquisa. `redes python` devia dar `[]` e dá os cinco títulos com `python`. `python redes` continua certa, porque depois da palavra ausente não vem mais nenhuma.

```python
def test_uma_pesquisa_nao_estraga_a_seguinte():
  indice = construir(TITULOS)
  assert indice.pesquisar("mar lua") == [4]
  assert indice.pesquisar("mar") == [1, 3, 4]


def test_palavra_ausente_em_qualquer_lugar():
  indice = construir(TITULOS)
  for consulta in ["rio mar", "mar rio", "inverno lua sol"]:
    assert indice.pesquisar(consulta) == []
```

Os testes entregues só têm `mar rio`, com a palavra ausente no fim. E cada um cria o seu índice e não volta a pesquisar uma palavra estragada.

Ao rever, lê também o código que não aparece na proposta. Em A, a linha que falha está noutro método.

</details>

</details>

## 5. Calcula quando o índice compensa · 10 min

`custo.py` mede três tempos, no catálogo e num outro 30 vezes maior. Falta a conta.

Escreve lá `consultas_que_pagam(construcao: float, percorrer: float, consultar: float) -> int`. Devolve o menor número de consultas em que construir o índice uma vez e consultá-lo demora **menos** do que percorrer os títulos em todas elas. Os tempos têm a mesma unidade. Se consultar não for mais rápido do que percorrer, dá `ValueError`.

| `construcao` | `percorrer` | `consultar` | À mão |
| --- | --- | --- | --- |
| 100 | 12 | 2 | |
| 95 | 12 | 2 | |
| 5 | 3 | 3 | |

1. Testa a tabela em `test_custo.py`, um ficheiro novo.
2. No programa, mostra também o resultado para cada catálogo e executa.

| Linhas | Construir | Percorrer | Consultar | Compensa a partir de |
| --- | --- | --- | --- | --- |
| 34 | | | | |
| 1020 | | | | |

Um catálogo maior precisa de mais consultas para compensar? O que muda? ____________________

Descreve um programa em que não construías o índice.

___

**Para avançar:** os testes passam e tens um número teu para defender no exercício 8.

<details><summary>Consultar dica</summary>

Quanto poupa cada consulta? Quantas dessas poupanças cabem no preço da construção? Na primeira linha da tabela, o que acontece quando a poupança iguala exatamente o preço? Recorda quando compensava ordenar, na ficha 16.

<details><summary>Ver solução</summary>

Cada consulta poupa 10. Com 100, dez consultas empatam e só a 11.ª ganha. Com 95, bastam 10. Na terceira linha não há poupança e o índice nunca compensa.

```python
def consultas_que_pagam(construcao: float, percorrer: float, consultar: float) -> int:
  """Devolve a partir de quantas consultas compensa construir o índice.

  Se consultar não for mais rápido do que percorrer, dá ValueError.
  """
  poupanca = percorrer - consultar
  if poupanca <= 0:
    raise ValueError("o índice nunca compensa")
  return int(construcao // poupanca) + 1
```

No fim do ciclo do programa, junta estas linhas.

```python
    quantas = consultas_que_pagam(construcao, percorrer, consultar)
    print(f"  compensa a partir de {quantas} consultas")
```

```python
import pytest
from custo import consultas_que_pagam


def test_contas_a_mao():
  assert consultas_que_pagam(100, 12, 2) == 11
  assert consultas_que_pagam(95, 12, 2) == 10
  assert consultas_que_pagam(3, 12, 2) == 1
  assert consultas_que_pagam(5, 2, 1) == 6


def test_nunca_compensa():
  for percorrer, consultar in [(3, 3), (2, 3)]:
    with pytest.raises(ValueError):
      consultas_que_pagam(5, percorrer, consultar)
```

Os tempos dependem do computador. No nosso, com 34 linhas, construir demorou 0,04 ms, percorrer 0,04 ms e consultar 0,002 ms. Compensou à segunda consulta nos dois catálogos. Construir e percorrer passam ambos por todas as palavras, por isso crescem juntos. O que muda é a poupança em cada consulta, perto de 30 vezes maior no segundo catálogo.

Um programa que faz uma só pesquisa e termina não precisa do índice. Um catálogo que muda antes de cada pesquisa também não ganha nada em ter de o refazer. A consola faz muitas pesquisas sobre os mesmos títulos, e aí compensa. O índice também ocupa memória, que esta conta não mede.

</details>

</details>

## 6. Junta as peças · 10 min

`main.py` só mostra o lote. Escreve nele `correr(caminho: Path, pasta: Path, ler=input, escrever=print, abrir=ler_titulos) -> None`, que faz isto por esta ordem.

- Lê os títulos com `abrir(caminho)`, uma só vez.
- Escreve uma linha por cada consulta de `CONSULTAS`, como `python algoritmos: [2]`.
- Grava em `pasta` os ficheiros `contagens.json`, `onde.json` e `palavras.png`, com as funções de `analise.py`. Fecha a figura.
- Abre a consola, que mostra títulos, até uma linha vazia.

O programa principal fica só com `correr(Path("titulos.txt"), Path("."))`. `Path(".")` é a pasta de trabalho.

1. Em `test_main.py`, escreve um teste de integração com `tmp_path`, títulos teus e sem teclado. Confirma as leituras, o ecrã e os três ficheiros.
2. Executa e pesquisa `python`.

Os módulos já tinham os seus testes. Que enganos só este apanha?

___

**Para avançar:** a consola mostra os títulos e não só os números.

<details><summary>Consultar dica</summary>

Que função da ficha 26 abre a consola quando já tens o índice e os títulos? No teste, `abrir` pode ser uma função tua que toma nota do caminho e devolve uma lista. O que há em `ecra` depois das linhas do lote? E como sabes que um ficheiro foi gravado na pasta certa?

<details><summary>Ver solução</summary>

Este é `main.py` completo.

```python
# O programa principal do projeto.
from pathlib import Path

import matplotlib.pyplot as plt

from analise import contagens, grafico, guardar, onde
from catalogo import construir, ler_titulos
from consola import executar
from indice import Indice
from texto import palavras

CONSULTAS = [
  "passo a passo", "com o", "python algoritmos", "python",
  "redes python", "como", "chuva guarda", "guarda-chuva",
]


def pesquisar_lote(indice: Indice, consultas: list[str]) -> list[list[int]]:
  """Devolve uma lista de resultados por consulta, pela mesma ordem.

  Duas consultas com as mesmas palavras só são pesquisadas uma vez.
  """
  guardadas = {}
  respostas = []
  for consulta in consultas:
    chave = " ".join(sorted(palavras(consulta)))
    if chave not in guardadas:
      guardadas[chave] = indice.pesquisar(consulta)
    respostas.append(guardadas[chave][:])
  return respostas


def correr(
  caminho: Path, pasta: Path, ler=input, escrever=print, abrir=ler_titulos
) -> None:
  """Lê o catálogo uma vez, mostra o lote, grava a análise e abre a consola."""
  titulos = abrir(caminho)
  indice = construir(titulos)
  for consulta, numeros in zip(CONSULTAS, pesquisar_lote(indice, CONSULTAS)):
    escrever(f"{consulta}: {numeros}")
  dados = contagens(indice)
  guardar(dados, pasta / "contagens.json")
  guardar(onde(indice), pasta / "onde.json")
  figura = grafico(dados)
  figura.savefig(pasta / "palavras.png")
  plt.close(figura)
  executar(indice, titulos, ler, escrever)


if __name__ == "__main__":
  correr(Path("titulos.txt"), Path("."))
```

Junta este teste a `test_main.py`.

```python
import json
from pathlib import Path

from main import CONSULTAS, correr


def test_programa_completo(tmp_path):
  lidos = []

  def abrir(caminho):
    lidos.append(caminho)
    return ["Sol", "", "Como guardar o sol"]

  teclas = ["guardar", ""]
  ecra = []
  correr(Path("x.txt"), tmp_path, lambda pergunta: teclas.pop(0), ecra.append, abrir)
  assert lidos == [Path("x.txt")]
  assert len(ecra) == len(CONSULTAS) + 1
  assert "como: [3]" in ecra
  assert "python: []" in ecra
  assert ecra[-1] == "1 título\n3. Como guardar o sol"
  texto = (tmp_path / "contagens.json").read_text(encoding="utf-8")
  assert json.loads(texto) == {"sol": 2, "como": 1, "guardar": 1, "o": 1}
  texto = (tmp_path / "onde.json").read_text(encoding="utf-8")
  assert json.loads(texto)["sol"] == [1, 3]
  assert (tmp_path / "palavras.png").exists()
```

O teste apanha enganos nas ligações. `executar(indice)`, sem os títulos, só mostra números. Trocar os dois ficheiros JSON, ler o catálogo duas vezes ou gravar fora de `pasta` também passava em todos os testes dos módulos.

`correr` recebe a pasta. Assim, o teste não toca nos teus ficheiros.

</details>

</details>

## 7. Compara com as respostas de ontem · 15 min

Alguém muda uma linha do motor. Que respostas mudaram? Em `regressao.py`, um ficheiro novo, escreve duas funções.

- `diferencas(antes: dict[str, list[int]], agora: dict[str, list[int]]) -> list[str]` recebe as respostas de cada consulta em dois momentos. Devolve uma linha por cada consulta que perdeu ou ganhou títulos, pela ordem de `sorted`, como `python: perdeu [9, 27], ganhou []`. Os números ficam por ordem crescente. Uma consulta que falte num dos lados conta como se lá tivesse uma lista vazia.
- `verificar(indice: Indice, consultas: list[str], destino: Path) -> list[str]` responde às consultas com `pesquisar_lote`. Se `destino` não existir, grava as respostas em JSON e devolve `[]`. Se existir, devolve as diferenças e não altera o ficheiro.

O programa principal usa `titulos.txt`, `CONSULTAS` e `respostas.json`. Mostra as diferenças, uma por linha, ou `Nada mudou`.

Planeia os testes, em `test_regressao.py`.

| Caso de teste | Erro que revela |
| --- | --- |
| | |
| | |
| | |

Executa uma vez com o motor certo. Depois faz cada mudança, executa e desfaz.

| Mudança | O que aparece |
| --- | --- |
| A, do exercício 4 | |
| C, do exercício 4 | |
| `isalpha`, do exercício 3 | |

Por que não aparece a última? `Nada mudou` prova que as respostas estão certas?

___

- [ ] Desfiz tudo e aparece `Nada mudou`.

<details><summary>Consultar dica</summary>

Que operação da ficha 12 dá os títulos que estavam antes e já não estão? Se percorreres só as chaves de `antes`, que consultas não vês? Em `verificar`, guarda as respostas num dicionário, com a consulta como chave. No teste, chama-a duas vezes depois de mudares o índice. A segunda chamada ainda tem de avisar.

<details><summary>Ver solução</summary>

```python
# 7. Compara as respostas de hoje com as que ficaram gravadas.
import json
from pathlib import Path

from analise import guardar
from catalogo import construir, ler_titulos
from indice import Indice
from main import CONSULTAS, pesquisar_lote


def diferencas(antes: dict[str, list[int]], agora: dict[str, list[int]]) -> list[str]:
  """Devolve uma linha por cada consulta que perdeu ou ganhou títulos."""
  linhas = []
  for consulta in sorted(set(antes) | set(agora)):
    velhos = set(antes.get(consulta, []))
    novos = set(agora.get(consulta, []))
    if velhos != novos:
      perdeu = sorted(velhos - novos)
      ganhou = sorted(novos - velhos)
      linhas.append(f"{consulta}: perdeu {perdeu}, ganhou {ganhou}")
  return linhas


def verificar(indice: Indice, consultas: list[str], destino: Path) -> list[str]:
  """Compara as respostas com as gravadas. Na primeira vez, só as grava."""
  agora = {}
  for consulta, numeros in zip(consultas, pesquisar_lote(indice, consultas)):
    agora[consulta] = numeros
  if not destino.exists():
    guardar(agora, destino)
    return []
  antes = json.loads(destino.read_text(encoding="utf-8"))
  return diferencas(antes, agora)


if __name__ == "__main__":
  indice = construir(ler_titulos(Path("titulos.txt")))
  linhas = verificar(indice, CONSULTAS, Path("respostas.json"))
  if not linhas:
    linhas = ["Nada mudou"]
  for linha in linhas:
    print(linha)
```

```python
import json

from catalogo import construir
from regressao import diferencas, verificar


def test_perdeu_e_ganhou():
  antes = {"sol": [1, 9, 28], "mar": [2], "lua": [3]}
  agora = {"sol": [1, 4, 40], "mar": [2], "lua": []}
  assert diferencas(antes, agora) == [
    "lua: perdeu [3], ganhou []",
    "sol: perdeu [9, 28], ganhou [4, 40]",
  ]
  assert diferencas(agora, agora) == []


def test_consulta_so_num_dos_lados():
  assert diferencas({"sol": [1]}, {"rio": [2]}) == [
    "rio: perdeu [], ganhou [2]",
    "sol: perdeu [1], ganhou []",
  ]
  assert diferencas({"sol": []}, {"rio": []}) == []


def test_a_primeira_vez_grava(tmp_path):
  p = tmp_path / "r.json"
  assert verificar(construir(["Árvore", "Sol"]), ["sol", "neve"], p) == []
  assert json.loads(p.read_text(encoding="utf-8")) == {"sol": [2], "neve": []}


def test_avisa_sempre_e_nao_altera_o_ficheiro(tmp_path):
  p = tmp_path / "r.json"
  verificar(construir(["Sol", "Sol e mar"]), ["sol", "mar"], p)
  texto = p.read_text(encoding="utf-8")
  novo = construir(["Sol", "Mar", "Sol"])
  for vez in range(2):
    assert verificar(novo, ["sol", "mar"], p) == ["sol: perdeu [2], ganhou [3]"]
  assert p.read_text(encoding="utf-8") == texto


def test_ordem_dos_numeros():
  antes = {"chuva": [4, 7, 14, 28]}
  assert diferencas(antes, {}) == ["chuva: perdeu [4, 7, 14, 28], ganhou []"]
  assert diferencas({}, antes) == ["chuva: perdeu [], ganhou [4, 7, 14, 28]"]
```

Com A aparece `python: perdeu [1, 9, 27, 31], ganhou []`. Com C aparece `redes python: perdeu [], ganhou [1, 2, 9, 27, 31]`.

Com `isalpha`, aparece `Nada mudou`. Nenhuma consulta da lista tem algarismos. A comparação só vê as perguntas que lhe fizeres. Juntar `100` a `CONSULTAS` mostra a mudança, mas primeiro apaga `respostas.json` e grava-o de novo com o motor certo.

`Nada mudou` só diz que as respostas são iguais às gravadas. Se já estavam erradas, continuam erradas. Antes de gravar, confirma-as com `procurar`. Se `verificar` gravasse as respostas novas, avisava uma vez e a seguir dizia `Nada mudou`, com o erro lá dentro.

`diferencas` também não vê os mesmos números por outra ordem. Para isso tens o teste do exercício 3.

</details>

</details>

## 8. Demonstra o projeto · 15 min

Passa para `semana13/a`. Copia para lá `main.py`, `custo.py`, `regressao.py`, `test_main.py`, `test_motor.py`, `test_custo.py` e `test_regressao.py`. São todos novos. Se não acabaste alguma das fichas anteriores, guarda os teus módulos com outro nome e copia também os que esta ficha te deu.

Abre lá `main.py`. **Ctrl+T** corre todos os testes e **Ctrl+R** abre o programa.

Em pares, cada um tem cinco minutos e depois trocam. Sem par, faz os dois papéis e escreve cada previsão antes de executares.

| Mostra | O colega confirma |
| --- | --- |
| Um erro que volta. Repõe `"".join` em `pesquisar_lote`, corre os testes e corrige | O teste falha e depois passa. Explicaste de onde vem o resultado esperado |
| Uma consulta que ele escolhe | Procurou-a à mão em `titulos.txt`, antes de tu carregares em Enter |
| Uma barra de `palavras.png` | O número é o dos títulos dessa palavra em `onde.json` |
| `python algoritmos` e, a seguir, `python` | A segunda ainda dá cinco títulos. Explicaste porquê |
| O teu número do exercício 5 | Disseste quando usas o índice e quando percorres os títulos |

Consulta do colega ____________________ À mão ____________ Programa ____________

Cada um por si, escreve uma decisão que tomaste no projeto e a prova que tens a favor dela.

___

- [ ] Todos os testes passam em `semana13/a`.
- [ ] O meu colega confirmou as cinco linhas.

**Acabaste o curso.** Sabes partir um problema em funções, escolher como guardar os dados, provar que o código funciona e corrigi-lo quando falha. A seguir, escolhe um problema teu e começa pelo primeiro teste. Lê também programas de outras pessoas, como fizeste hoje.

<details><summary>Consultar dica</summary>

Escolhe um teste que saibas explicar sem olhar para o código. Na consulta do colega, combinem primeiro o que é uma palavra. Para o índice, pensa em quem o altera e em quem recebe uma cópia. Uma boa decisão tem uma alternativa que rejeitaste.

<details><summary>Ver solução</summary>

Se aceitaste a mudança B do exercício 4, fá-la também no `catalogo.py` do projeto.

Com `"".join`, falham dois testes, `test_com_o_e_como_nao_partilham_a_resposta` e `test_programa_completo`, que também espera um título para `como`. No primeiro, só um dos dois títulos tem `como` e é o primeiro. Por isso, o resultado esperado é `[1]`. Vem dos títulos e não do que o programa mostrou.

Para confirmar uma consulta à mão, procura cada palavra em `titulos.txt` e fica só com as linhas que têm todas. Conta também as vazias. Se não bater certo, tens um caso novo. Reduz, escreve o teste e só depois corrige.

A barra de `chuva` chega a 4. Em `onde.json`, a palavra tem os títulos 4, 7, 14 e 28. A figura só mostra cinco palavras. `mapas` está em três títulos, tal como `jogos`, e ficou de fora pelo desempate.

`python` ainda dá os cinco títulos, porque `linhas` devolve uma cópia. `&=` altera a cópia e o índice fica como estava.

Uma justificação possível é «usei o índice porque a consola faz várias pesquisas sobre os mesmos títulos. No meu computador compensa à segunda. Para uma só pesquisa, percorria os títulos».

E uma decisão possível é «a lista de palavras a ignorar está em `analise.py` e não em `texto.py`. Se estivesse em `texto.py`, pesquisar `para` não encontrava nada, e um teste prova-o».

</details>

</details>

## Reserva · Três desafios opcionais

Trabalha em `semana14/b`. Copia para o projeto só o que passar nos testes.

### A. Guarda respostas sem as estragar · 15 min

Em `memoria.py`, escreve `IndiceComMemoria`, que herda de `Indice` e guarda as respostas de `pesquisar`.

- Para qualquer sequência de `adicionar` e `pesquisar`, responde o mesmo que um `Indice`.
- `calculadas`, que começa em 0, conta as pesquisas feitas mesmo no índice. Repetir o mesmo texto, sem títulos novos pelo meio, não soma.
- Quem altera a lista que recebeu não estraga a resposta seguinte.

1. Escreve um teste em que cada passo sozinho está certo e a sequência falha, se a memória nunca for esvaziada.
2. Compara as duas classes numa sequência sorteada de 500 operações, com poucas palavras diferentes.

Que linha do contrato apanha quem esvazia a memória em cada pesquisa? ____________________

<details><summary>Consultar dica</summary>

`super().pesquisar(consulta)` chama o método de `Indice`. O que deixa uma resposta guardada de estar certa? Decide em que método a deitas fora. Devolves a lista guardada ou outra igual?

<details><summary>Ver solução</summary>

```python
# Reserva A. Um índice que não repete pesquisas.
from indice import Indice


class IndiceComMemoria(Indice):
  """Um índice que guarda as respostas até receber um título novo."""

  def __init__(self):
    super().__init__()
    self._respostas = {}
    self.calculadas = 0

  def adicionar(self, numero: int, titulo: str) -> None:
    """Acrescenta o título e esquece as respostas antigas."""
    super().adicionar(numero, titulo)
    self._respostas = {}

  def pesquisar(self, consulta: str) -> list[int]:
    """Faz o mesmo que Indice.pesquisar, mas não repete o trabalho."""
    if consulta not in self._respostas:
      self._respostas[consulta] = super().pesquisar(consulta)
      self.calculadas += 1
    return self._respostas[consulta][:]
```

```python
from random import Random

from indice import Indice
from memoria import IndiceComMemoria


def test_titulo_novo_depois_da_pesquisa():
  indice = IndiceComMemoria()
  indice.adicionar(1, "Sol")
  assert indice.pesquisar("sol") == [1]
  indice.adicionar(2, "Sol e mar")
  assert indice.pesquisar("sol") == [1, 2]


def test_nao_repete_o_trabalho():
  indice = IndiceComMemoria()
  assert indice.calculadas == 0
  indice.adicionar(1, "Sol")
  for vez in range(3):
    indice.pesquisar("sol")
    indice.pesquisar("rio")
  assert indice.calculadas == 2


def test_respostas_independentes():
  indice = IndiceComMemoria()
  indice.adicionar(1, "Sol")
  indice.pesquisar("sol").clear()
  indice.pesquisar("sol").clear()
  assert indice.pesquisar("sol") == [1]


def test_igual_ao_indice_simples():
  gerador = Random(28)
  simples = Indice()
  rapido = IndiceComMemoria()
  for numero in range(500):
    texto = " ".join(gerador.sample(["sol", "mar", "lua", "rio"], 2))
    if gerador.randint(1, 10) == 1:
      simples.adicionar(numero, texto)
      rapido.adicionar(numero, texto)
    else:
      assert rapido.pesquisar(texto) == simples.pesquisar(texto), texto
```

Sem esvaziar a memória, `sol` continua a dar `[1]` depois do segundo título. Acrescentar funciona, pesquisar funciona, e a resposta está velha.

Quem a esvazia em cada pesquisa dá sempre respostas certas. Só `calculadas` o denuncia. Guardar respostas é fácil. O difícil é saber quando deixam de valer.

</details>

</details>

### B. Acaba bem em qualquer caso · 10 min

Muda `correr`, em `main.py`, para explicar estes finais.

| Situação | Erro do Python | O que escreve |
| --- | --- | --- |
| Falta o catálogo | | `Não encontro ausente.txt`, com o caminho recebido |
| A entrada acaba sem uma linha vazia | `EOFError` | `A entrada acabou` |
| A pessoa clica em **Parar** na consola | `KeyboardInterrupt` | `Sessão interrompida` |

Sem catálogo, não grava nada nem pergunta nada. Qualquer outro erro passa. Na consola do tpy, **Ctrl+D** faz a entrada acabar.

1. Testa os três com funções tuas, que lançam o erro. `KeyboardInterrupt` interrompe o próprio pytest se o teu código não o tratar.
2. Executa duas vezes e experimenta **Ctrl+D** e **Parar** quando o programa perguntar.

Um colega usou um só `except Exception` à volta da consola. Que situação lhe escapa? ____________________ E que enganos esconde?

___

<details><summary>Consultar dica</summary>

Põe em cada `try` só o que pode dar esse erro. Onde fica o resto do programa quando o catálogo existe? A função `ler` do teste pode ter uma só linha, com `raise`. Para o colega, experimenta e vê se **Parar** ainda mostra o erro.

<details><summary>Ver solução</summary>

```python
def correr(
  caminho: Path, pasta: Path, ler=input, escrever=print, abrir=ler_titulos
) -> None:
  """Lê o catálogo uma vez, mostra o lote, grava a análise e abre a consola.

  Explica a falta do catálogo e uma sessão que acaba a meio.
  """
  try:
    titulos = abrir(caminho)
  except FileNotFoundError:
    escrever(f"Não encontro {caminho}")
    return
  indice = construir(titulos)
  for consulta, numeros in zip(CONSULTAS, pesquisar_lote(indice, CONSULTAS)):
    escrever(f"{consulta}: {numeros}")
  dados = contagens(indice)
  guardar(dados, pasta / "contagens.json")
  guardar(onde(indice), pasta / "onde.json")
  figura = grafico(dados)
  figura.savefig(pasta / "palavras.png")
  plt.close(figura)
  try:
    executar(indice, titulos, ler, escrever)
  except EOFError:
    escrever("A entrada acabou")
  except KeyboardInterrupt:
    escrever("Sessão interrompida")
```

Junta `import pytest` a `test_main.py`.

```python
def test_sem_catalogo(tmp_path):
  ecra = []
  ausente = tmp_path / "ausente.txt"
  correr(ausente, tmp_path, ler=None, escrever=ecra.append)
  assert ecra == [f"Não encontro {ausente}"]
  assert not (tmp_path / "contagens.json").exists()


def acaba_com(erro, pasta):
  """Devolve a última linha de uma sessão em que ler lança este erro."""
  ecra = []

  def ler(pergunta):
    raise erro

  correr(Path("x.txt"), pasta, ler, ecra.append, lambda caminho: ["Sol"])
  return ecra[-1]


def test_sessao_que_acaba_a_meio(tmp_path):
  assert acaba_com(EOFError(), tmp_path) == "A entrada acabou"
  assert acaba_com(KeyboardInterrupt(), tmp_path) == "Sessão interrompida"


def test_outros_erros_passam(tmp_path):
  with pytest.raises(ValueError):
    acaba_com(ValueError(), tmp_path)
```

`KeyboardInterrupt` não é um tipo de `Exception`. Escapa ao colega, e ainda bem. Se não escapasse, um ciclo que tratasse todos os erros nunca parava. Em troca, `except Exception` esconde um nome mal escrito em `consola.py`. A sessão acabava sem se saber porquê.

</details>

</details>

### C. Reduz um caso sozinho · 15 min

No exercício 1 reduziste uma lista à mão. Em `reduzir.py`, escreve `reduzir(casos: list[str], falha) -> list[str]`.

- `falha` é uma função que recebe uma lista e diz se o erro aparece. Com `casos`, dá `True`.
- O resultado tem elementos de `casos`, pela mesma ordem. `falha` ainda dá `True` e, se retirares mais um qualquer, passa a dar `False`.
- `casos` não muda.

1. Testa com `falha` inventadas. Numa delas, um elemento só pode sair depois de sair outro que vem a seguir.
2. Repõe `"".join` em `main.py`. Escreve uma `falha` que compare o lote com `procurar` e reduz `CONSULTAS`. Quantas sobram? ____

Um colega percorre `casos` uma só vez e retira o que puder. Que frase do contrato falha? ____________________

<details><summary>Consultar dica</summary>

Constrói a lista sem o elemento `i` com duas fatias. Se a falha continuar, essa passa a ser a lista atual. Depois de retirares um elemento, já podes confiar nas tentativas anteriores? Para o teste, uma `falha` pode exigir que `b` só exista com `a`.

<details><summary>Ver solução</summary>

```python
# Reserva C. Reduz uma lista ao caso mais pequeno que ainda falha.


def reduzir(casos: list[str], falha) -> list[str]:
  """Retira casos enquanto falha continuar a dar True.

  No resultado, retirar mais um qualquer faz desaparecer a falha.
  """
  atuais = casos[:]
  i = 0
  while i < len(atuais):
    menos = atuais[:i] + atuais[i + 1:]
    if falha(menos):
      atuais = menos
      i = 0
    else:
      i += 1
  return atuais
```

```python
from reduzir import reduzir


def test_dois_culpados():
  casos = ["a", "b", "c", "d", "e"]
  assert reduzir(casos, lambda lista: "b" in lista and "d" in lista) == ["b", "d"]
  assert casos == ["a", "b", "c", "d", "e"]


def test_falha_sempre():
  assert reduzir(["a", "b"], lambda lista: True) == []
  assert reduzir(["a", "b"], lambda lista: "b" in lista) == ["b"]
  assert reduzir(["a", "a"], lambda lista: "a" in lista) == ["a"]


def test_um_so_sai_depois_de_outro():
  def falha(lista):
    return "c" in lista and ("a" in lista or "b" not in lista)

  assert reduzir(["a", "b", "c"], falha) == ["c"]
```

Para `CONSULTAS`, usa um programa à parte, com o erro reposto em `main.py`.

```python
from pathlib import Path

from catalogo import construir, ler_titulos
from main import CONSULTAS, pesquisar_lote
from reduzir import reduzir
from referencia import procurar

titulos = ler_titulos(Path("titulos.txt"))
indice = construir(titulos)


def falha(consultas):
  certas = [procurar(titulos, consulta) for consulta in consultas]
  return pesquisar_lote(indice, consultas) != certas


print(reduzir(CONSULTAS, falha))
```

Sobram duas, `['com o', 'como']`.

No último teste, `a` não pode sair enquanto lá estiver `b`. O colega tenta `a`, falha, retira `b` e acaba com `['a', 'c']`. Mas `a` já podia sair. O resultado dele não é o mais pequeno que se consegue retirando um de cada vez. Por isso, volta ao início depois de cada mudança.

</details>

</details>
