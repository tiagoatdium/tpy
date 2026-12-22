# 20 · Métodos e encapsulamento

*Semana 10 · Aula B · 90 min*

A ficha 19 acabou com um drone a que qualquer programa podia dar 99 km de bateria. Hoje vais escrever classes que protegem os seus dados e que podes mudar por dentro sem estragar os programas que as usam.

Clica em **Começar**. Abre os ficheiros desta aula em `semana10/b`. Faz sempre a previsão antes de executar. Escreve os testes de cada exercício no seu próprio ficheiro `test_*.py` e clica no código desse ficheiro antes de usares **Ctrl+T**.

## 1. Protege a bateria do drone · 10 min

Um **invariante** de uma classe é uma frase verdadeira depois de cada método. No drone, `restam` está sempre entre 0 e `autonomia`. Executa `drone.py`. Que linha quebra o invariante? ____ Que chamada a `entregar` também o quebra? ____________________

Um nome começado por `_` avisa que o atributo é do interior da classe. Os outros são **públicos**. Com `@property` por cima, um método lê-se como um atributo, sem parênteses.

```python
  @property
  def restam(self):
    return self._restam
```

1. Junta esta **propriedade** e usa `self._restam` nos outros métodos.
2. `entregar` dá `ValueError` se a distância não for positiva ou se a bateria não chegar para ir e voltar. `Drone` também o dá com uma autonomia negativa.

Cria `d = Drone("Abelha", 20)` na consola.

| Instrução, pela ordem | Previsão | Valor ou erro |
| --- | --- | --- |
| `d.restam = 99` | | |
| `d.restam()` | | |
| `d._restam = 99` e `d.restam` | | |

Em `test_drone.py`, confirma o invariante depois de cada passo de uma sequência de entregas e cargas.

Que outro atributo público ainda deixa quebrá-lo? ____________________

<details><summary>Consultar dica</summary>

Experimenta uma distância grande e outra negativa. Em `__init__`, qual dos nomes guarda o valor, `restam` ou `_restam`? Para a última pergunta, relê o invariante. De que dois valores fala?

<details><summary>Ver solução</summary>

`d.restam = 99` quebra o invariante. `entregar(11)` também, porque restam -2 km. `entregar(-3)` dá 26 km a um drone de 20.

```python
class Drone:
  """Um drone de entregas. 0 <= restam <= autonomia."""
  CARGA = 5

  def __init__(self, nome, autonomia):
    if autonomia < 0:
      raise ValueError("a autonomia não pode ser negativa")
    self.nome = nome
    self._autonomia = autonomia
    self._restam = autonomia

  @property
  def autonomia(self):
    return self._autonomia

  @property
  def restam(self):
    return self._restam

  def entregar(self, distancia):
    """Gasta a bateria da ida e da volta. Dá ValueError se não for possível."""
    if distancia <= 0:
      raise ValueError("a distância tem de ser positiva")
    if 2 * distancia > self._restam:
      raise ValueError("a bateria não chega")
    self._restam -= 2 * distancia

  def carregar(self):
    """Carrega um pouco, sem passar da autonomia."""
    self._restam = min([self._restam + self.CARGA, self._autonomia])
```

```python
import pytest
from drone import Drone


def test_invariante():
  d = Drone("Abelha", 20)
  for distancia in [1, 4, 5, 6]:
    d.entregar(distancia)
    assert 0 <= d.restam <= d.autonomia
    d.carregar()
    assert 0 <= d.restam <= d.autonomia
  assert d.restam == 5


def test_recusa():
  d = Drone("Abelha", 20)
  for distancia in [11, 0, -3]:
    with pytest.raises(ValueError):
      d.entregar(distancia)
    assert d.restam == 20


def test_gasta_tudo():
  d = Drone("Abelha", 20)
  d.entregar(10)
  assert d.restam == 0


def test_autonomia_negativa():
  with pytest.raises(ValueError):
    Drone("Abelha", -1)
  assert Drone("Abelha", 0).restam == 0


def test_so_leitura():
  d = Drone("Abelha", 20)
  with pytest.raises(AttributeError):
    d.restam = 99
  with pytest.raises(AttributeError):
    d.autonomia = 5
  assert d.nome == "Abelha"
  assert (d.restam, d.autonomia) == (20, 20)
```

Na consola, `d.restam = 99` dá `AttributeError`. `d.restam()` dá `TypeError`, porque `d.restam` já é o número 20 e um número não se chama. `d._restam = 99` funciona e `d.restam` dá 99. O `_` é um acordo entre programadores e o Python não o impõe. Quem escreve `d._restam` fora da classe sabe que está a ir contra o aviso.

O outro atributo é `autonomia`. Com o drone cheio, `d.autonomia = 5` deixava 20 km numa bateria de 5. Por isso também passou a propriedade. `nome` não entra no invariante e pode ficar como estava.

</details>

</details>

## 2. Conta as pessoas que desapareceram · 10 min

O **contrato** de um método diz o que ele aceita, o que faz e como falha. O contrato de `passar`, em `barco.py`, é este. «Passa pessoas para outro barco. Se não for possível, dá `ValueError` e os dois barcos ficam como estavam.»

Os testes de `test_barco.py` passam. Executa `barco.py` e consulta os barcos na consola.

| Momento | `a.pessoas` | `b.pessoas` | Total |
| --- | --- | --- | --- |
| Antes de `passar` | | | |
| Depois do erro | | | |

