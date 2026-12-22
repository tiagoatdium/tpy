# 04 · Módulos e testes unitários com pytest

*Semana 02 · Aula B · 90 min*

Na ficha anterior, as funções, os testes e o programa ficavam no mesmo ficheiro. Agora vais guardar funções em módulos, usá-las em vários programas e pôr o pytest a repetir os testes por ti.

Clica em **Começar**. Abre os ficheiros desta aula em `semana02/b`. Quando a ficha pedir um ficheiro que ainda não existe, usa **Novo ficheiro**. Faz sempre a previsão antes de executar.

## 1. Usa um módulo do Python · 5 min

Um **módulo** é um ficheiro com código para usar noutros programas. A **biblioteca padrão** do Python traz muitos. O ponto escolhe um nome do módulo. `math.pi` é o valor de π e `math.sqrt` calcula a raiz quadrada.

```python
>>> import math
```

| Expressão | Previsão | Valor ou erro |
| --- | --- | --- |
| `math.sqrt(16) + 1` | | |
| `str(int(math.pi)) + "1"` | | |
| `sqrt(16)` | | |

Cada ficheiro importa os módulos que usa. Em `circulo.py`, escreve `area(raio)`, que devolve π × raio². Junta uma docstring e dois `assert` com áreas fáceis de calcular.

<details><summary>Consultar dica</summary>

Na última linha da tabela falta dizer onde está `sqrt`. Para os testes, escolhe raios que simplifiquem a conta. A área pode ficar escrita com `math.pi`.

<details><summary>Ver solução</summary>

As duas primeiras expressões dão `5.0` e `'31'`. `sqrt(16)` dá `NameError`, porque o nome existe dentro de `math` e não no teu programa.

```python
import math


def area(raio):
  """Devolve a área de um círculo."""
  return math.pi * raio ** 2


assert area(0) == 0
assert area(1) == math.pi
```

O `import math` da consola não chega. Sem a primeira linha, a função daria `NameError` quando fosse chamada.

</details>

</details>

## 2. Escolhe a forma de importar · 5 min

`from circulo import area` cria o nome `area`. `import circulo` cria o nome `circulo`.

Executa `pizzas.py`, que compara uma pizza quadrada de 30 cm de lado com uma redonda de 17 cm de raio. Que área está errada? ____________

1. Um nome definido duas vezes fica com a última definição. Que áreas obténs se trocares os dois `import`? ____________________
2. Muda-os para `import circulo` e `import quadrado`. Executa. Que erro aparece? ____________ Corrige as chamadas.

Por que motivo é este erro menos perigoso do que o primeiro?

___

<details><summary>Consultar dica</summary>

Os dois módulos têm uma função `area`, mas o programa só pode ter um valor para o nome `area`. Quanto é 17 × 17? No passo 2, recorda como escreveste a raiz quadrada no exercício 1.

<details><summary>Ver solução</summary>

O programa inicial mostra 900.0 e 289.0. A área da redonda está errada, porque as duas chamadas usam a função do quadrado. Com os `import` trocados, ambas usam a do círculo e obténs 2827.4 e 907.9.

No passo 2 aparece `NameError`, porque só existem os nomes `circulo` e `quadrado`. Cada função fica dentro do seu módulo.

```python
import circulo
import quadrado

print(f"Quadrada = {quadrado.area(30):.1f} cm²")
print(f"Redonda = {circulo.area(17):.1f} cm²")
```

As áreas são 900.0 e 907.9. A redonda é um pouco maior. O `NameError` para o programa e mostra a linha. O programa inicial chega ao fim com um valor errado e sem aviso.

</details>

</details>

## 3. Três testes passaram. Há um erro? · 10 min

O **pytest** executa testes e mostra os que falham. Procura ficheiros `test_*.py` e, dentro deles, funções cujo nome começa por `test_`. Confirma com **F7** e **Verificar pacotes** que está instalado. Se faltar, escolhe **Instalar pacote**.

`blocos_completos` deve devolver quantos blocos de 1024 bytes cabem por inteiro num ficheiro. Abre `test_blocos.py`, clica no código e carrega em **Ctrl+T** para correr só esse ficheiro. A tecla **F6** também serve. Os três testes passam.

