# 19 · Classes, objetos e atributos de instância

*Semana 10 · Aula A · 90 min*

Até aqui, guardavas dados num dicionário e escrevias funções à parte para os alterar. Hoje vais juntar os dados e as funções num só objeto. Vais gerir leilões, transformar o índice da ficha 12 e pôr uma frota de drones a trabalhar.

Clica em **Começar**. Abre os ficheiros desta aula em `semana10/a`. Faz sempre a previsão antes de executar. Escreve os testes de cada exercício no seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Cria dois vasos · 5 min

```python
class Vaso:
  def __init__(self, planta):
    self.planta = planta
    self.agua = 0

  def regar(self, ml):
    self.agua += ml
```

Uma **classe** descreve um tipo de objeto. `Vaso("salsa")` cria um **objeto**, ou **instância**, e executa `__init__`. `agua` é um **atributo**, um dado do objeto. `regar` é um **método**, uma função da classe. Em `a.regar(50)`, `self` é `a`.

Lê o programa de `vaso.py` e executa-o. Quantos vasos há em **Caixas**? ____ Continua na consola, pela ordem.

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `a.agua, b.agua, c.agua` | | |
| `a == b` | | |
| `Vaso.regar(b, 20)` e `b.agua` | | |
| `b.agau = 5` e `b.agua` | | |
| `d = Vaso` e `d.regar(10)` | | |

<details><summary>Consultar dica</summary>

Quantas vezes escreveste `Vaso(...)`? Na terceira linha, compara `Vaso.regar(b, 20)` com `def regar(self, ml)` e liga cada argumento ao seu parâmetro. Faz o mesmo na última. Em **Caixas**, vê o que mudou no vaso `b` depois da quarta.

<details><summary>Ver solução</summary>

Há dois vasos e três variáveis. `a` e `c` são o mesmo objeto.

```text
(50, 0, 50)
False
20
20
TypeError: Vaso.regar() missing 1 required positional argument: 'ml'
```

`a` e `b` têm a mesma planta, mas são dois objetos. Nas tuas classes, `==` só dá `True` se for o mesmo objeto. Podes mudar esta regra, mas fica para outra aula.

`b.regar(20)` é uma forma curta de `Vaso.regar(b, 20)`. O Python põe `b` em `self`.

`b.agau = 5` tem uma gralha e não dá erro. Cria outro atributo, só em `b`, e a água fica igual. Um dicionário tem o mesmo problema com uma chave mal escrita.

Sem parênteses, `d = Vaso` não cria nenhum vaso. `d` é outro nome para a classe. Em `d.regar(10)`, o 10 vai para `self` e falta `ml`.

</details>

</details>

## 2. Passa um leilão para uma classe · 10 min

`leilao.py` guarda cada leilão num dicionário. Executa. Em que linha aparece o erro? ____ Em que linha está a causa? ____

No mesmo ficheiro, escreve a classe `Leilao`.

- `Leilao(peca, minimo)` guarda os dois valores e começa sem lances.
- `licitar(nome, valor)` diz se aceitou o lance. O primeiro tem de chegar ao mínimo. Os seguintes têm de ultrapassar o último aceite.
- `vencedor()` devolve o nome de quem vai à frente ou `None`.

Retira a função antiga e troca os dicionários do programa por objetos. Cria o relógio sem o mínimo. Onde aparece agora o erro? ____________________ Corrige-o.

Em `test_leilao.py`, testa os valores de fronteira e dois leilões abertos ao mesmo tempo.

O que ganhaste com a classe? Quando é que um dicionário chega?

___

<details><summary>Consultar dica</summary>

Cada chave do dicionário passa a ser um atributo. `leilao["lances"]` passa a `self.lances`. Que valores vêm de quem cria o leilão e qual começa sempre igual? O nome de quem vai à frente já está guardado num dos lances.

<details><summary>Ver solução</summary>

O erro é `KeyError: 'minimo'` e aparece na linha 7, dentro da função. A causa está na linha 15, onde alguém se esqueceu de uma chave.

```python
class Leilao:
  """Um leilão de uma peça, com um valor mínimo."""

  def __init__(self, peca, minimo):
    self.peca = peca
    self.minimo = minimo
    self.lances = []

  def licitar(self, nome, valor):
    """Regista o lance, se for válido, e diz se o aceitou."""
    if self.lances:
      valido = valor > self.lances[-1][1]
    else:
      valido = valor >= self.minimo
    if valido:
      self.lances.append((nome, valor))
    return valido

  def vencedor(self):
    """Devolve o nome de quem vai à frente ou None se não houver lances."""
    if not self.lances:
      return None
    return self.lances[-1][0]


if __name__ == "__main__":
  quadro = Leilao("quadro", 50)
  relogio = Leilao("relógio", 80)
  print(quadro.licitar("Ana", 50))
  print(quadro.licitar("Rui", 50))
  print(relogio.licitar("Eva", 80))
```

