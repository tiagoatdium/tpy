# 06 · Cadeias de caracteres e validação de texto

*Semana 03 · Aula B · 90 min*

O `input` devolve sempre texto e quem escreve engana-se. Hoje vais cortar, procurar e validar texto antes de o usares.

Clica em **Começar**. Abre os ficheiros desta aula em `semana03/b`. Faz sempre a previsão antes de executar. Cada exercício com testes tem o seu próprio ficheiro `test_*.py`. Clica no código desse ficheiro antes de usares **Ctrl+T**, para não correres os testes dos outros exercícios.

## 1. Conta a partir do zero · 5 min

Cada caráter de um texto tem um **índice**. O primeiro é 0. Os índices negativos contam a partir do fim e o último é -1. `len` dá o número de caracteres. `a in b` diz se o texto `b` contém o texto `a`.

```python
>>> palavra = "teclado"
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `palavra[1]` | | |
| `palavra[len(palavra)]` | | |
| `"tecla" in palavra` | | |
| `palavra == "tecla"` | | |
| `int(str(2 ** 10)[-1]) + 1` | | |

Escreve uma expressão com `len` que dê o último caráter de `palavra`. ____________________

<details><summary>Consultar dica</summary>

Numera as sete letras no papel, a começar em 0. Que número ficou na última? Na última linha da tabela, começa pela potência.

<details><summary>Ver solução</summary>

Os resultados são `'e'`, `IndexError`, `True`, `False` e `5`. O texto tem 7 caracteres e o último índice é 6. Por isso, `palavra[7]` não existe. `in` procura uma parte do texto e `==` compara o texto inteiro.

`2 ** 10` é 1024. Em texto, o último caráter é `"4"`, que `int` converte em 4.

```python
>>> palavra[len(palavra) - 1]
```

A consola mostra `'o'`, tal como `palavra[-1]`.

</details>

</details>

## 2. Esconde parte de um número · 10 min

A **fatia** `texto[a:b]` começa no índice `a` e termina **antes** de `b`. Sem `a`, começa no início. Sem `b`, vai até ao fim. `*` repete um texto.

```python
>>> data = "2026-12-22"
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `data[5:7]` | | |
| `data[8:99]` | | |
| `data[10]` | | |
| `data[10:]` | | |
| `"-" * 3 + "+" * -3` | | |

Com três fatias e `+`, escreve uma expressão que transforme `data` em `"22/12/2026"`. ______________________________

Num ficheiro novo, `telemovel.py`, escreve `esconder(numero)`. Troca por `*` todos os caracteres menos os últimos quatro. `"912345678"` passa a `"*****5678"`. Um texto com quatro caracteres ou menos fica todo escondido.

Escreve primeiro os testes, em `test_telemovel.py`. Inclui os dois lados da fronteira e o texto vazio.

Se te esqueceres dos textos curtos, o que mostra a função para `"123"`? Porquê?

___

<details><summary>Consultar dica</summary>

Quantos asteriscos precisas para 9 caracteres? E para `n`? Os últimos quatro caracteres são uma fatia que começa num índice negativo e não tem fim.

<details><summary>Ver solução</summary>

As expressões dão `'12'`, `'22'`, `IndexError`, `''` e `'---'`. Uma fatia pode passar do fim ou ficar vazia. Um índice isolado tem de existir. Repetir um texto um número negativo de vezes dá um texto vazio. Para trocar a ordem da data, usa `data[8:] + "/" + data[5:7] + "/" + data[:4]`.

```python
def esconder(numero):
  """Devolve o número com asteriscos, menos os últimos quatro caracteres."""
  if len(numero) <= 4:
    return "*" * len(numero)
  return "*" * (len(numero) - 4) + numero[-4:]
```

```python
from telemovel import esconder


def test_telemovel():
  assert esconder("912345678") == "*****5678"


def test_quatro_caracteres():
  assert esconder("1234") == "****"


def test_cinco_caracteres():
  assert esconder("12345") == "*2345"


def test_vazio():
  assert esconder("") == ""
```