1. Sem alterar `blocos.py`, encontra um tamanho com uma resposta errada.

| Bytes | Esperado | Antes da correção | Depois |
| --- | --- | --- | --- |
| | | | |

2. Escreve um quarto teste com um nome que descreva o caso. Executa. Na saída do pytest, as linhas começadas por `E` explicam a falha. Por baixo, em **Resultados dos testes**, clica no nome do teste com ✘ para ires à linha que falhou.

Linha ____   Obtido ____   Esperado ____

3. Corrige a função e repete os quatro testes. Conserva o novo. É um **teste de regressão**, porque avisa se o erro voltar.

Por que razão os três testes iniciais não detetaram o erro?

___

<details><summary>Consultar dica</summary>

Lê a operação em `blocos.py`. Procura um tamanho que já encha um bloco de 1000 bytes, mas que ainda não chegue a um de 1024.

<details><summary>Ver solução</summary>

```python
def test_falta_um_byte():
  assert blocos_completos(1023) == 0
```

A falha aparece assim na saída do pytest.

```text
E   assert 1 == 0
E    +  where 1 = blocos_completos(1023)
```

O tpy resume-as em «Obtido: 1» e «Esperado: 0». Em `blocos.py`, a divisão correta é `tamanho // 1024`. Para 0, 1024 e 1025 bytes, dividir por 1000 ou por 1024 dá os mesmos quocientes. O erro também aparece com 2000 bytes, que dão 2 em vez de 1.

</details>

</details>

## 4. Separa o módulo do programa · 10 min

`leitura.py` estima o tempo de leitura de um artigo. Executa com **Ctrl+R** e indica 450 palavras. Funciona.

1. Cria `test_leitura.py`. Importa só a função `minutos` e escreve um teste para 200 palavras. Clica no código e usa **Ctrl+T**.
2. Nenhum teste correu. Procura na mensagem a linha de `leitura.py` que parou a execução. ______________________________
3. O primeiro `import` de um módulo executa o ficheiro **inteiro**, de cima para baixo. Cria `artigo.py` com a leitura e a apresentação. Deixa em `leitura.py` apenas a função.
4. Confirma que `artigo.py` funciona com **Ctrl+R** e que o teste passa com **Ctrl+T**. Acrescenta testes para um artigo vazio e para 201 palavras. Um teste para no primeiro `assert` que falha. Por isso, escreve um teste por comportamento.
5. Acrescenta `print(minutos(200))` no fim de `leitura.py`. Prevê o que mostra `artigo.py`, executa e retira a linha.

O que não deve ficar num módulo, fora das funções? Porquê?

___

<details><summary>Consultar dica</summary>

Os testes precisam da função e não precisam das duas últimas linhas de `leitura.py`. Que `import` falta no início de `artigo.py` para poderes usar `minutos`?

<details><summary>Ver solução</summary>

A linha é `palavras = int(input("Palavras do artigo? "))`. O `import` executou-a e o pytest não deixa um teste ler do teclado. Por isso deu `OSError` antes de correr os testes. Este é o novo `artigo.py`.

```python
from leitura import minutos

palavras = int(input("Palavras do artigo? "))
print(f"Leitura = {minutos(palavras)} min")
```

Este é o `test_leitura.py`.

```python
from leitura import minutos


def test_artigo_vazio():
  assert minutos(0) == 0


def test_minuto_completo():
  assert minutos(200) == 1


def test_mais_uma_palavra():
  assert minutos(201) == 2
```

No passo 5, `artigo.py` mostra `1` antes de fazer a pergunta. Um `input` ou um `print` fora das funções corre em todos os programas que importam o módulo. Os `assert` de `circulo.py` também correm em cada um. Num ficheiro `test_*.py`, só correm quando os pedes.

</details>

</details>

## 5. Descobre os testes que não testam · 10 min

Uma sala de cinema tem 200 lugares, 20 por fila. Os lugares 1 a 20 ficam na fila 1. A função `fila` de `cinema.py` tem um erro.

Lê `test_cinema.py` e conta as funções. Clica no código e executa com **Ctrl+T**.

Funções escritas ____   Testes que correram ____   Testes que falharam ____

1. Três destas funções nunca te podem avisar de um erro, cada uma por uma razão diferente. Repara-as **sem alterar** `cinema.py`.