```python
from leilao import Leilao


def test_primeiro_lance():
  quadro = Leilao("quadro", 50)
  assert not quadro.licitar("Ana", 49)
  assert quadro.vencedor() is None
  assert quadro.licitar("Ana", 50)
  assert quadro.vencedor() == "Ana"


def test_tem_de_ultrapassar():
  quadro = Leilao("quadro", 50)
  quadro.licitar("Ana", 60)
  assert not quadro.licitar("Rui", 60)
  assert quadro.vencedor() == "Ana"
  assert quadro.licitar("Rui", 61)
  assert not quadro.licitar("Gil", 61)
  assert quadro.vencedor() == "Rui"


def test_dois_leiloes():
  quadro = Leilao("quadro", 50)
  relogio = Leilao("relógio", 80)
  assert (quadro.peca, relogio.peca) == ("quadro", "relógio")
  quadro.licitar("Ana", 90)
  assert relogio.vencedor() is None
  assert relogio.licitar("Eva", 80)
  assert quadro.vencedor() == "Ana"
```

`Leilao("relógio")` dá `TypeError` logo na linha que cria o leilão, onde está a causa. Todos os leilões nascem com os mesmos atributos e as regras estão junto dos dados.

Uma classe não é sempre melhor. Se só queres guardar dados e lê-los, por exemplo de um ficheiro JSON, um dicionário chega e escreves menos.

</details>

</details>

## 3. Abre uma piscina com quatro erros · 10 min

A piscina de `piscina.py` tem lugar para duas pessoas. O programa devia mostrar isto.

```text
Ana entra
Rui entra
Eva espera
```

Há quatro erros. Executa, corrige **só** a causa do que vês e volta a executar.

| O que vês | Causa |
| --- | --- |
| | |
| | |
| | |
| | |

Dois deles não dão nenhuma mensagem. Por que é que o Python os aceita?

___

Acrescenta o método `sair()`. Se a piscina estiver vazia, não faz nada. Em `test_piscina.py`, testa a classe. Que erro da tabela não pode ser apanhado por estes testes? ____________________

<details><summary>Consultar dica</summary>

Compara `_init_` com o nome no exercício 1. Quando toda a gente espera, escreve `piscina.cheia` na consola, com e sem parênteses. Quando toda a gente entra, olha para `dentro` e pergunta o que acontece a uma variável local no fim da função.

<details><summary>Ver solução</summary>

Os erros aparecem por esta ordem.

```text
TypeError: Piscina() takes no arguments
  O nome é __init__, com dois traços de cada lado.

Todos esperam
  Falta chamar o método, com cheia().

TypeError: Piscina.entrar() takes 0 positional arguments but 1 was given
  Falta o parâmetro self. O argumento a mais é a piscina.

Todos entram
  Falta self. em dentro = self.dentro + 1.
```

Com `_init_`, o Python vê um método como os outros e não o chama. Sem parênteses, `piscina.cheia` é o próprio método e não o seu resultado. Um método conta sempre como verdadeiro no `if`. Sem `self.`, `dentro` é uma variável local, que desaparece quando o método acaba. As duas linhas são Python válido e por isso não há mensagem.

```python
class Piscina:
  """Uma piscina com um número limitado de lugares."""

  def __init__(self, lotacao):
    self.lotacao = lotacao
    self.dentro = 0

  def cheia(self):
    return self.dentro == self.lotacao

  def entrar(self):
    self.dentro += 1

  def sair(self):
    if self.dentro > 0:
      self.dentro -= 1


if __name__ == "__main__":
  piscina = Piscina(2)
  for nome in ["Ana", "Rui", "Eva"]:
    if piscina.cheia():
      print(nome, "espera")
    else:
      piscina.entrar()
      print(nome, "entra")
```

```python
from piscina import Piscina


def test_enche_e_volta_a_ter_lugar():
  piscina = Piscina(2)
  piscina.entrar()
  assert not piscina.cheia()
  piscina.entrar()
  assert piscina.cheia()
  piscina.sair()
  assert not piscina.cheia()
  assert piscina.dentro == 1
  piscina.sair()
  assert piscina.dentro == 0


def test_sair_de_uma_piscina_vazia():
  piscina = Piscina(1)
  piscina.sair()
  assert piscina.dentro == 0
  piscina.entrar()
  assert piscina.dentro == 1
```

O segundo `assert` do primeiro teste apanha a variável local. Nenhum destes testes apanha a chamada sem parênteses, que estava no programa principal e não na classe. Tem cuidado com o mesmo engano nos testes. `assert piscina.cheia` passa sempre, seja qual for o resultado.

</details>

</details>

## 4. Separa o que é de todas · 10 min

Uma atribuição no corpo da classe, fora dos métodos, cria um **atributo de classe**. Existe um só para todos os objetos. `a.total` procura primeiro no objeto `a` e só depois na classe.

Lê `trotinete.py` e prevê. Executa e consulta cada valor na consola.