Sem o `if`, `"123"` aparece inteiro. O número de asteriscos seria -1 e a fatia `numero[-4:]` devolve os caracteres que houver. O teste dos nove algarismos passa na mesma.

</details>

</details>

## 3. Descobre por que nada mudou · 10 min

Um **método** é uma função chamada com um ponto a seguir a um valor. `upper` e `lower` mudam para maiúsculas e minúsculas, `strip` retira os espaços das pontas e `replace` troca um texto por outro. Podes encadear chamadas, como em `nome.strip().upper()`.

```python
>>> nome = " Eva Luz "
```

| Instrução | Previsão | Valor ou erro |
| --- | --- | --- |
| `nome.strip().upper()` | | |
| `nome` | | |
| `nome[1] = "A"` | | |
| `"copy.py".replace("py", "txt")` | | |

Um texto nunca muda. Os métodos devolvem um texto **novo**.

1. `lampada.py` deve acender a luz só com o comando `ligar`. Corre `test_lampada.py` com **Ctrl+T**, explica a falha e corrige a função.
2. Os quatro testes passam. Com outro comando, a luz ainda acende quando não devia. Descobre-o, escreve o teste e corrige.

Por que passava o teste dos espaços na versão inicial?

___

<details><summary>Consultar dica</summary>

O que acontece ao texto que `comando.lower()` devolve? Recorda os pontos do jogador da ficha 3. No passo 2, procura uma palavra que contenha `ligar` e signifique o contrário.

<details><summary>Ver solução</summary>

Os resultados são `'EVA LUZ'`, `' Eva Luz '`, `TypeError` e `'cotxt.txt'`. `strip` conserva o espaço do meio, `replace` troca todas as ocorrências e não podes atribuir um valor a um caráter de um texto.

A função calculava os textos novos e não os guardava. Depois dessa correção, `desligar` ainda acende a luz, porque contém `ligar`. É preciso comparar o texto inteiro.

```python
def liga(comando):
  """Diz se o comando é ligar. Ignora maiúsculas e espaços nas pontas."""
  comando = comando.strip().lower()
  return comando == "ligar"
```

```python
def test_desligar():
  assert not liga("desligar")
```

O teste dos espaços passava porque `"  ligar "` também contém `ligar`. O `in` escondia o erro do `strip`.

</details>

</details>

## 4. Escreve caminhos do Windows · 5 min

Num texto, `\` inicia um **escape**. `\n` muda de linha, `\t` avança como a tecla Tab, `\\` é uma barra e `\"` são aspas. Um `r` antes das aspas desliga os escapes. Entre apóstrofos, podes usar aspas sem `\`.

Executa `caminho.py`. Que letras desapareceram? ____ Na consola, `caminho` parece certo, porque ela mostra o texto como se escreve no código.

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `len("\n")` | | |
| `len(r"\n")` | | |
| `"C:\Users"` | | |

Corrige o caminho de duas maneiras. Mostra também `O "teste.txt" está em C:\novo`.

<details><summary>Consultar dica</summary>