1. O que ficou por verificar em `test_sem_lugares`? ____________________ Escreve um teste que falhe.
2. Trocar as duas linhas de `passar` resolve? ____ Dá um exemplo. ____________________
3. Corrige `passar`. O código de uma classe pode ler o interior de outro objeto da mesma classe.
4. `Barco(0)` e `entrar(-3)` funcionam e não deviam. Dá `ValueError` com menos de um lugar ou de uma pessoa, em todos os métodos. Testa.

<details><summary>Consultar dica</summary>

`sair` e `entrar` estão certos, cada um por si. O que já mudou quando `entrar` falha? Para a segunda pergunta, experimenta passar mais pessoas do que as que há em `a`. Que contas podes fazer antes de mexer nos barcos?

<details><summary>Ver solução</summary>

Antes há 8 e 3, 11 pessoas. Depois do erro há 6 e 3. As duas pessoas já saíram de `a` quando `b` as recusou.

O teste entregue só confirma que há um erro. Não olha para os barcos depois.

Trocar as linhas não resolve. Com 1 pessoa em `a`, `a.passar(b, 2)` punha duas em `b` e só depois falhava. Apareciam pessoas do nada, e os dois testes entregues continuavam a passar.

```python
class Barco:
  """Um barco com um número limitado de lugares. 0 <= pessoas <= lugares."""

  def __init__(self, lugares):
    if lugares < 1:
      raise ValueError("falta pelo menos um lugar")
    self._lugares = lugares
    self._pessoas = 0

  @property
  def pessoas(self):
    return self._pessoas

  def entrar(self, quantas):
    if quantas < 1:
      raise ValueError("falta pelo menos uma pessoa")
    if self._pessoas + quantas > self._lugares:
      raise ValueError("não há lugares")
    self._pessoas += quantas

  def sair(self, quantas):
    if quantas < 1:
      raise ValueError("falta pelo menos uma pessoa")
    if quantas > self._pessoas:
      raise ValueError("não há tantas pessoas")
    self._pessoas -= quantas

  def passar(self, outro, quantas):
    """Passa pessoas para outro barco. Se falhar, nenhum dos dois muda."""
    if outro._pessoas + quantas > outro._lugares:
      raise ValueError("não há lugares")
    self.sair(quantas)
    outro.entrar(quantas)
```

Junta estes testes aos dois que já tinhas.

```python
def test_falha_sem_mudar():
  a = Barco(10)
  b = Barco(4)
  a.entrar(8)
  b.entrar(3)
  for quantas in [2, 9, 0, -1]:
    with pytest.raises(ValueError):
      a.passar(b, quantas)
    assert (a.pessoas, b.pessoas) == (8, 3)


def test_mais_do_que_ha():
  a = Barco(10)
  b = Barco(4)
  a.entrar(1)
  with pytest.raises(ValueError):
    a.passar(b, 2)
  assert (a.pessoas, b.pessoas) == (1, 0)


def test_limites():
  a = Barco(4)
  a.entrar(3)
  a.entrar(1)
  with pytest.raises(ValueError):
    a.entrar(1)
  assert a.pessoas == 4
  a.sair(1)
  a.sair(3)
  assert a.pessoas == 0


def test_valores_impossiveis():
  with pytest.raises(ValueError):
    Barco(0)
  a = Barco(1)
  a.entrar(1)
  for quantas in [0, -3]:
    with pytest.raises(ValueError):
      a.entrar(quantas)
    with pytest.raises(ValueError):
      a.sair(quantas)
  assert a.pessoas == 1
```

A regra é verificar tudo e só depois alterar. `passar` faz primeiro a pergunta que `sair` não faz. Se `sair` falhar, ainda nada mudou. Se passar, `entrar` já não pode falhar.

`passar` lê `outro._lugares`. O outro barco é da mesma classe e o código da classe pode usar o interior.

</details>

</details>

## 3. Ensina um carrinho a dizer o tamanho · 10 min

`len(c)` chama o método `c.__len__()`. `x in c` chama `c.__contains__(x)`. Se os escreveres, a tua classe funciona com estas operações, como uma lista. Tens de devolver um inteiro no primeiro e um booleano no segundo.

Executa `carrinho.py`. O programa lê `c._precos`, que é do interior. Acrescenta à classe:

- `len(c)`, o número de produtos diferentes.
- `produto in c`.
- `c.total`, uma propriedade com a soma dos preços, em cêntimos.

Se guardasses o total noutro atributo, que invariante tinhas de manter? ____________________

Troca o último `print` por `print(len(c), "caneta" in c)`. O resultado devia ser `1 True` e é ____________. A função `oferecer` não mudou. O que se passa?

___

Corrige-a. Em `test_carrinho.py`, testa a classe e `oferecer`. Um teste com um carrinho que já tem um livro apanhava o erro? ____

<details><summary>Consultar dica</summary>

Os três resultados saem do dicionário que já existe. Para o erro, recorda o que vale uma lista vazia num `if`. Escreve `bool(c)` na consola com o carrinho vazio e com um produto. Que pergunta queria a função fazer sobre `carrinho`?

<details><summary>Ver solução</summary>