| Expressão | Previsão | Valor |
| --- | --- | --- |
| `b.LIMITE` | | |
| `a.total` | | |
| `Trotinete.total` | | |
| `b.avarias` | | |

Que atributos tem `a` em **Caixas**? ____________ Só um dos métodos alterou a classe. Porquê?

___

Corrige a classe.

- `Trotinete.total` conta todas as trotinetes criadas.
- `numero` é um atributo de cada uma, com 1 na primeira, 2 na segunda e assim por diante.
- Cada trotinete tem as suas avarias.

Em `test_trotinete.py`, testa `numero` e `total`. Os testes têm de passar mesmo que outro teste já tenha criado trotinetes.

<details><summary>Consultar dica</summary>

`self.total += 1` é o mesmo que `self.total = self.total + 1`. Lê primeiro o lado direito. Onde encontra `total`? E onde guarda o resultado? `append` faz alguma atribuição? Nos testes, compara duas trotinetes seguidas, ou o total antes e depois.

<details><summary>Ver solução</summary>

Os valores são `25`, `1`, `0` e `['travão']`. Em **Caixas**, `a` só tem `total`.

`self.total += 1` lê o 0 da classe e guarda o 1 no objeto. Cada trotinete fica com o seu `total` e o da classe não muda. `self.avarias.append(texto)` não atribui nada. Encontra a lista da classe e altera-a. Como só há uma, `b` também a vê.

```python
class Trotinete:
  """Uma trotinete de aluguer, numerada por ordem de criação."""
  LIMITE = 25
  total = 0

  def __init__(self):
    Trotinete.total += 1
    self.numero = Trotinete.total
    self.avarias = []

  def avariar(self, texto):
    self.avarias.append(texto)
```

```python
from trotinete import Trotinete


def test_numeros_seguidos():
  a = Trotinete()
  b = Trotinete()
  assert b.numero == a.numero + 1


def test_total():
  antes = Trotinete.total
  a = Trotinete()
  assert Trotinete.total == antes + 1
  assert a.numero == Trotinete.total


def test_avarias_separadas():
  a = Trotinete()
  b = Trotinete()
  a.avariar("travão")
  a.avariar("luz")
  assert a.avarias == ["travão", "luz"]
  assert b.avarias == []
```

Um teste com `assert a.numero == 1` só passa se nenhuma trotinete tiver sido criada antes. O contador da classe não volta a 0 entre testes.

Um atributo de classe serve para uma constante, como `LIMITE`, ou para um valor que é mesmo de todas, como `total`. Uma lista ou um dicionário de cada objeto cria-se em `__init__`.

</details>

</details>

## 5. Transforma o índice num objeto · 10 min

`indexar`, em `indice.py`, é a função da ficha 12. Precisa de todos os títulos de uma vez. Um objeto pode recebê-los aos poucos. No mesmo ficheiro, escreve a classe `Indice`.

- `Indice()` começa com o atributo `dados`, um dicionário vazio.
- `adicionar(numero, titulo)` acrescenta o número ao conjunto de cada palavra do título. As maiúsculas não importam.
- `linhas(palavra)` devolve o conjunto dos números, vazio se a palavra faltar. Também ignora maiúsculas. Quem recebe o resultado pode alterá-lo sem mudar o índice.

`s.copy()` devolve um conjunto novo com os elementos de `s`.

Escreve os testes em `test_indice.py`.

| Teste | Esperado | Erro que revela |
| --- | --- | --- |
| Dois índices, um título só no primeiro | | |
| `linhas("rio").clear()` e nova consulta | | |
| | | |

Alguém pôs `dados = {}` no corpo da classe, fora de `__init__`. Que teste falha? ____________________

<details><summary>Consultar dica</summary>

Do ciclo de fora de `indexar` já não precisas, porque cada chamada trata um só título. O dicionário deixa de ser uma variável local. Em `linhas`, usa `get` com um conjunto vazio, como na pesquisa da ficha 12. O que devolves é uma cópia ou o conjunto que está no índice?

<details><summary>Ver solução</summary>

```python
class Indice:
  """Um índice invertido, de cada palavra para os números dos títulos."""

  def __init__(self):
    self.dados = {}

  def adicionar(self, numero, titulo):
    """Acrescenta o número a cada palavra do título."""
    for palavra in titulo.lower().split():
      if palavra not in self.dados:
        self.dados[palavra] = set()
      self.dados[palavra].add(numero)

  def linhas(self, palavra):
    """Devolve um conjunto novo com os números dos títulos com a palavra."""
    return self.dados.get(palavra.lower(), set()).copy()
```