Procura as letras que ficaram coladas a uma `\`. Conta à mão os caracteres do caminho. O programa corrigido tem de dar esse número nas duas versões.

<details><summary>Ver solução</summary>

Desapareceram o `n` de `novo` e o `t` de `teste`. O programa inicial muda de linha depois de `C:` e indica 15 caracteres, porque o `\n` e o `\t` contam como um caráter cada. O caminho certo tem 17.

```python
caminho = "C:\\novo\\teste.txt"
caminho = r"C:\novo\teste.txt"
print("Caminho", caminho)
print("Caracteres", len(caminho))
print('O "teste.txt" está em C:\\novo')
```

As duas primeiras linhas criam o mesmo texto. Basta uma. Na tabela obténs `1`, `2` e `SyntaxError`, porque `\U` inicia um escape que espera mais oito caracteres.

</details>

</details>

## 5. Extrai partes com find · 10 min

`find` devolve o índice da primeira ocorrência de um texto e `rfind` o da última. Sem ocorrências, devolvem -1. `count` conta as ocorrências.

Executa `partes.py` com **Ctrl+R** e usa a função na consola.

| Chamada | Previsão | Resultado |
| --- | --- | --- |
| `utilizador("ana@exemplo.pt")` | | |
| `utilizador("@exemplo.pt")` | | |
| `utilizador("ana.exemplo.pt")` | | |

Por que motivo a última chamada não deu erro? ______________________________

1. Corrige a função. Se não houver **exatamente uma** arroba, devolve `""`.
2. Acrescenta `extensao(ficheiro)`, que devolve em minúsculas o que está depois do **último** ponto. Sem ponto, devolve `""`. Um ponto no primeiro caráter, como em `.config`, não conta.
3. Em `test_partes.py`, testa as duas correções de `utilizador`. Para `extensao`, usa um ponto ausente, no início, no fim e repetido.

Escolhe um dos teus testes. Que erro revela?

___

<details><summary>Consultar dica</summary>

Substitui `find` pelo valor que devolve e lê a fatia. Que caráter tem o índice -1? Antes de cortar em `extensao`, decide o que significam as posições -1 e 0.

<details><summary>Ver solução</summary>

As chamadas dão `'ana'`, `''` e `'ana.exemplo.p'`. Sem arroba, a fatia é `endereco[:-1]`. O índice -1 existe e o último caráter desaparece sem aviso.

```python
def utilizador(endereco):
  """Devolve o que está antes da arroba de um endereço de correio."""
  if endereco.count("@") != 1:
    return ""
  return endereco[:endereco.find("@")]


def extensao(ficheiro):
  """Devolve a extensão em minúsculas, sem o ponto."""
  posicao = ficheiro.rfind(".")
  if posicao <= 0:
    return ""
  return ficheiro[posicao + 1:].lower()
```

```python
from partes import extensao, utilizador


def test_uma_arroba():
  assert utilizador("ana@exemplo.pt") == "ana"


def test_sem_arroba():
  assert utilizador("ana.exemplo.pt") == ""


def test_duas_arrobas():
  assert utilizador("ana@rui@exemplo.pt") == ""


def test_varios_pontos():
  assert extensao("copia.tar.GZ") == "gz"


def test_nome_curto():
  assert extensao("a.py") == "py"


def test_sem_ponto():
  assert extensao("LEIAME") == ""


def test_ponto_inicial():
  assert extensao(".config") == ""


def test_ponto_final():
  assert extensao("notas.") == ""
```

O nome com dois pontos falha se usares `find`. `LEIAME` revela a falta do caso -1, porque `ficheiro[-1 + 1:]` é o texto inteiro.

</details>

</details>

## 6. Procura nomes mal classificados · 10 min

O repositório da turma só aceita nomes que cumpram **todas** estas regras.

- Têm pelo menos um caráter antes de `.py`.
- Terminam em `.py`, sem distinguir maiúsculas de minúsculas.
- Não começam por ponto nem contêm espaços.

`valido`, em `nomes.py`, passa nos quatro testes de `test_nomes.py`. Mesmo assim, erra de três formas. Encontra um nome para cada uma.

| O que faz a função | Nome | Devia devolver |
| --- | --- | --- |
| Para com um erro | | |
| Aceita um nome proibido | | |
| Recusa um nome permitido | | |

1. Transforma a tabela em testes e vê-os falhar.
2. Reescreve a função. `startswith` e `endswith` dizem se um texto começa ou acaba por outro.

Uma destas três regras não precisa de código próprio. Qual é e porquê?

___

<details><summary>Consultar dica</summary>

Lê uma condição de cada vez. Que texto não tem índice 0? Onde pode estar `.py` sem ser no fim? Que diferença faz escrever `.PY`?

<details><summary>Ver solução</summary>

Três nomes possíveis são `""`, que dá `IndexError`, `"a.py.txt"`, aceite por engano, e `"A.PY"`, recusado por engano. Só o último devia dar `True`.

```python
def test_vazio():
  assert not valido("")