```python
class Carrinho:
  """Os produtos escolhidos e os seus preços, em cêntimos."""

  def __init__(self):
    self._precos = {}

  def __len__(self):
    return len(self._precos)

  def __contains__(self, produto):
    return produto in self._precos

  @property
  def total(self):
    return sum(self._precos.values())

  def juntar(self, produto, preco):
    self._precos[produto] = preco


def oferecer(carrinho=None):
  """Junta uma caneta grátis ao carrinho, ou a um novo, e devolve-o."""
  if carrinho is None:
    carrinho = Carrinho()
  carrinho.juntar("caneta", 0)
  return carrinho


if __name__ == "__main__":
  c = Carrinho()
  oferecer(c)
  print(len(c), "caneta" in c)
```

```python
from carrinho import Carrinho, oferecer


def test_carrinho():
  c = Carrinho()
  assert len(c) == 0
  assert c.total == 0
  c.juntar("livro", 1250)
  c.juntar("lápis", 80)
  assert len(c) == 2
  assert "livro" in c
  assert "caneta" not in c
  assert c.total == 1330


def test_oferecer_num_carrinho_vazio():
  c = Carrinho()
  assert oferecer(c) is c
  assert "caneta" in c


def test_oferecer_sem_carrinho():
  assert len(oferecer()) == 1
```

O programa mostrava `0 False`. Um objeto com `__len__` conta como falso quando o comprimento é 0, tal como uma lista vazia. `not carrinho` passou a ser verdadeiro para um carrinho vazio, e a caneta foi para outro, novo. Antes de escreveres `__len__`, o objeto contava sempre como verdadeiro.

A função queria saber se recebeu um carrinho. A pergunta certa é `carrinho is None`. Com um livro lá dentro, `not carrinho` é falso e o erro não aparece. É preciso testar com um carrinho vazio.

Um total guardado tinha de ser sempre igual à soma dos preços. Se o calculares a cada leitura, essa frase não pode deixar de ser verdade. Quem usa a classe escreve `c.total` nos dois casos.

</details>

</details>

## 4. Decide quando duas peças são iguais · 5 min

`x == y` chama `x.__eq__(y)`. Sem este método, só é igual o mesmo objeto. Numa peça de dominó, `Peca(2, 5)` e `Peca(5, 2)` são iguais, porque basta rodá-la.

Executa `domino.py` e preenche a segunda coluna. Depois escreve `__eq__(self, outra)`. Compara os números sem contar a ordem e devolve `False` se `outra` não for uma `Peca`. Executa outra vez.

| Expressão | Antes | Depois |
| --- | --- | --- |
| `Peca(5, 2) in mao` | | |
| `[Peca(1, 2)] == [Peca(2, 1)]` | | |
| `Peca(2, 5) == "2-5"` | | |
| `len({Peca(2, 5)})` | | |

Testa em `test_domino.py`. Inclui duas peças diferentes com um número em comum.

<details><summary>Consultar dica</summary>

`isinstance(x, Classe)` diz se `x` é dessa classe. Faz essa pergunta antes de leres `outra.a`. Como comparas dois pares de números sem contar a ordem? Uma função da ficha 9 ajuda.

<details><summary>Ver solução</summary>

```python
  def __eq__(self, outra):
    if not isinstance(outra, Peca):
      return False
    return sorted([self.a, self.b]) == sorted([outra.a, outra.b])
```

```python
from domino import Peca


def test_iguais():
  assert Peca(2, 5) == Peca(5, 2)
  assert Peca(5, 2) == Peca(2, 5)
  assert Peca(2, 5) == Peca(2, 5)
  assert Peca(5, 2) in [Peca(3, 3), Peca(2, 5)]


def test_diferentes():
  assert Peca(2, 5) != Peca(2, 4)
  assert Peca(2, 5) != Peca(5, 5)
  assert Peca(3, 4) != Peca(2, 5)


def test_outro_tipo():
  assert Peca(2, 5) != "2-5"
  assert Peca(2, 5) != 7
```

A segunda coluna tem `False`, `False`, `False` e `1`. A terceira tem `True`, `True`, `False` e `TypeError`.

O `in` e o `==` das listas comparam os elementos e passam a usar o teu método. `!=` também, com o resultado contrário.

Sem `isinstance`, a terceira expressão dava `AttributeError`, porque um texto não tem `a`.

Uma classe com `__eq__` deixa de poder entrar em conjuntos ou servir de chave num dicionário. Há maneira de o permitir, mas aqui uma lista chega.

</details>

</details>

## 5. Pesquisa num índice protegido · 10 min

`indice.py` traz a tua classe `Indice` e `test_indice.py` os testes dela. Têm de continuar a passar sem os alterares.

- O dicionário passa a estar em `_dados`. Como outros programas leem `indice.dados`, `dados` fica como propriedade e devolve uma cópia. Alterar o que ela devolve nunca altera o índice.
- `pesquisar(consulta)` devolve a lista dos números dos títulos com **todas** as palavras, por ordem crescente e sem repetições. As maiúsculas não importam. Sem palavras, devolve `[]`. Vai buscar os números a `self.linhas`.

Um colega escreveu `return self._dados.copy()` na propriedade. O teste dele faz `indice.dados.clear()`, volta a consultar o índice e passa. Que instrução ainda o estraga? ____________________

Escreve esse teste e corrige. Testa também `pesquisar`, com três consultas que apanhem erros diferentes.

Na ficha 12, `&=` estragava o índice. Aqui já não. Porquê?

___

<details><summary>Consultar dica</summary>

O dicionário tem conjuntos lá dentro. Quantos níveis copia `.copy()`? A ficha 10 tem uma função para copiar todos. Em `pesquisar`, recorda a função da ficha 12. O que devolve `linhas`, o conjunto guardado ou outro?