| Função | O que a impedia de avisar |
| --- | --- |
| | |
| | |
| | |

2. Executa. As falhas novas apontam para o mesmo erro. Corrige `fila`.
3. Um teste que passava falha agora. Decide com papel e lápis quem está errado, a função ou o teste.

Como terá sido escolhido o valor esperado desse teste?

___

<details><summary>Consultar dica</summary>

Procura no relatório o nome de cada função. Recorda como o pytest escolhe os testes e o que aconteceu ao nome `area` no exercício 2. Depois procura em cada teste a palavra que faz a verificação.

<details><summary>Ver solução</summary>

Há seis funções e só correm quatro testes, que passam. As duas funções `test_mudanca_de_fila` têm o mesmo nome e a segunda substitui a primeira. `verifica_filas_de_dez` não começa por `test_`. `test_fim_da_segunda_fila` compara os valores, mas falta-lhe o `assert`. Estas são as três reparações.

```python
def test_fim_da_primeira_fila():
  assert fila(20) == 1


def test_filas_de_dez():
  assert fila(10, lugares=10) == 1


def test_fim_da_segunda_fila():
  assert fila(40) == 2
```

Os três testes falham, porque o último lugar de cada fila passa para a seguinte. Em `cinema.py`, a correção é `return (numero - 1) // lugares + 1`.

Depois disso, `test_ultimo_lugar_da_sala` falha com 10 em vez de 11. Uma sala de 200 lugares com 20 por fila tem 10 filas. O teste está errado e deve esperar 10. Alguém copiou o valor que a função mostrava, em vez de o calcular.

</details>

</details>

## 6. Encontra funções na documentação · 15 min

`help(math.ceil)` mostra a documentação de uma função. A primeira linha indica os parâmetros. Um asterisco quer dizer que podes dar vários argumentos. Ignora a barra `/`.

Na consola, consulta `ceil`, `floor`, `gcd`, `log2` e `sqrt`. Os textos estão em inglês. Escolhe as funções de que precisas para escrever um módulo `ecra.py` com estas duas.

- `formato(largura, altura)` devolve um texto com a proporção do ecrã reduzida ao máximo. Um ecrã de 1920 por 1080 píxeis tem o formato `"16:9"`.
- `lado(fotos)` devolve quantas fotografias tem cada lado do menor mosaico quadrado onde cabem todas. Dez fotografias precisam de um mosaico de 4 por 4.

Antes de programar, escolhe os casos e escreve-os em `test_ecra.py`. `from ecra import formato, lado` importa os dois nomes. Inclui os dois lados de uma mudança de tamanho do mosaico.

| Chamada | Esperado | Erro que revela |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Alguém escreveu `formato` a dividir sempre por 120. O exemplo do enunciado passa. Algum dos teus testes falha? Se não, acrescenta um.

<details><summary>Consultar dica</summary>

Para reduzir 1920 por 1080, precisas do maior número que divide os dois. «Greatest» quer dizer maior e «divisor» escreve-se da mesma forma. No mosaico, quantas fotografias cabem se o lado for 3? Que arredondamento falta à raiz quadrada de 10?

<details><summary>Ver solução</summary>

`math.gcd` devolve o máximo divisor comum. `math.ceil` arredonda para cima.

```python
import math


def formato(largura, altura):
  """Devolve a proporção do ecrã, reduzida ao máximo."""
  divisor = math.gcd(largura, altura)
  return f"{largura // divisor}:{altura // divisor}"


def lado(fotos):
  """Devolve o lado do menor mosaico quadrado onde cabem as fotos."""
  return math.ceil(math.sqrt(fotos))
```

Estes são testes possíveis.

```python
from ecra import formato, lado


def test_formato_largo():
  assert formato(1920, 1080) == "16:9"


def test_formato_com_outro_divisor():
  assert formato(1280, 720) == "16:9"


def test_mosaico_cheio():
  assert lado(9) == 3


def test_mais_uma_fotografia():
  assert lado(10) == 4
```

A divisão por 120 dá `"10:6"` no segundo teste. Com `floor` em vez de `ceil`, o teste de 10 fotografias falha. Se somares sempre 1 ao resultado de `floor`, falha o de 9.

</details>

</details>