```python
from indice import Indice


def test_palavras():
  indice = Indice()
  indice.adicionar(1, "Sol sol")
  indice.adicionar(2, "Lua e sol")
  assert indice.linhas("SOL") == {1, 2}
  assert indice.linhas("lua") == {2}


def test_palavra_ausente():
  indice = Indice()
  assert indice.linhas("mar") == set()
  assert indice.dados == {}


def test_dois_indices():
  a = Indice()
  b = Indice()
  a.adicionar(1, "Sol")
  assert a.linhas("sol") == {1}
  assert b.linhas("sol") == set()


def test_resultado_independente():
  indice = Indice()
  indice.adicionar(7, "Rio")
  indice.linhas("rio").clear()
  assert indice.linhas("rio") == {7}
```

Os resultados esperados são `set()` no segundo índice e `{7}` na nova consulta. O primeiro teste revela um dicionário partilhado. O segundo revela um método que devolve o conjunto guardado. Sem `.copy()`, `clear` esvaziava-o dentro do índice. `set(x)` também servia.

Com `dados = {}` no corpo da classe, falha o teste dos dois índices. É o erro das avarias do exercício 4. O teste da palavra ausente também pode falhar, se outro teste já tiver adicionado títulos.

Já podes apagar `indexar`. A classe faz o mesmo e a próxima ficha parte dela.

</details>

</details>

## 6. Desfaz uma inscrição a mais · 5 min

Em `caminhada.py`, os sócios do clube vão a duas caminhadas. O Rui só quer ir à da serra. O programa mostra o número certo de inscritos e os dois testes de `test_caminhada.py` passam.

1. Quantas pessoas vão à praia? Prevê ____ e confirma na consola ____. Quantas listas há em **Caixas**? ____
2. Escreve um teste que falhe. O que têm em comum os dois testes entregues, que não apanham o erro? ____________________
3. Corrige a classe numa só linha.

<details><summary>Consultar dica</summary>

`serra` e `praia` são objetos diferentes. Segue a seta de `inscritos` em cada um. Que variável do programa aponta para o mesmo sítio? Recorda como se copia uma lista.

<details><summary>Ver solução</summary>

Vão três pessoas à praia, com o Rui. Só há uma lista. `clube`, `serra.inscritos` e `praia.inscritos` apontam para ela e o Rui também entrou no clube.

```python
def test_a_mesma_lista():
  clube = ["Ana", "Gil"]
  serra = Caminhada("serra", clube)
  praia = Caminhada("praia", clube)
  serra.inscrever("Rui")
  assert serra.inscritos == ["Ana", "Gil", "Rui"]
  assert praia.inscritos == ["Ana", "Gil"]
  assert clube == ["Ana", "Gil"]
```

Os testes entregues escrevem uma lista nova em cada chamada. Nunca usam a mesma lista duas vezes nem voltam a olhar para ela.

```python
class Caminhada:
  """Uma caminhada e os nomes de quem se inscreveu."""

  def __init__(self, destino, inscritos):
    self.destino = destino
    self.inscritos = inscritos[:]

  def inscrever(self, nome):
    if nome not in self.inscritos:
      self.inscritos.append(nome)
```

Criar dois objetos não chega para separar os dados. No índice, a cópia faz-se à saída. Aqui faz-se à entrada.

</details>

</details>

## 7. Escolhe o texto de um objeto · 5 min

`print`, `str` e as f-strings usam o método `__str__`, um texto para quem usa o programa. A consola e as listas usam `__repr__`, um texto para quem programa. Os dois **devolvem** o texto.

1. Executa `episodio.py`, lê o erro e corrige `__str__`.
2. Executa e preenche a segunda coluna na consola.
3. Escreve `__repr__`, que devolve `Episodio('Marte', 'Eva', 40)`. `repr(x)` dá o texto que a consola mostra para `x`, com as plicas. Executa outra vez.

| Expressão | Só com `__str__` | Com os dois |
| --- | --- | --- |
| `f"{e}"` | | |
| `e` | | |
| `print([e])` | | |

<details><summary>Consultar dica</summary>

O texto aparece no ecrã antes do erro. O que devolve uma função sem `return`? No passo 3, monta o texto com uma f-string e usa `repr` nos dois atributos que são textos.

<details><summary>Ver solução</summary>

O programa mostra `Marte, 40 min` e depois `TypeError: __str__ returned non-string (type NoneType)`. O método imprime e devolve `None`.

```python
class Episodio:
  """Um episódio de um podcast."""

  def __init__(self, titulo, convidado, minutos):
    self.titulo = titulo
    self.convidado = convidado
    self.minutos = minutos

  def __str__(self):
    return f"{self.titulo}, {self.minutos} min"

  def __repr__(self):
    return f"Episodio({repr(self.titulo)}, {repr(self.convidado)}, {self.minutos})"


if __name__ == "__main__":
  e = Episodio("Marte", "Eva", 40)
  print(e)
```

```text
f"{e}"      'Marte, 40 min' nas duas colunas
e           <__main__.Episodio object at 0x7f3a...>  e depois  Episodio('Marte', 'Eva', 40)
print([e])  o mesmo entre parênteses retos
```