<details><summary>Ver solução</summary>

```python
import copy


class Indice:
  """Um índice invertido, de cada palavra para os números dos títulos."""

  def __init__(self):
    self._dados = {}

  @property
  def dados(self):
    """Uma cópia do dicionário, de cada palavra para os números."""
    return copy.deepcopy(self._dados)

  def adicionar(self, numero, titulo):
    """Acrescenta o número a cada palavra do título."""
    for palavra in titulo.lower().split():
      if palavra not in self._dados:
        self._dados[palavra] = set()
      self._dados[palavra].add(numero)

  def linhas(self, palavra):
    """Devolve um conjunto novo com os números dos títulos com a palavra."""
    return self._dados.get(palavra.lower(), set()).copy()

  def pesquisar(self, consulta):
    """Devolve, por ordem, os números dos títulos com todas as palavras."""
    palavras = consulta.split()
    if not palavras:
      return []
    resultado = self.linhas(palavras[0])
    for palavra in palavras[1:]:
      resultado &= self.linhas(palavra)
    return sorted(resultado)
```

Junta estes testes aos que já tinhas.

```python
def test_dados_sao_uma_copia():
  indice = Indice()
  indice.adicionar(7, "Rio")
  indice.dados.clear()
  assert indice.dados == {"rio": {7}}
  indice.dados["rio"].clear()
  assert indice.dados == {"rio": {7}}


def test_pesquisar():
  indice = Indice()
  indice.adicionar(40, "Sol e mar")
  indice.adicionar(9, "Mar de sol")
  indice.adicionar(3, "Mar de inverno")
  assert indice.pesquisar("SOL mar") == [9, 40]
  assert indice.pesquisar("mar mar") == [3, 9, 40]
  assert indice.pesquisar("mar lua") == []
  assert indice.pesquisar("lua mar") == []


def test_sem_palavras():
  indice = Indice()
  indice.adicionar(1, "Sol")
  assert indice.pesquisar("  ") == []
```

`indice.dados["rio"].clear()` ainda esvaziava o conjunto guardado. `.copy()` cria um dicionário novo, com setas para os mesmos conjuntos.

Aqui `&=` altera o conjunto que `linhas` devolveu, que é só teu. A cópia à saída, da ficha 19, protege também o código que está dentro da classe.

A consulta `"SOL mar"` apanha a falta de ordenação e a união em vez da interseção. Apanha também as maiúsculas, se leres `_dados` diretamente. `linhas` já trata delas. As que têm `lua` confirmam que uma palavra ausente elimina tudo, no início ou no fim.

`pesquisar` nem sabe que há um dicionário. Se um dia mudares o interior, só tens de mudar os métodos que usam `_dados`.

</details>

</details>

## 6. Troca o interior por cinco números · 10 min

Uma aplicação pode ter um milhão de avaliações. `avaliacoes.py` guarda-as todas numa lista. Só interessam a contagem e a média, e para isso chegam cinco números.

A **interface** é tudo o que se pode usar de fora, como os métodos e as propriedades. O interior pode mudar, se a interface cumprir os mesmos contratos.

1. Executa `test_avaliacoes.py`. Passam todos.
2. Muda o interior. Guarda só quantas avaliações há de cada número de estrelas. Os métodos mantêm o nome e os resultados.
3. Executa os testes. Um falha sem haver erro na classe. Qual? ____________________ Porquê? ____________________
4. Reescreve esse teste. Tem de passar com as duas versões da classe.

Um colega usa uma lista de cinco contagens e responde com `self._contagens[estrelas - 1]`. O que dá `quantas(0)` com duas avaliações de 5 estrelas? ____

Que pergunta sabia responder a lista antiga e a tua classe já não?

___

<details><summary>Consultar dica</summary>

Precisas de ir de cada número de estrelas para uma contagem. Que estrutura faz isso? O total de avaliações é a soma das contagens. Para a média, quanto valem três avaliações de 4 estrelas? Na lista do colega, que índice sai de `0 - 1`?

<details><summary>Ver solução</summary>

```python
class Avaliacoes:
  """As avaliações de uma aplicação, de 1 a 5 estrelas."""

  def __init__(self):
    self._contagens = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}

  def __len__(self):
    return sum(self._contagens.values())

  def juntar(self, estrelas):
    """Regista uma avaliação. Dá ValueError se não for 1, 2, 3, 4 ou 5."""
    if estrelas not in self._contagens:
      raise ValueError(f"{estrelas} não é de 1 a 5")
    self._contagens[estrelas] += 1

  def quantas(self, estrelas):
    """Diz quantas avaliações têm esse número de estrelas."""
    return self._contagens.get(estrelas, 0)

  def media(self):
    """Devolve a média ou None se não houver avaliações."""
    if len(self) == 0:
      return None
    soma = sum(estrelas * vezes for estrelas, vezes in self._contagens.items())
    return soma / len(self)
```

Falha `test_juntar`, com `AttributeError`. Lê `a._notas`, que é do interior e já não existe.

```python
def test_juntar():
  a = Avaliacoes()
  a.juntar(5)
  a.juntar(3)
  assert len(a) == 2
  assert (a.quantas(5), a.quantas(3)) == (1, 1)
```

Um teste que espreita o interior falha quando melhoras a classe. Os outros três só usam a interface e continuam a servir. Foram eles que te deixaram mudar o código sem receio.