## 7. Compara números decimais · 5 min

Um `float` guarda muitos decimais com um erro minúsculo. `pytest.approx` aceita diferenças até um milionésimo do valor esperado. Com `abs`, escolhes tu o limite.

```python
>>> import pytest
```

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `0.1 + 0.2 == 0.3` | | |
| `0.1 + 0.2 == pytest.approx(0.3)` | | |
| `3.1416 == pytest.approx(3.14)` | | |
| `3.1416 == pytest.approx(3.14, abs=0.01)` | | |

A função de `notas.py` está certa. Em `test_notas.py`, testa com `==` duas notas de 12. Corrige **o teste**. Acrescenta outro que falhe se os pesos forem trocados.

<details><summary>Consultar dica</summary>

Na consola, escreve só `0.1 + 0.2` e lê todas as casas decimais. O ficheiro de testes também precisa de `import pytest`. Se as duas notas forem iguais, os pesos fazem diferença?

<details><summary>Ver solução</summary>

Os resultados são `False`, `True`, `False` e `True`. A soma dá `0.30000000000000004`. A diferença entre 3.1416 e 3.14 é muito maior do que um milionésimo.

```python
import pytest
from notas import nota_final


def test_notas_iguais():
  assert nota_final(12, 12) == pytest.approx(12)


def test_exame_vale_mais():
  assert nota_final(20, 10) == pytest.approx(17)
```

Com `==`, o primeiro teste falha porque a função devolve `11.999999999999998`. Com os pesos trocados, esse teste passaria na mesma e o segundo daria 13 em vez de 17.

</details>

</details>

## 8. Apanha as versões erradas · 10 min

Em alguns países, o total de uma compra paga em dinheiro é arredondado aos 5 cêntimos **mais próximos**. A função `arredondar(centimos)` recebe o total em cêntimos e devolve o total arredondado, também em cêntimos.

Há quatro versões, em `troco_a.py`, `troco_b.py`, `troco_c.py` e `troco_d.py`. Só uma está certa. Descobre qual **sem as abrires**.

1. Escreve os testes em `test_troco.py`, a partir da descrição. Começa por `from troco_a import arredondar`.
2. Executa. Muda a letra no `import` para testares as outras versões.

| Versão | Testes que falharam | Certa ou errada |
| --- | --- | --- |
| a | | |
| b | | |
| c | | |
| d | | |

Se mais do que uma versão passar em tudo, faltam testes. Se nenhuma passar, revê os valores esperados. No fim, deixa o `import` da versão certa.

Qual é o menor número de testes que apanha as três versões erradas? ____ Que valores usam? ____________

<details><summary>Consultar dica</summary>

Entre 10 e 15 cêntimos há quatro totais que mudam. Para que lado vai cada um? Uma compra também pode custar mais de um euro.

<details><summary>Ver solução</summary>

A versão certa é a C. Estes testes mostram o que cada uma das outras faz mal.

```python
from troco_c import arredondar


def test_multiplo_de_cinco():
  assert arredondar(10) == 10


def test_dois_vai_para_baixo():
  assert arredondar(12) == 10


def test_tres_vai_para_cima():
  assert arredondar(13) == 15


def test_mais_de_um_euro():
  assert arredondar(236) == 235
```

A versão A arredonda 12 para 15. A B perde os euros e devolve 35 em vez de 235. A D arredonda 13 para 10. Testes só com 0, 5, 11 e 14 cêntimos passam nas quatro versões.

Bastam dois testes, por exemplo 102 e 103 cêntimos, que devem dar 100 e 105. O primeiro apanha a A e a B e o segundo apanha a D. Mais testes, cada um com o seu nome, ajudam a perceber o que falhou.

</details>

</details>

## 9. Projeta um módulo para um torneio · 20 min

Num torneio de videojogos, cada jogo elimina uma equipa e a vencedora passa à ronda seguinte. Para ninguém ficar sem adversário da segunda ronda em diante, algumas equipas podem ficar **isentas**, sem jogar a primeira.

Os jogos da mesma ronda decorrem ao mesmo tempo. Entre duas rondas há uma pausa, normalmente de 10 minutos.

O programa lê o número de equipas, no mínimo 2, e a duração de cada jogo em minutos. Para 12 equipas e jogos de 30 minutos, mostra estas linhas.