def test_py_no_meio():
  assert not valido("a.py.txt")


def test_extensao_em_maiusculas():
  assert valido("A.PY")
```

```python
def valido(nome):
  """Diz se o nome cumpre as três regras."""
  if nome.startswith(".") or " " in nome:
    return False
  return nome.lower().endswith(".py")
```

`"".startswith(".")` dá `False` sem erro. Também podias manter o índice e escrever `len(nome) > 0 and nome[0] != "."`. Com o texto vazio, o curto-circuito do `and` evita o índice.

A primeira regra já está garantida. Um nome que acaba em `.py` e não começa por ponto tem de ter outro caráter antes.

</details>

</details>

## 7. Verifica antes de converter · 10 min

`isdigit` diz se um texto só tem algarismos e `isalnum` se só tem letras e algarismos. `<` compara dois textos caráter a caráter. Os algarismos vêm antes das maiúsculas e estas antes das minúsculas.

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `"-5".isdigit()` | | |
| `"3.5".isdigit()` | | |
| `"".isdigit()` | | |
| `"ana_7".isalnum()` | | |
| `"10" < "9"` | | |
| `"Zara" < "ana"` | | |

Numa rede, a **porta** é o número que identifica um programa de um servidor. Em `porta.py`, escreve `porta_valida(texto)`, que aceita inteiros de 1024 a 65535, e um programa que lê a porta. Se a resposta não servir, mostra uma mensagem em vez de um `ValueError`.

```text
Porta? oito
Escreve um inteiro de 1024 a 65535.
```

Em `test_porta.py`, testa os limites e três entradas erradas por razões diferentes.

Alguém escreveu `"1024" <= texto <= "65535"`. Que porta certa recusa? ____ Que número errado aceita? ____

<details><summary>Consultar dica</summary>

`int` só pode correr depois de `isdigit` dar `True`. Que operador da ficha 5 não avalia a segunda condição quando a primeira é falsa? Na última pergunta, compara só o primeiro algarismo.

<details><summary>Ver solução</summary>

Os quatro primeiros resultados são `False` e os dois últimos são `True`. O sinal, o ponto e o `_` não são algarismos nem letras e um texto vazio não tem nenhum. `"1"` vem antes de `"9"`, por isso `"10"` é menor do que `"9"`.

```python
def porta_valida(texto):
  """Diz se o texto é um inteiro de 1024 a 65535."""
  return texto.isdigit() and 1024 <= int(texto) <= 65535


if __name__ == "__main__":
  texto = input("Porta? ").strip()
  if porta_valida(texto):
    print(f"A ligar à porta {int(texto)}")
  else:
    print("Escreve um inteiro de 1024 a 65535.")
```

```python
from porta import porta_valida


def test_limites_validos():
  assert porta_valida("1024")
  assert porta_valida("65535")


def test_abaixo_do_limite():
  assert not porta_valida("1023")


def test_acima_do_limite():
  assert not porta_valida("65536")


def test_letras():
  assert not porta_valida("oito")


def test_vazio():
  assert not porta_valida("")


def test_negativo():
  assert not porta_valida("-2000")