O número depois de `0x` muda. Uma lista mostra sempre o `__repr__` dos seus elementos, mesmo com `print`.

Se só escreveres `__repr__`, `print(e)` também o usa. Se só vais escrever um, escolhe `__repr__`. O pytest também o mostra quando um teste falha.

</details>

</details>

## 8. Guarda episódios num podcast · 15 min

Um objeto pode guardar outros objetos. Chama-se **composição**. Num ficheiro novo, `podcast.py`, importa `Episodio` de `episodio.py` e escreve a classe `Podcast`.

- `Podcast(nome, episodios)` guarda uma lista só sua.
- `curtos(limite)` devolve a lista dos episódios com `limite` minutos ou menos, pela ordem em que estão.
- `mais_longo()` devolve o episódio com mais minutos ou `None`. Num empate, o primeiro.
- `por_convidado()` devolve um dicionário, de cada convidado para a lista dos seus títulos.

Testa em `test_podcast.py`. Inclui um podcast sem episódios.

No programa principal, cria um podcast `p` com três episódios. Executa e usa a consola.

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `p.episodios[0].titulo` | | |
| `max(p.episodios)` | | |

Escreve a expressão que dá os **títulos** do episódio mais curto para o mais longo. ____________________

O mesmo episódio `e` está em dois podcasts. Depois de `e.minutos = 10`, em quantos muda? ____ Porquê, se cada podcast copiou a lista?

___

<details><summary>Consultar dica</summary>

São as ferramentas das fichas 9 e 11. Uma compreensão filtra, `key` diz o que comparar e um dicionário de listas agrupa. Só muda a forma de chegar aos dados, com `episodio.minutos` em vez de `episodio["minutos"]`. O que há dentro da lista de um podcast, os episódios ou setas para eles?

<details><summary>Ver solução</summary>

```python
from episodio import Episodio


class Podcast:
  """Um podcast e os seus episódios."""

  def __init__(self, nome, episodios):
    self.nome = nome
    self.episodios = episodios[:]

  def curtos(self, limite):
    """Devolve a lista dos episódios com, no máximo, esses minutos."""
    return [episodio for episodio in self.episodios if episodio.minutos <= limite]

  def mais_longo(self):
    """Devolve o episódio com mais minutos ou None se não houver episódios."""
    if not self.episodios:
      return None
    return max(self.episodios, key=lambda episodio: episodio.minutos)

  def por_convidado(self):
    """Devolve, para cada convidado, a lista dos títulos em que entra."""
    grupos = {}
    for episodio in self.episodios:
      if episodio.convidado not in grupos:
        grupos[episodio.convidado] = []
      grupos[episodio.convidado].append(episodio.titulo)
    return grupos


if __name__ == "__main__":
  p = Podcast("Espaço", [
    Episodio("Marte", "Eva", 40),
    Episodio("Lua", "Rui", 25),
    Episodio("Sol", "Eva", 55),
  ])
```

```python
from episodio import Episodio
from podcast import Podcast

MARTE = Episodio("Marte", "Eva", 40)
LUA = Episodio("Lua", "Rui", 25)
SOL = Episodio("Sol", "Eva", 55)
VENUS = Episodio("Vénus", "Gil", 55)


def test_curtos():
  p = Podcast("Espaço", [MARTE, LUA, SOL])
  assert p.curtos(40) == [MARTE, LUA]
  assert p.curtos(24) == []


def test_mais_longo():
  assert Podcast("Espaço", [MARTE, SOL, LUA]).mais_longo() is SOL
  assert Podcast("Espaço", [LUA, SOL, VENUS]).mais_longo() is SOL


def test_por_convidado():
  p = Podcast("Espaço", [MARTE, LUA, SOL])
  assert p.por_convidado() == {"Eva": ["Marte", "Sol"], "Rui": ["Lua"]}


def test_sem_episodios():
  p = Podcast("Vazio", [])
  assert p.curtos(60) == []
  assert p.mais_longo() is None
  assert p.por_convidado() == {}


def test_lista_so_sua():
  episodios = [MARTE]
  p = Podcast("Espaço", episodios)
  episodios.append(LUA)
  assert p.episodios == [MARTE]
```

`p.episodios[0].titulo` dá `'Marte'`. Lê-se da esquerda para a direita, a lista, o primeiro episódio e o título dele. `max(p.episodios)` dá `TypeError`, porque o Python não sabe comparar dois episódios. Por isso precisas de `key`.

```python
>>> [e.titulo for e in sorted(p.episodios, key=lambda e: e.minutos)]
```

Muda nos dois podcasts. `episodios[:]` é uma cópia superficial. As listas são diferentes, mas têm setas para o mesmo episódio. Aqui é o que queres, porque o episódio é só um.

</details>

</details>

## 9. Põe uma frota de drones a trabalhar · 20 min