```text
Rondas = 4
Jogos = 11
Isentas = 4
Duração = 150 min
```

Desenha primeiro no papel um torneio com 4 equipas e outro com 5. Cria um módulo, um ficheiro de testes e um programa principal. Tu escolhes os nomes.

| Função e parâmetros | O que devolve | Casos de teste e valores esperados |
| --- | --- | --- |
| | | |
| | | |
| | | |
| | | |

Escreve os testes de cada função antes da função. Inclui o torneio mais pequeno, os dois lados de uma mudança no número de rondas e uma pausa diferente.

Que fórmula errada para as rondas passaria se só testasses 2, 4, 8 e 16 equipas?

___

- [ ] O módulo não tem `input` nem `print`.
- [ ] Com o programa principal aberto, usei **Ctrl+T** e passaram os testes de toda a pasta.

<details><summary>Consultar dica</summary>

Em cada ronda, o número de equipas passa para metade. Uma das funções que consultaste no exercício 6 responde a «2 elevado a quanto dá este número?». Quantas equipas teria um torneio completo com essas rondas? Quantas pausas há em 4 rondas?

<details><summary>Ver solução</summary>

Este é um módulo possível, guardado em `torneio.py`.

```python
import math


def rondas(equipas):
  """Devolve o número de rondas até haver uma vencedora."""
  return math.ceil(math.log2(equipas))


def jogos(equipas):
  """Devolve o total de jogos do torneio."""
  return equipas - 1


def isentas(equipas):
  """Devolve quantas equipas não jogam a primeira ronda."""
  return 2 ** rondas(equipas) - equipas


def duracao(equipas, minutos, pausa=10):
  """Devolve a duração do torneio em minutos."""
  total = rondas(equipas)
  return total * minutos + (total - 1) * pausa
```

Estes são os testes, em `test_torneio.py`.

```python
from torneio import duracao, isentas, jogos, rondas


def test_uma_so_ronda():
  assert rondas(2) == 1


def test_rondas_completas():
  assert rondas(8) == 3


def test_mais_uma_equipa():
  assert rondas(9) == 4


def test_jogos():
  assert jogos(12) == 11


def test_sem_isentas():
  assert isentas(8) == 0


def test_com_isentas():
  assert isentas(9) == 7


def test_uma_ronda_sem_pausa():
  assert duracao(2, 30) == 30


def test_duracao_com_pausas():
  assert duracao(12, 30) == 150


def test_outra_pausa():
  assert duracao(12, 30, pausa=5) == 135
```

Este é o programa principal, em `organizar.py`.

```python
import torneio

equipas = int(input("Equipas? "))
minutos = int(input("Minutos por jogo? "))

print(f"Rondas = {torneio.rondas(equipas)}")
print(f"Jogos = {torneio.jogos(equipas)}")
print(f"Isentas = {torneio.isentas(equipas)}")
print(f"Duração = {torneio.duracao(equipas, minutos)} min")
```

Cada jogo elimina uma equipa e só uma fica por eliminar. Por isso, há sempre menos um jogo do que equipas. Com `math.floor` em vez de `math.ceil`, os testes com 2, 4, 8 e 16 equipas passam. Com 9 equipas obterias 3 rondas em vez de 4.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Esconde um módulo do Python · 10 min

`random.randint(1, 6)` devolve um inteiro ao acaso, de 1 a 6. Cria `dado.py` com este programa e executa-o algumas vezes.

```python
import random

print("Saiu", random.randint(1, 6))
```

1. Cria também um ficheiro `random.py` só com `print("Olá")`. Prevê o que mostra `dado.py` e executa.
2. Repete a linha `import random` em `dado.py`. Quantas vezes aparece «Olá»? ____
3. Abre `test_blocos.py` e usa **Ctrl+T**. O que aconteceu ao pytest?
4. No explorador, muda o nome de `random.py` para `ola.py`. Confirma que o dado e os testes voltam a funcionar.

Onde procura o Python primeiro um módulo, na tua pasta ou na biblioteca padrão?

___

<details><summary>Consultar dica</summary>

Que ficheiro mostrou «Olá»? Lê o nome que falta na última linha do erro e procura-o nesse ficheiro.