A versão do colega dá 2. O índice -1 é o último da lista e são as avaliações de 5 estrelas. Não há mensagem, mas `test_quantas` apanha o erro. `quantas(6)` dava `IndexError`.

A lista guardava a ordem de chegada. Já não sabes qual foi a última avaliação nem se a aplicação está a melhorar. Mudar o interior só é seguro se o contrato não prometer o que perdeste.

</details>

</details>

## 7. Cria um quarto especial · 5 min

Uma suite é um quarto, mas a estadia custa mais 30 € de limpeza. `class Suite(Quarto):` cria uma classe que **herda** todos os métodos de `Quarto`. Um método com o mesmo nome **substitui** o herdado. Lá dentro, `super().custo(noites)` chama o de `Quarto`.

Em `hotel.py`, escreve `Suite` só com o método `custo`. Cria `s = Suite(9, 100)` e executa.

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `s.resumo(2)` | | |
| `isinstance(s, Quarto)` | | |
| `isinstance(q, Suite)` | | |
| `s.custo(0)` | | |

Com `return noites * self.preco + 30`, o que dava `s.custo(0)`? ____ Testa em `test_hotel.py`.

<details><summary>Consultar dica</summary>

`Suite` não precisa de `__init__`, porque também o herda. Em `resumo`, `self` é a suite. Qual dos dois métodos `custo` encontra o Python primeiro?

<details><summary>Ver solução</summary>

```python
class Suite(Quarto):
  """Um quarto com uma taxa de limpeza por estadia."""
  LIMPEZA = 30

  def custo(self, noites):
    return super().custo(noites) + self.LIMPEZA
```

```python
import pytest
from hotel import Quarto, Suite


def test_custo():
  assert Quarto(8, 60).custo(2) == 120
  assert Suite(9, 100).custo(1) == 130
  assert Suite(9, 100).custo(2) == 230


def test_resumo():
  assert Suite(9, 100).resumo(2) == "9: 230 €"


def test_sem_noites():
  for quarto in [Quarto(8, 60), Suite(9, 100)]:
    with pytest.raises(ValueError):
      quarto.custo(0)
```

Os valores são `'9: 230 €'`, `True`, `False` e `ValueError`. Uma suite é um quarto, mas um quarto qualquer não é uma suite.

`resumo` está escrito em `Quarto` e usa o `custo` da suite. O Python procura o método primeiro na classe do objeto e só depois na classe de que ela herda.

Com a conta copiada, `s.custo(0)` dava 30. `super()` aproveita também a validação. Quem sabe usar um `Quarto` tem de poder usar uma `Suite` sem surpresas.

</details>

</details>

## 8. Tira a lista de dentro da caderneta · 10 min

`Caderneta`, em `cromos.py`, herda de `list` para aproveitar `append`, `len` e `in`. O invariante é «nenhum número aparece duas vezes». Os testes de `test_cromos.py` passam.

Sem usares `colar`, escreve duas instruções diferentes que o quebrem. ____________________ ____________________

Herdar traz **todas** as operações, mesmo as que não queres. Muda a classe para **composição**. A caderneta deixa de herdar e passa a **ter** uma coleção num atributo privado. Escolhe a estrutura.

- `colar`, `len(c)` e `numero in c` dão o mesmo que antes. Os testes entregues não mudam.
- `colados()` devolve uma lista nova dos números, por ordem crescente.

Testa que `c.append(7)` já não existe e que alterar o resultado de `colados()` não muda a caderneta.

Usa herança quando podes dizer «é um» e tudo o que herdas faz sentido. Senão, usa composição.

| Classes | Herança ou composição? | Porquê? |
| --- | --- | --- |
| `Carro` e `Motor` | | |
| `Gato` e `Animal` | | |
| `Pilha` e `list` | | |

<details><summary>Consultar dica</summary>

Que métodos das listas acrescentam ou trocam valores? Nenhum deles passa por `colar`. Que estrutura nunca tem repetidos? Já escreveste `__len__` e `__contains__` no exercício 3. Na tabela, imagina que alguém retira o elemento do meio de uma pilha.

<details><summary>Ver solução</summary>

`c.append(7)`, `c += [7]`, `c.insert(0, 7)` e `c.extend([7])` põem um segundo 7. `Caderneta([7, 7])` já nasce com repetidos.

```python
class Caderneta:
  """Os números dos cromos colados, sem repetidos."""

  def __init__(self):
    self._numeros = set()

  def __len__(self):
    return len(self._numeros)

  def __contains__(self, numero):
    return numero in self._numeros

  def colar(self, numero):
    """Cola o cromo, se ainda faltar, e diz se o colou."""
    if numero in self._numeros:
      return False
    self._numeros.add(numero)
    return True

  def colados(self):
    """Devolve uma lista nova dos números, por ordem crescente."""
    return sorted(self._numeros)
```

Junta estes testes aos que já tinhas. O primeiro precisa de `import pytest`.

```python
def test_sem_append():
  c = Caderneta()
  c.colar(7)
  with pytest.raises(AttributeError):
    c.append(7)
  assert c.colados() == [7]


def test_colados():
  c = Caderneta()
  for numero in [12, 3, 40, 3]:
    c.colar(numero)
  assert c.colados() == [3, 12, 40]
  c.colados().append(99)
  assert c.colados() == [3, 12, 40]
```

Os testes entregues só usavam `colar`. Por isso passavam com uma classe que se deixava estragar.