Uma loja faz entregas com drones. O programa escolhe um drone para cada distância e, no fim, mostra a frota. Este é o resultado com `Abelha`, de 20 km, `Vespa`, de 30 km, e os pedidos `[7, 14, 20, 3]`.

```text
7 km: Abelha
14 km: Vespa
20 km: ninguém
3 km: Vespa
Abelha 20/20, Vespa 1/30
```

- Cada drone tem um nome e uma autonomia, os quilómetros que voa com a bateria cheia. Começa com ela cheia.
- Uma entrega a 7 km gasta 14, porque o drone tem de voltar.
- Dos drones que conseguem, vai o que tem menos quilómetros disponíveis. Num empate, vai o primeiro da lista.
- Depois de cada pedido, os drones que não saíram carregam 5 km, sem passar da autonomia. Se ninguém conseguir, carregam todos.
- As distâncias são inteiros positivos. Uma frota pode estar vazia.
- Quem mudar a lista usada para criar a frota não muda a frota.

Escreve as classes `Drone` e `Frota`. Só o programa principal usa `print`.

| Classe e método | O que faz ou devolve | Casos de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Segue os quatro pedidos no papel. Escreve os testes antes dos métodos.

- [ ] Testei uma viagem que gasta a bateria toda, um empate e uma frota vazia.

Que instrução, escrita fora das classes, deixava um drone com mais quilómetros do que a autonomia?

___

<details><summary>Consultar dica</summary>

Decide de quem é cada pergunta. «Consigo ir e voltar?» só depende de um drone. «Quem vai?» depende de todos. Procura primeiro os que conseguem e só depois o que tem menos. Os outros carregam **depois** da escolha. Como distingues o drone que saiu de outro com o mesmo nome?

<details><summary>Ver solução</summary>

Este é um módulo possível, em `frota.py`.

```python
class Drone:
  """Um drone de entregas. As distâncias estão em quilómetros."""
  CARGA = 5

  def __init__(self, nome, autonomia):
    self.nome = nome
    self.autonomia = autonomia
    self.restam = autonomia

  def __str__(self):
    return f"{self.nome} {self.restam}/{self.autonomia}"

  def consegue(self, distancia):
    """Diz se tem bateria para ir e voltar."""
    return 2 * distancia <= self.restam

  def entregar(self, distancia):
    """Gasta a bateria da ida e da volta."""
    self.restam -= 2 * distancia

  def carregar(self):
    """Carrega um pouco, sem passar da autonomia."""
    self.restam = min([self.restam + self.CARGA, self.autonomia])


class Frota:
  """Os drones de uma loja."""

  def __init__(self, drones):
    self.drones = drones[:]

  def __str__(self):
    return ", ".join(str(drone) for drone in self.drones)

  def enviar(self, distancia):
    """Faz a entrega, carrega os outros e devolve o drone que foi ou None."""
    escolhido = None
    capazes = [drone for drone in self.drones if drone.consegue(distancia)]
    if capazes:
      escolhido = min(capazes, key=lambda drone: drone.restam)
      escolhido.entregar(distancia)
    for drone in self.drones:
      if drone is not escolhido:
        drone.carregar()
    return escolhido


if __name__ == "__main__":
  frota = Frota([Drone("Abelha", 20), Drone("Vespa", 30)])
  for distancia in [7, 14, 20, 3]:
    drone = frota.enviar(distancia)
    if drone is None:
      print(f"{distancia} km: ninguém")
    else:
      print(f"{distancia} km: {drone.nome}")
  print(frota)
```

Estes são os testes, em `test_frota.py`.

```python
from frota import Drone, Frota


def test_gasta_a_bateria_toda():
  drone = Drone("Abelha", 20)
  assert not drone.consegue(11)
  assert drone.consegue(10)
  drone.entregar(10)
  assert drone.restam == 0


def test_carregar():
  drone = Drone("Abelha", 20)
  drone.entregar(4)
  drone.carregar()
  assert drone.restam == 17
  drone.carregar()
  assert drone.restam == 20


def test_quatro_pedidos():
  abelha = Drone("Abelha", 20)
  vespa = Drone("Vespa", 30)
  frota = Frota([vespa, abelha])
  assert frota.enviar(7) is abelha
  assert (abelha.restam, vespa.restam) == (6, 30)
  assert frota.enviar(14) is vespa
  assert (abelha.restam, vespa.restam) == (11, 2)
  assert frota.enviar(20) is None
  assert (abelha.restam, vespa.restam) == (16, 7)
  assert frota.enviar(3) is vespa
  assert str(frota) == "Vespa 1/30, Abelha 20/20"


def test_empate_com_o_mesmo_nome():
  primeiro = Drone("Zangão", 20)
  segundo = Drone("Zangão", 20)
  segundo.entregar(3)
  primeiro.entregar(3)
  assert Frota([primeiro, segundo]).enviar(2) is primeiro
  assert (primeiro.restam, segundo.restam) == (10, 19)


def test_frota_vazia():
  frota = Frota([])
  assert frota.enviar(1) is None
  assert str(frota) == ""


def test_lista_de_fora():
  drones = []
  frota = Frota(drones)
  drones.append(Drone("Abelha", 20))
  assert frota.enviar(1) is None
```