<details><summary>Ver solução</summary>

`dado.py` mostra «Olá» e termina com `AttributeError`, porque o módulo `random` que encontrou é o teu e não tem `randint`. O Python procura primeiro na pasta do programa.

«Olá» aparece uma só vez. O Python executa um módulo no primeiro `import` e reutiliza-o nos seguintes.

O pytest também usa o módulo `random`. Encontra o teu e nem chega a arrancar. Evita dar aos teus ficheiros nomes de módulos do Python, como `random.py` ou `statistics.py`.

</details>

</details>

### B. Calcula o lado de um mosaico gigante · 10 min

Um `float` guarda cerca de 16 algarismos. Será que chegam para a função `lado` do exercício 6?

Um mosaico com 100 000 000 de fotografias por lado leva `10 ** 16` fotografias. Que lado esperas com mais uma? ____________

1. Escreve esse caso em `test_ecra.py` e executa. Que valor obtiveste? ____________
2. `help(math)` mostra todas as funções do módulo. Procura uma que calcule raízes quadradas **sem** passar por `float`.
3. Reescreve `lado` com essa função, para uma ou mais fotografias. Os testes anteriores têm de continuar a passar.

<details><summary>Consultar dica</summary>

A função que procuras devolve a parte inteira da raiz, ou seja, arredonda para baixo. Para 9 fotografias queres 3 e para 10 queres 4. Que valor obténs com 8 e com 9? Compara com o lado que queres para a fotografia seguinte.

<details><summary>Ver solução</summary>

O lado esperado é 100000001 e a versão inicial devolve 100000000. `math.sqrt` converte primeiro o número para `float`, que não tem algarismos para guardar a última fotografia.

```python
def lado(fotos):
  """Devolve o lado do menor mosaico quadrado onde cabem as fotos."""
  return math.isqrt(fotos - 1) + 1
```

```python
def test_mosaico_gigante():
  assert lado(10 ** 16 + 1) == 100000001
```

`math.isqrt` trabalha só com inteiros. Para 9 fotografias calcula a raiz de 8, que dá 2, e soma 1. Para 10 calcula a raiz de 9, que dá 3, e soma 1.

</details>

</details>

### C. Procura a causa noutro módulo · 15 min

`corrida.py` calcula o ritmo de uma corrida em segundos por quilómetro. Para isso, usa `relogio.py`. Quem corre 5 km em 25 minutos certos demora 300 segundos por quilómetro.

1. Abre os dois módulos e lê só as docstrings. Cria `test_corrida.py` com esse caso e com outro à tua escolha.
2. Executa. Em que ficheiro ocorreu o erro? ____________ E em que ficheiro está a causa? ____________
3. Corrige a causa e repete os testes. Se um valor continuar errado, cria `test_relogio.py` para saberes em qual dos módulos está o segundo erro.

O teste de 5 km em 30 min 30 s serviria para descobrir o segundo erro? Porquê?

___

<details><summary>Consultar dica</summary>

A dica do tpy por baixo da falha fala de `None`. Que função devia ter dado um número? Quando os testes do relógio passam e os da corrida falham, olha para a chamada que liga os dois módulos.

<details><summary>Ver solução</summary>

O `TypeError` ocorre em `corrida.py`, na divisão, mas a causa está em `relogio.py`. A função `em_segundos` calcula o total e não o devolve.

```python
def em_segundos(minutos, segundos):
  """Devolve a duração em segundos."""
  return minutos * 60 + segundos
```

Depois desta correção, os 25 minutos dão 5.0 em vez de 300. O teste do relógio passa. O erro está na chamada em `corrida.py`, que troca os argumentos.

```python
def ritmo(minutos, segundos, km):
  """Devolve o ritmo médio em segundos por quilómetro."""
  return relogio.em_segundos(minutos, segundos) / km
```

Estes são testes possíveis, um em cada ficheiro.

```python
from corrida import ritmo


def test_minutos_certos():
  assert ritmo(25, 0, 5) == 300
```

```python
from relogio import em_segundos


def test_minutos_certos():
  assert em_segundos(25, 0) == 1500
```

Com 30 min 30 s, trocar os argumentos não muda o resultado e o teste passa. Testar cada módulo separadamente mostra em qual deves procurar.

</details>

</details>