Tiveste de escrever `__len__` e `__contains__`, que antes vinham de graça. Em troca, só entra um cromo por `colar`. Com um conjunto, nem um erro em `colar` podia criar repetidos.

Um carro tem um motor e não é um motor, logo é composição. Um gato é um animal, logo é herança. Uma pilha feita com `list` deixava retirar do meio, com `pop(0)` ou `remove`. Essa operação não faz sentido numa pilha e a composição é melhor.

</details>

</details>

## 9. Enche o inventário de um jogo · 20 min

Num jogo, o inventário tem um número fixo de espaços. Cada espaço leva objetos de um só nome, até 64. Assim, 65 pedras ocupam dois espaços.

Escreve a classe `Inventario` em `inventario.py`, um ficheiro novo.

- `Inventario(espacos)` começa vazio.
- `juntar(nome, quantidade)` acrescenta os objetos, se couberem todos.
- `gastar(nome, quantidade)` retira-os, se chegarem.
- `itens()` devolve um dicionário novo, de cada nome para a quantidade total. Só tem nomes com pelo menos um objeto.
- `len(inventario)` dá os espaços ocupados. Os objetos estão sempre arrumados no menor número de espaços.

Os espaços e as quantidades são sempre inteiros. Um valor menor do que 1, ou um pedido que não se possa cumprir, dá `ValueError` e deixa tudo como estava. `"Pau"` e `"pau"` são nomes diferentes.

Segue no papel um `Inventario(2)`.

| Chamada, pela ordem | `itens()` | `len` |
| --- | --- | --- |
| `juntar("pedra", 60)` | | |
| `juntar("pau", 3)` | | |
| `juntar("pedra", 5)` | | |
| `juntar("pedra", 4)` | | |
| `gastar("pau", 3)` | | |
| `juntar("pedra", 64)` | | |

Escreve o invariante. ____________________________________

Escolhe o interior e escreve os testes, só com a interface.

- [ ] Testei os limites, um nome que acaba e o inventário depois de cada falha.

<details><summary>Consultar dica</summary>

Não precisas de guardar os espaços um a um. O que é que as outras respostas permitem calcular? `ceil`, de `math`, arredonda para cima. Antes de juntares, faz as contas a como o inventário **ficaria**. Que espaços já são desse nome? Quando um nome chega a 0, o que tem de acontecer no dicionário?

<details><summary>Ver solução</summary>

As linhas da tabela são estas. A terceira chamada dá `ValueError`, porque 65 pedras e 3 paus precisam de três espaços.

```text
{'pedra': 60}             1
{'pedra': 60, 'pau': 3}   2
{'pedra': 60, 'pau': 3}   2
{'pedra': 64, 'pau': 3}   2
{'pedra': 64}             1
{'pedra': 128}            2
```

O invariante pode ser «os espaços ocupados nunca passam dos que existem e cada nome guardado tem pelo menos um objeto».

```python
from math import ceil

MAXIMO = 64


def espacos_para(quantidade):
  """Diz quantos espaços ocupam esses objetos, todos com o mesmo nome."""
  return ceil(quantidade / MAXIMO)


class Inventario:
  """Os objetos de um jogador, num número fixo de espaços."""

  def __init__(self, espacos):
    if espacos < 1:
      raise ValueError("falta pelo menos um espaço")
    self._espacos = espacos
    self._itens = {}

  def __len__(self):
    return sum(espacos_para(quantidade) for quantidade in self._itens.values())

  def itens(self):
    """Devolve um dicionário novo, de cada nome para a quantidade."""
    return self._itens.copy()

  def juntar(self, nome, quantidade):
    """Acrescenta os objetos. Se não couberem todos, dá ValueError."""
    if quantidade < 1:
      raise ValueError("falta pelo menos um objeto")
    antes = self._itens.get(nome, 0)
    depois = antes + quantidade
    if len(self) - espacos_para(antes) + espacos_para(depois) > self._espacos:
      raise ValueError(f"não cabem {quantidade} de {nome}")
    self._itens[nome] = depois

  def gastar(self, nome, quantidade):
    """Retira os objetos. Se não chegarem, dá ValueError."""
    if quantidade < 1:
      raise ValueError("falta pelo menos um objeto")
    antes = self._itens.get(nome, 0)
    if quantidade > antes:
      raise ValueError(f"só há {antes} de {nome}")
    if quantidade == antes:
      del self._itens[nome]
    else:
      self._itens[nome] = antes - quantidade
```