```

Se trocares as duas condições, `int("oito")` corre primeiro e dá `ValueError`. A comparação entre textos recusa `"8080"` e aceita `"3"`.

`isdigit` também aceita símbolos raros, como `²`, que `int` não converte. O método `isdecimal` recusa-os.

</details>

</details>

## 8. Estraga a tua função · 10 min

Uma fatia pode ter um terceiro número, o **passo**. `"Pvyatzhioon!"[::2]` escolhe um caráter em cada dois. Que palavra obténs se começares no índice 1? ________ Com passo -1, o texto fica invertido.

Um palíndromo lê-se da mesma forma nos dois sentidos, sem contar espaços nem maiúsculas. `"A mala nada na lama"` é um palíndromo. Escreve `palindromo(frase)` em `palindromos.py` e os testes em `test_palindromos.py`.

Depois estraga a função de três maneiras, uma de cada vez. Cada uma tem de fazer falhar **um só** teste. Se falharem dois ou nenhum, muda os testes. No fim, repõe a função certa.

| Função estragada | Frase do teste que falhou |
| --- | --- |
| Só retira os espaços das pontas | |
| Distingue maiúsculas de minúsculas | |
| Compara apenas o primeiro e o último caráter | |

<details><summary>Consultar dica</summary>

Prepara uma versão da frase sem espaços e em minúsculas e só depois a compara com a invertida. A frase do enunciado tem espaços e uma maiúscula. Por isso falha em duas das versões estragadas. Separa os dois problemas.

<details><summary>Ver solução</summary>

`"Pvyatzhioon!"[1::2]` dá `'vazio!'`. Os outros caracteres formam `'Python'`.

```python
def palindromo(frase):
  """Diz se a frase se lê da mesma forma nos dois sentidos."""
  limpa = frase.replace(" ", "").lower()
  return limpa == limpa[::-1]
```

```python
from palindromos import palindromo


def test_so_espacos():
  assert palindromo("a mala nada na lama")


def test_so_maiusculas():
  assert palindromo("Ana")


def test_extremos_iguais():
  assert not palindromo("radiar")
```

Trocar `replace(" ", "")` por `strip()` só faz falhar o primeiro teste. Sem `lower()`, só falha o segundo. Com `return limpa[0] == limpa[-1]`, só falha o terceiro, porque `radiar` começa e acaba em `r`. Quando cada teste depende de uma só regra, o nome do que falha indica logo a causa.

</details>

</details>

## 9. Acerta as legendas de um vídeo · 20 min

As legendas de um vídeo aparecem cedo demais. O programa lê o instante de uma legenda e um atraso em segundos. Mostra o instante corrigido.

```text
Instante? 3:58
Atraso? 5
Novo instante = 4:03
```

- Um instante tem os minutos, `:` e **dois** algarismos para os segundos, de 00 a 59. Os minutos podem ter um ou mais algarismos.
- O atraso é um inteiro não negativo.
- Os espaços nas pontas das duas respostas não contam.
- Se algum dado estiver errado, aparece só esta mensagem.

```text
Instante? 3:5
Atraso? 5
Dados inválidos
```

Cria o módulo `legendas.py` com pelo menos três funções, cada uma com uma só tarefa. Protege o programa principal para poderes importar o módulo nos testes. Planeia antes de escrever.

| Função e parâmetros | O que devolve | Casos de teste e valores esperados |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Os testes ficam em `test_legendas.py`. Inclui instantes que mudem de minuto e textos que falhem numa só regra.

Uma validação que usa `find` e se esquece do -1 recusa `"345"` na mesma. Que texto sem `:` aceitaria? ____

- [ ] Experimentei respostas vazias, letras e sinais. O programa nunca terminou com um erro.
- [ ] Converti `10:00` em segundos e de volta e obtive `10:00`.

<details><summary>Consultar dica</summary>

É mais fácil somar o atraso a um número de segundos. Precisas de uma função para lá chegar e de outra para voltar a `minutos:segundos`. Recorda a ficha 1 para separar os minutos dos segundos. Para mostrares `03`, junta um `"0"` antes e fica só com os dois últimos caracteres.

<details><summary>Ver solução</summary>

Esta é uma divisão possível.

```python
def instante_valido(instante):
  """Diz se o texto tem minutos, dois pontos e segundos de 00 a 59."""
  posicao = instante.find(":")
  if posicao == -1:
    return False
  minutos = instante[:posicao]
  segundos = instante[posicao + 1:]
  if not minutos.isdigit() or not segundos.isdigit():
    return False
  return len(segundos) == 2 and int(segundos) < 60


def em_segundos(instante):
  """Devolve os segundos desde o início do vídeo."""
  posicao = instante.find(":")
  return int(instante[:posicao]) * 60 + int(instante[posicao + 1:])


def em_texto(total):
  """Devolve o instante com dois algarismos nos segundos."""
  segundos = "0" + str(total % 60)
  return f"{total // 60}:{segundos[-2:]}"