`enviar` devolve o drone e o programa principal decide o que mostrar. A comparação usa `is not`. Com os nomes, o segundo `Zangão` ficava sem carregar.

A frota não faz contas à bateria. Pergunta a cada drone se consegue e pede-lhe que entregue ou carregue. Se um dia o vento gastar mais bateria, só mudas `Drone`.

Sem `if capazes`, `min` recebia uma lista vazia e dava `ValueError`.

Qualquer programa pode escrever `drone.restam = 99`. A regra «sem passar da autonomia» só se cumpre dentro de `carregar`. Na próxima ficha vais ver como proteger estes dados.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Guarda os vasos num ficheiro · 10 min

`json.dumps` não aceita um `Vaso`. Em `horta.py`, um ficheiro novo, importa a classe do exercício 1 e escreve duas funções.

- `para_texto(vasos)` devolve o texto JSON de uma lista de dicionários, um por vaso.
- `de_texto(texto)` devolve a lista de vasos novos.

Não mudes a classe. Alguém testou a ida e volta só com vasos acabados de criar e o teste passou. O que se perdia na verdade? ____________________

`de_texto(para_texto(vasos)) == vasos` dá `False`, mesmo com tudo certo. Como o testas?

___

<details><summary>Consultar dica</summary>

Que atributos tem um vaso? Quais deles recebe `__init__`? Depois de criares o vaso, ainda podes mudar os outros. Para o teste, recorda o que faz `==` entre dois vasos no exercício 1.

<details><summary>Ver solução</summary>

```python
import json

from vaso import Vaso


def para_texto(vasos):
  """Devolve o texto JSON com os dados dos vasos."""
  return json.dumps([{"planta": vaso.planta, "agua": vaso.agua} for vaso in vasos])


def de_texto(texto):
  """Devolve a lista dos vasos descritos no texto JSON."""
  vasos = []
  for dados in json.loads(texto):
    vaso = Vaso(dados["planta"])
    vaso.agua = dados["agua"]
    vasos.append(vaso)
  return vasos
```

```python
from horta import de_texto, para_texto
from vaso import Vaso


def test_ida_e_volta():
  salsa = Vaso("salsa")
  salsa.regar(50)
  novos = de_texto(para_texto([salsa, Vaso("hortelã")]))
  assert [(vaso.planta, vaso.agua) for vaso in novos] == [("salsa", 50), ("hortelã", 0)]


def test_vasos_novos():
  salsa = Vaso("salsa")
  novos = de_texto(para_texto([salsa]))
  novos[0].regar(10)
  assert salsa.agua == 0


def test_sem_vasos():
  assert de_texto(para_texto([])) == []
```

Perdia-se a água. `__init__` não a recebe e começa sempre em 0. Num vaso acabado de criar, 0 é o valor certo e o teste não dá por nada.

Os vasos de volta são objetos novos e `==` dá `False`. O teste compara os atributos de cada um.

</details>

</details>

### B. Programa um cruzamento com semáforos · 10 min

Um semáforo está 30 segundos verde, 5 amarelo e 35 vermelho, e recomeça. Em `semaforo.py`, um ficheiro novo, escreve a classe `Semaforo`.

- `Semaforo(instante)` começa a essa distância, em segundos, do início do verde. Sem argumento, começa no início.
- `passar(segundos)` avança no tempo.
- `cor()` devolve `"verde"`, `"amarelo"` ou `"vermelho"`. Aos 30 segundos já é amarelo.

Onde guardas as durações, que são iguais em todos? ____________________

Testa as três fronteiras e esta propriedade. Passar 20 segundos e depois 25 tem de dar o mesmo que passar 45.

Num cruzamento há dois semáforos e em cada instante um deles tem de estar vermelho. Se este começar no instante 0, em que instante tem de começar o outro? ____ Escreve um teste que verifique todos os segundos de um ciclo.

<details><summary>Consultar dica</summary>

Não precisas de guardar a cor. Um só número diz tudo. Que operação da ficha 1 volta ao princípio ao fim de 70 segundos? Se este semáforo está verde no instante 0, em que ponto do ciclo tem de estar o outro?

<details><summary>Ver solução</summary>

```python
class Semaforo:
  """Um semáforo com um ciclo de verde, amarelo e vermelho."""
  VERDE = 30
  AMARELO = 5
  VERMELHO = 35

  def __init__(self, instante=0):
    self.instante = instante

  def passar(self, segundos):
    self.instante += segundos

  def cor(self):
    ciclo = self.VERDE + self.AMARELO + self.VERMELHO
    segundo = self.instante % ciclo
    if segundo < self.VERDE:
      return "verde"
    if segundo < self.VERDE + self.AMARELO:
      return "amarelo"
    return "vermelho"
```