```python
import pytest
from inventario import Inventario


def test_sequencia():
  i = Inventario(2)
  i.juntar("pedra", 60)
  i.juntar("pau", 3)
  assert (i.itens(), len(i)) == ({"pedra": 60, "pau": 3}, 2)
  with pytest.raises(ValueError):
    i.juntar("pedra", 5)
  assert (i.itens(), len(i)) == ({"pedra": 60, "pau": 3}, 2)
  i.juntar("pedra", 4)
  assert (i.itens(), len(i)) == ({"pedra": 64, "pau": 3}, 2)
  i.gastar("pau", 3)
  assert (i.itens(), len(i)) == ({"pedra": 64}, 1)
  i.juntar("pedra", 64)
  assert (i.itens(), len(i)) == ({"pedra": 128}, 2)


def test_muitos_de_uma_vez():
  i = Inventario(2)
  with pytest.raises(ValueError):
    i.juntar("pedra", 129)
  assert (i.itens(), len(i)) == ({}, 0)
  i.juntar("pedra", 128)
  i.gastar("pedra", 64)
  assert (i.itens(), len(i)) == ({"pedra": 64}, 1)


def test_gastar_a_mais():
  i = Inventario(1)
  i.juntar("pau", 3)
  for nome, quantidade in [("pau", 4), ("pedra", 1), ("Pau", 1)]:
    with pytest.raises(ValueError):
      i.gastar(nome, quantidade)
    assert i.itens() == {"pau": 3}


def test_valores_impossiveis():
  with pytest.raises(ValueError):
    Inventario(0)
  i = Inventario(1)
  i.juntar("pau", 3)
  for quantidade in [0, -1]:
    with pytest.raises(ValueError):
      i.juntar("pau", quantidade)
    with pytest.raises(ValueError):
      i.gastar("pau", quantidade)
    assert i.itens() == {"pau": 3}


def test_um_de_cada_vez():
  i = Inventario(1)
  i.juntar("pau", 1)
  assert i.itens() == {"pau": 1}
  i.gastar("pau", 1)
  assert i.itens() == {}


def test_copia():
  i = Inventario(1)
  i.itens()["ouro"] = 99
  assert i.itens() == {}
```

A classe guarda só as quantidades e calcula os espaços. Nunca podem ficar em desacordo. Aqui `.copy()` chega, porque os valores são inteiros. No índice eram conjuntos.

Se só perguntasses `len(self) == self._espacos`, a terceira chamada era recusada, mas a quarta também, e 4 pedras cabiam no espaço que já estava aberto. O `del` cumpre a promessa de `itens()`. Sem ele, ficava `'pau': 0` no dicionário e `len` continuava certo. Um teste só com `len` não dava por isso.

Os testes não leem `_itens`. Podes trocar o interior por uma lista de espaços e correr os mesmos testes.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Valida uma atribuição · 10 min

`coluna.py` tem uma coluna de som. Muitos programas já escrevem `c.volume += 30`. O volume tem de ficar entre 0 e 100, mas esses programas não podem mudar. Um segundo método, logo a seguir à propriedade, corre em cada atribuição.

```python
  @volume.setter
  def volume(self, valor):
    self._volume = valor
```

1. Faz de `volume` uma propriedade e dá `ValueError` fora dos limites. `Coluna(120)` também tem de falhar.
2. Em `test_coluna.py`, testa os limites e uma atribuição recusada.

Um colega escreveu `self.volume = valor` dentro do segundo método. O que acontece? ____________________

O drone do exercício 1 não precisou disto. Porquê?

___

<details><summary>Consultar dica</summary>

Em `c.volume += 30` há uma leitura e uma atribuição. Que método corre em cada uma? Dentro de `__init__`, escolhe entre `self.volume` e `self._volume`. Só uma das formas passa pela validação.

<details><summary>Ver solução</summary>

```python
class Coluna:
  """Uma coluna de som. 0 <= volume <= 100."""

  def __init__(self, volume):
    self.volume = volume

  @property
  def volume(self):
    return self._volume

  @volume.setter
  def volume(self, valor):
    if not 0 <= valor <= 100:
      raise ValueError(f"{valor} não está entre 0 e 100")
    self._volume = valor
```

```python
import pytest
from coluna import Coluna


def test_limites():
  assert Coluna(0).volume == 0
  assert Coluna(100).volume == 100
  for valor in [-1, 101]:
    with pytest.raises(ValueError):
      Coluna(valor)


def test_atribuicao():
  c = Coluna(80)
  with pytest.raises(ValueError):
    c.volume += 30
  assert c.volume == 80
  c.volume -= 30
  assert c.volume == 50
```

`__init__` escreve `self.volume`, sem `_`, para a validação também correr ao criar o objeto.

Com `self.volume = valor` lá dentro, a atribuição volta a chamar o mesmo método, que volta a atribuir. Acaba em `RecursionError`, como as funções sem caso base da ficha 17.

A bateria do drone só muda por entregas e cargas. Ninguém tem de lhe atribuir um valor. Escreve este segundo método apenas quando a atribuição fizer parte do contrato.

</details>

</details>

### B. Desconfia de um quadrado · 10 min

Na matemática, um quadrado é um retângulo. Em `formas.py`, `Quadrado` herda de `Retangulo`. O invariante do quadrado é «a largura e a altura são iguais».

1. Que chamada a um método herdado o quebra? ____________________
2. Escreve a função `aumento(forma, pixeis)`. Alarga a forma e devolve quanto cresceu a área.
3. Corrige o quadrado substituindo `alargar`, para mudar os dois lados. Com 10 de altura, alargar 5 píxeis devia aumentar a área em ____. Quanto dá `aumento(Quadrado(10), 5)`? ____
4. Que frase do contrato de `alargar` deixou de se cumprir? ____________________

Escreve um `Quadrado` sem herança, com `lado` só de leitura, `area()` e `crescer(pixeis)`. Testa-o em `test_formas.py`.

<details><summary>Consultar dica</summary>

Lê a docstring de `alargar`. Tem duas frases. Quem escreve `aumento` conta com as duas. O quadrado pode ter um método com outro nome e outro contrato.

<details><summary>Ver solução</summary>

`Quadrado(10).alargar(5)` deixa 15 por 10.

```python
def aumento(forma, pixeis):
  """Alarga a forma e devolve quanto cresceu a área."""
  antes = forma.area()
  forma.alargar(pixeis)
  return forma.area() - antes
```