def atrasar(instante, atraso):
  """Devolve o instante depois de um atraso em segundos."""
  return em_texto(em_segundos(instante) + atraso)


if __name__ == "__main__":
  instante = input("Instante? ").strip()
  atraso = input("Atraso? ").strip()
  if instante_valido(instante) and atraso.isdigit():
    print(f"Novo instante = {atrasar(instante, int(atraso))}")
  else:
    print("Dados inválidos")
```

```python
from legendas import atrasar, em_segundos, em_texto, instante_valido


def test_instante_valido():
  assert instante_valido("12:59")


def test_segundos_a_mais():
  assert not instante_valido("3:60")


def test_um_so_algarismo():
  assert not instante_valido("3:5")


def test_sem_minutos():
  assert not instante_valido(":30")


def test_sem_separador():
  assert not instante_valido("45")


def test_separador_repetido():
  assert not instante_valido("1:02:03")


def test_vazio():
  assert not instante_valido("")


def test_ida_e_volta():
  assert em_texto(em_segundos("10:00")) == "10:00"


def test_ultimo_segundo_do_minuto():
  assert em_texto(59) == "0:59"


def test_mesmo_minuto():
  assert atrasar("3:10", 15) == "3:25"


def test_muda_de_minuto():
  assert atrasar("3:58", 5) == "4:03"


def test_minutos_com_mais_um_algarismo():
  assert atrasar("9:59", 1) == "10:00"
```

`"45"` seria aceite. Sem `:`, `find` dá -1. Os minutos seriam `instante[:-1]`, que é `"4"`, e os segundos `instante[0:]`, que é `"45"`. Com `"345"`, os segundos teriam três algarismos e o texto seria recusado por outra razão.

`"1:02:03"` não precisa de uma regra própria. Depois do primeiro `:` fica `"02:03"`, que não tem só algarismos.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Cria nomes de utilizador · 10 min

Escreve `nome_utilizador(nome)` num módulo novo. Devolve o primeiro e o último nome, em minúsculas e com um ponto no meio. `"Maria Inês Costa"` dá `"maria.costa"`. Quem tem um só nome fica sem ponto. Os espaços a mais, nas pontas ou entre os nomes, não contam.

Escolhe os testes antes de programar. Que resultado errado darias a `"Ana"` se não tratasses o -1?

___

<details><summary>Consultar dica</summary>

Retira primeiro os espaços das pontas. O primeiro nome acaba no primeiro espaço e o último começa depois do último espaço. O que acontece aos espaços do meio?

<details><summary>Ver solução</summary>

```python
def nome_utilizador(nome):
  """Devolve o primeiro e o último nome, separados por um ponto."""
  nome = nome.strip().lower()
  if " " not in nome:
    return nome
  return nome[:nome.find(" ")] + "." + nome[nome.rfind(" ") + 1:]
```

Estes são os testes, com o módulo guardado em `contas.py`.

```python
from contas import nome_utilizador


def test_nome_do_meio():
  assert nome_utilizador("Maria Inês Costa") == "maria.costa"


def test_espacos_a_mais():
  assert nome_utilizador("  Rui   Paz ") == "rui.paz"


def test_um_so_nome():
  assert nome_utilizador("Ana") == "ana"


def test_vazio():
  assert nome_utilizador("") == ""
```

Sem o caso de um só nome, `"Ana"` daria `"an.ana"`. A primeira fatia seria `nome[:-1]` e a segunda `nome[0:]`.

</details>

</details>

### B. Junta uma pasta e um ficheiro · 10 min

Experimenta `r"C:\novo\"` na consola. Que erro aparece? ____________ Um texto com `r` não pode acabar numa só `\`.

Escreve e testa duas funções num módulo novo.