```python
from semaforo import Semaforo


def test_fronteiras():
  casos = [
    (0, "verde"), (29, "verde"), (30, "amarelo"), (34, "amarelo"),
    (35, "vermelho"), (69, "vermelho"), (70, "verde"), (170, "amarelo"),
  ]
  for instante, cor in casos:
    assert Semaforo(instante).cor() == cor


def test_passar():
  semaforo = Semaforo()
  semaforo.passar(20)
  assert semaforo.cor() == "verde"
  semaforo.passar(20)
  assert semaforo.cor() == "vermelho"


def test_por_partes():
  for instante in range(70):
    a = Semaforo(instante)
    b = Semaforo(instante)
    a.passar(20)
    a.passar(25)
    b.passar(45)
    assert a.cor() == b.cor()


def test_cruzamento():
  a = Semaforo()
  b = Semaforo(35)
  for segundo in range(70):
    assert (a.cor() == "vermelho") != (b.cor() == "vermelho")
    a.passar(1)
    b.passar(1)
```

As durações são atributos de classe, porque são constantes comuns a todos.

O outro semáforo começa no instante 35, no início do vermelho. O verde e o amarelo de um duram os mesmos 35 segundos que o vermelho do outro. Só com 35 é que nunca estão os dois fora do vermelho.

Guardar só o instante evita estados impossíveis, como uma cor que não combina com o tempo.

</details>

</details>

### C. Procura os antepassados · 15 min

Um atributo pode apontar para outro objeto da mesma classe. Em `familia.py`, um ficheiro novo, escreve a classe `Pessoa`.

- `Pessoa(nome, mae, pai)` guarda os três atributos. A mãe e o pai são objetos `Pessoa`, ou `None` se não forem indicados.
- `antepassados()` devolve a lista das pessoas, uma geração de cada vez, a começar pela mais próxima. Vem primeiro a mãe e depois o pai. Os pais da mãe vêm antes dos pais do pai.
- Cada pessoa aparece uma só vez, no lugar mais próximo. Duas pessoas diferentes podem ter o mesmo nome.

Se dois primos tiverem um filho, que pessoas aparecem duas vezes na árvore dele? ____________________

Testa esse caso e o de uma avó e uma mãe com o mesmo nome.

<details><summary>Consultar dica</summary>

Uma geração de cada vez é a pesquisa em largura da ficha 18. Os vizinhos de uma pessoa são a mãe e o pai. O que fazes quando um deles é `None`? Para saberes se já viste alguém, compara o objeto ou o nome?

<details><summary>Ver solução</summary>

```python
from collections import deque


class Pessoa:
  """Uma pessoa com ligações à mãe e ao pai, quando são conhecidos."""

  def __init__(self, nome, mae=None, pai=None):
    self.nome = nome
    self.mae = mae
    self.pai = pai

  def __repr__(self):
    return f"Pessoa({repr(self.nome)})"

  def antepassados(self):
    """Devolve os antepassados, da geração mais próxima para a mais afastada."""
    encontrados = []
    fila = deque([self])
    while fila:
      pessoa = fila.popleft()
      for ascendente in [pessoa.mae, pessoa.pai]:
        if ascendente is not None and ascendente not in encontrados:
          encontrados.append(ascendente)
          fila.append(ascendente)
    return encontrados
```

```python
from familia import Pessoa


def test_por_geracoes():
  avo_materna = Pessoa("Rosa")
  avo_paterno = Pessoa("Joel")
  mae = Pessoa("Eva", mae=avo_materna)
  pai = Pessoa("Rui", pai=avo_paterno)
  filha = Pessoa("Ana", mae, pai)
  assert filha.antepassados() == [mae, pai, avo_materna, avo_paterno]


def test_sem_pais_conhecidos():
  assert Pessoa("Rosa").antepassados() == []


def test_filho_de_primos():
  avo = Pessoa("Rosa")
  irma = Pessoa("Eva", mae=avo)
  irmao = Pessoa("Rui", mae=avo)
  prima = Pessoa("Bia", mae=irma)
  primo = Pessoa("Gil", pai=irmao)
  filho = Pessoa("Ivo", prima, primo)
  assert filho.antepassados() == [prima, primo, irma, irmao, avo]


def test_mesmo_nome():
  avo = Pessoa("Eva")
  mae = Pessoa("Eva", mae=avo)
  assert Pessoa("Ana", mae).antepassados() == [mae, avo]
```

Aparecem duas vezes os avós que os primos têm em comum e os antepassados deles. Sem `not in encontrados`, a Rosa ficava repetida no terceiro teste.

Nesta classe, `==` e `in` só aceitam o mesmo objeto. Por isso, duas pessoas com o nome Eva contam como duas. Um conjunto de nomes perdia a avó.

O `__repr__` é curto de propósito. Se mostrasse a mãe e o pai, mostrava a família toda.

</details>

</details>