Este `alargar`, dentro de `Quadrado`, cumpre o invariante e quebra o contrato.

```python
  def alargar(self, pixeis):
    self.largura += pixeis
    self.altura += pixeis
```

A área devia crescer 50 e cresce 125. A docstring diz «A altura fica igual» e deixou de ser verdade. O invariante de um e o contrato do outro não se podem cumprir ao mesmo tempo. O problema está na herança.

```python
class Quadrado:
  """Um quadrado, com um só lado guardado."""

  def __init__(self, lado):
    self._lado = lado

  @property
  def lado(self):
    return self._lado

  def area(self):
    return self._lado * self._lado

  def crescer(self, pixeis):
    """Aumenta o lado."""
    self._lado += pixeis
```

```python
import pytest
from formas import Quadrado, Retangulo, aumento


def test_aumento():
  r = Retangulo(20, 10)
  assert aumento(r, 5) == 50
  assert (r.largura, r.altura) == (25, 10)


def test_crescer():
  q = Quadrado(10)
  assert (q.lado, q.area()) == (10, 100)
  q.crescer(5)
  assert (q.lado, q.area()) == (15, 225)


def test_so_leitura():
  q = Quadrado(10)
  with pytest.raises(AttributeError):
    q.lado = 3
  assert q.lado == 10
```

Com um só lado guardado, a largura e a altura não podem ser diferentes. «É um» só chega para herdar se todas as promessas da classe de cima continuarem verdadeiras.

</details>

</details>

### C. Soma frações sem arredondar · 15 min

`0.1 + 0.2` não dá exatamente `0.3`. Com frações, dá. Em `fracao.py`, um ficheiro novo, escreve a classe `Fracao`.

- `Fracao(numerador, denominador)` recebe dois inteiros. Dá `ValueError` se o denominador for 0.
- Depois de criada, a fração está simplificada e o denominador é positivo. `Fracao(2, -4)` guarda -1 e 2. O zero guarda-se como 0 e 1.
- `numerador` e `denominador` são só de leitura.
- `a == b` diz se as frações têm o mesmo valor. Comparar com outro tipo dá `False`.
- `a.somar(b)` devolve uma fração nova.
- `str(a)` dá, por exemplo, `"3/4"`. Um inteiro também leva denominador, como `"2/1"`.

`gcd`, do módulo `math`, dá o máximo divisor comum e nunca é negativo.

Com o invariante cumprido, o que basta comparar em `__eq__`? ____________________ Em `test_fracao.py`, inclui sinais negativos, o zero e a soma de `1/10` com `2/10`.

<details><summary>Consultar dica</summary>

Trata de tudo em `__init__` e os outros métodos ficam curtos. Por que número divides as duas partes? Se o denominador for negativo, o que fazes aos dois sinais? Em `somar`, não precisas de simplificar. Quem o faz por ti?

<details><summary>Ver solução</summary>

```python
from math import gcd


class Fracao:
  """Uma fração simplificada, com denominador positivo."""

  def __init__(self, numerador, denominador):
    if denominador == 0:
      raise ValueError("o denominador não pode ser 0")
    divisor = gcd(numerador, denominador)
    if denominador < 0:
      divisor = -divisor
    self._numerador = numerador // divisor
    self._denominador = denominador // divisor

  @property
  def numerador(self):
    return self._numerador

  @property
  def denominador(self):
    return self._denominador

  def __eq__(self, outra):
    if not isinstance(outra, Fracao):
      return False
    mesmo_numerador = self._numerador == outra._numerador
    return mesmo_numerador and self._denominador == outra._denominador

  def __str__(self):
    return f"{self._numerador}/{self._denominador}"

  def somar(self, outra):
    """Devolve uma fração nova com a soma."""
    numerador = self._numerador * outra._denominador + outra._numerador * self._denominador
    return Fracao(numerador, self._denominador * outra._denominador)
```

```python
import pytest
from fracao import Fracao


def test_simplifica():
  casos = [
    (6, 8, "3/4"), (2, -4, "-1/2"), (-2, -4, "1/2"),
    (0, -5, "0/1"), (4, 2, "2/1"),
  ]
  for numerador, denominador, texto in casos:
    assert str(Fracao(numerador, denominador)) == texto


def test_iguais():
  assert Fracao(1, 2) == Fracao(-3, -6)
  assert Fracao(1, 2) != Fracao(1, 3)
  assert Fracao(1, 2) != Fracao(3, 2)
  assert Fracao(1, 2) != 0.5


def test_somar():
  a = Fracao(1, 10)
  assert a.somar(Fracao(2, 10)) == Fracao(3, 10)
  assert a.somar(Fracao(-1, 10)) == Fracao(0, 1)
  assert Fracao(1, 2).somar(Fracao(1, 3)) == Fracao(5, 6)
  assert str(a) == "1/10"


def test_denominador_zero():
  with pytest.raises(ValueError):
    Fracao(1, 0)


def test_so_leitura():
  a = Fracao(3, 4)
  assert (a.numerador, a.denominador) == (3, 4)
  with pytest.raises(AttributeError):
    a.denominador = 0
```

Basta comparar os dois números. Cada valor só tem uma forma simplificada com denominador positivo. Sem esse invariante, `1/2` e `2/4` davam `False`.

O trabalho está todo em `__init__`. `somar` cria a fração e ela simplifica-se sozinha. Como ninguém muda uma fração depois de criada, podes usá-la em vários sítios sem copiar.

</details>

</details>