- `juntar(pasta, ficheiro)` devolve o caminho com uma só `\` entre os dois, mesmo que a pasta já acabe em `\`. Se a pasta for um texto vazio, devolve só o ficheiro.
- `ficheiro_de(caminho)` devolve o que está depois da última `\`. Sem `\`, devolve o texto todo.

Em `ficheiro_de`, o -1 de `rfind` precisa de um `if`? Porquê?

___

<details><summary>Consultar dica</summary>

Uma só barra escreve-se `"\\"`. Em que casos não é preciso acrescentar nada entre a pasta e o ficheiro? Na segunda função, calcula `-1 + 1`.

<details><summary>Ver solução</summary>

Aparece `SyntaxError`, porque `\"` não fecha o texto, nem com `r`.

```python
def juntar(pasta, ficheiro):
  """Devolve o caminho com uma só barra entre a pasta e o ficheiro."""
  if pasta == "" or pasta.endswith("\\"):
    return pasta + ficheiro
  return pasta + "\\" + ficheiro


def ficheiro_de(caminho):
  """Devolve o que está depois da última barra."""
  return caminho[caminho.rfind("\\") + 1:]
```

Estes são os testes, com o módulo guardado em `pastas.py`.

```python
from pastas import ficheiro_de, juntar


def test_pasta_sem_barra_final():
  assert juntar(r"C:\novo", "teste.txt") == r"C:\novo\teste.txt"


def test_pasta_com_barra_final():
  assert juntar("C:\\", "teste.txt") == r"C:\teste.txt"


def test_sem_pasta():
  assert juntar("", "teste.txt") == "teste.txt"


def test_ficheiro_no_fim_do_caminho():
  assert ficheiro_de(r"C:\novo\teste.txt") == "teste.txt"


def test_caminho_sem_barra():
  assert ficheiro_de("teste.txt") == "teste.txt"
```

Não precisa. Sem barra, a fatia começa em `-1 + 1`, que é 0, e devolve o texto todo. É o que a descrição pede. Em `extensao`, no exercício 5, a mesma conta dava um resultado errado.

</details>

</details>

### C. Troca só a última ocorrência · 15 min

`replace` troca todas as ocorrências. `trocar_ultimo`, em `trocas.py`, devia trocar só a última. `trocar_ultimo("a-b-c", "-", "+")` dá `"a-b+c"`, como esperado.

1. A função tem dois erros. Encontra uma chamada que revele cada um, sem alterares o código.

| Chamada | Esperado | Obtido |
| --- | --- | --- |
| | | |
| | | |

2. Escreve os testes, corrige a função e confirma que o exemplo continua certo.
3. O que devolve `"banana".count("ana")`? ____ E `trocar_ultimo("banana", "ana", "ANA")`? ____________ Explica a diferença.

___

<details><summary>Consultar dica</summary>

No exemplo, o texto antigo tem um só caráter e existe. Muda uma destas condições de cada vez. No passo 3, assinala no papel todas as posições onde começa `ana`.

<details><summary>Ver solução</summary>

`trocar_ultimo("final-final.txt", "final", "v2")` devia dar `"final-v2.txt"` e dá `"final-v2inal.txt"`. A função só salta um caráter do texto antigo. `trocar_ultimo("abc", "x", "+")` devia dar `"abc"` e dá `"ab+abc"`, porque usa o -1 como índice.

```python
def trocar_ultimo(texto, antigo, novo):
  """Devolve o texto com a última ocorrência de antigo trocada por novo."""
  posicao = texto.rfind(antigo)
  if posicao == -1:
    return texto
  return texto[:posicao] + novo + texto[posicao + len(antigo):]
```

```python
from trocas import trocar_ultimo


def test_texto_antigo_curto():
  assert trocar_ultimo("a-b-c", "-", "+") == "a-b+c"


def test_texto_antigo_mais_longo():
  assert trocar_ultimo("final-final.txt", "final", "v2") == "final-v2.txt"


def test_sem_ocorrencias():
  assert trocar_ultimo("abc", "x", "+") == "abc"
```

`count` dá 1 e a troca dá `"banANA"`. Há `ana` nos índices 1 e 3, mas partilham uma letra. `count` conta a primeira e continua a procurar depois dela. `rfind` encontra a que começa mais à direita.

</details>

</details>
