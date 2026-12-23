# 01 · Variáveis, expressões e tipos de dados

*Semana 01 · Aula A · 90 min*

**O que calcula o Python?** Em cada exercício, prevê o resultado, executa o código e compara. Se os valores forem diferentes, descobre a primeira operação em que te enganaste.

Clica em **Começar**. O tpy copia os ficheiros para a tua pasta de trabalho. Se a ficha tapar o código, alarga a janela ou carrega em **F4**. Se precisares de ajuda, abre **Consultar dica**. Tenta novamente antes de escolher **Ver solução**.

## 1. Usa a consola · 5 min

Na consola, `>>>` indica que o Python espera uma instrução. Escreve só o que vem depois desse sinal e carrega em Enter.

```python
>>> 12 + 5
>>> 12 - 5
>>> 12 * 5
>>> 12 / 5
```

`*` multiplica e `/` divide. Em Python, o separador decimal é o ponto.

Escreve uma expressão que calcule quantos segundos há em 3 minutos e 20 segundos. Confirma o resultado na consola.

Expressão ____   Resultado ____

<details><summary>Consultar dica</summary>

Um minuto tem 60 segundos. Converte primeiro os três minutos. O que falta somar?

<details><summary>Ver solução</summary>

```python
>>> 3 * 60 + 20
```

Os três minutos são 180 segundos. Com os 20 segundos restantes, o total é 200.

</details>

</details>

## 2. Escolhe a ordem das operações · 10 min

A multiplicação e a divisão têm prioridade sobre a adição e a subtração. Usa parênteses para indicar o que deve ser calculado primeiro. `**` representa uma potência.

Preenche a coluna «Previsão». Clica numa expressão da tabela para a copiar para a consola. Carrega em Enter para a executar.

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `2 + 3 * 4` | | |
| `(2 + 3) * 4` | | |
| `20 - 8 / 2` | | |
| `2 * 3 ** 2` | | |

1. Acrescenta parênteses a `20 - 8 / 2` para obter 6.
2. Calcula a média de 8, 12 e 16. Repete sem os parênteses. Que parte da expressão foi dividida por 3 em cada caso?

___

<details><summary>Consultar dica</summary>

Sublinha a operação que o Python faz primeiro. Para calcular a média, precisas de dividir a soma toda por 3.

<details><summary>Ver solução</summary>

As quatro expressões dão `14`, `20`, `16.0` e `18`, por esta ordem. Em `2 * 3 ** 2`, a potência é calculada primeiro.

```python
>>> (20 - 8) / 2
>>> (8 + 12 + 16) / 3
>>> 8 + 12 + 16 / 3
```

Obténs `6.0` e `12.0` nas duas primeiras linhas. Na última, só 16 é dividido por 3.

</details>

</details>

## 3. Identifica o tipo de cada valor · 5 min

`int` representa um inteiro, `float` um número de vírgula flutuante e `str` texto. Usa `type` para consultar o tipo de um valor.

```python
>>> type(2)
>>> type(2.0)
>>> type("2")
```

Prevê os resultados de `2 + 2` e `"2" + "2"`. Experimenta. Que diferença fizeram as aspas?

___

Experimenta estas quatro linhas na consola.

```python
>>> 8 / 2
>>> 4
>>> type(8 / 2)
>>> type(4)
```

Compara `type(8 / 2)` com `type(4)`. Que tipo tem o resultado de `8 / 2`? ____ E o número `4`? ____

Que diferença vês na forma como a consola escreve os dois valores?

<details><summary>Consultar dica</summary>

As aspas indicam texto. Compara também a forma como a consola escreve o número 4 em cada experiência.

<details><summary>Ver solução</summary>

`2 + 2` soma números e dá `4`. `"2" + "2"` junta dois textos e dá `"22"`. A consola mostra `4.0` para `8 / 2` e `4` para `4`. Os tipos são `float` e `int`, respetivamente.

</details>

</details>

## 4. Atribui e altera valores · 10 min

Abre `variaveis.py` no explorador. `=` associa o valor da expressão à direita ao nome à esquerda. `print` mostra valores na consola. O Python ignora o texto de um comentário iniciado por `#`.

O programa calcula o tamanho total de três ficheiros iguais. Depois altera o número de ficheiros.

1. Prevê os dois valores que vão aparecer. Usa **Ctrl+R** para guardar e executar o ficheiro desde o início. A tecla **F5** também serve.
2. Acrescenta uma instrução antes do segundo `print` para atualizar `total`. Usa os nomes das variáveis no cálculo.
3. Muda o tamanho de cada ficheiro para 120 bytes e volta a executar.

| Bytes por ficheiro | Total para 3 | Total para 5 |
| --- | --- | --- |
| 80 | | |
| 120 | | |

Por que motivo alterar `quantidade` não atualizou automaticamente `total`?

___

<details><summary>Consultar dica</summary>

Uma atribuição calcula o valor naquele instante. Depois de alterar a quantidade, que cálculo deves repetir?

<details><summary>Ver solução</summary>

```python
quantidade = 5
total = quantidade * bytes_por_ficheiro
print(total)
```

Inicialmente aparecem 240 e 240. Após a correção, obténs 240 e 400 com 80 bytes por ficheiro, ou 360 e 600 com 120.

</details>

</details>

## 5. Segue o programa linha a linha · 10 min

Usa **Copiar** e cola o bloco em `variaveis.py`, a seguir ao comentário do exercício 5. Preenche a tabela com os valores **depois** de cada instrução. Usa um traço quando o nome ainda não tiver valor.

```python
a = 4
b = a + 2
a = b * 2
b = a - b
a = a + 1
```

| Instrução | a | b |
| --- | --- | --- |
| `a = 4` | | |
| `b = a + 2` | | |
| `a = b * 2` | | |
| `b = a - b` | | |
| `a = a + 1` | | |

Inicia o passo a passo com **Alt+R**. Avança com **Alt+→** até ao novo bloco. Compara cada linha com o painel **Variáveis**. Usa **Alt+←** para rever um passo.

Na última instrução, que valor de `a` é usado à direita de `=`? ____ E que valor fica guardado? ____

<details><summary>Consultar dica</summary>

Copia a linha anterior da tabela. Calcula o lado direito com esses valores e só depois altera a coluna indicada à esquerda.

<details><summary>Ver solução</summary>

Os pares `(a, b)` são `(4, –)`, `(4, 6)`, `(12, 6)`, `(12, 6)` e `(13, 6)`. Na última linha, o Python lê 12, soma 1 e guarda 13.

</details>

</details>

## 6. Troca dois valores · 5 min

Copia este bloco para o fim de `variaveis.py`. O objetivo é trocar os valores de `x` e `y`.

```python
x = 7
y = 3
x = y
y = x
print(x, y)
```

Prevê a saída e confirma com **Ctrl+R**. Em que instrução se perde o 7? ____

Corrige a troca com uma variável temporária. Testa com `7` e `3` e depois com `0` e `9`. Por que razão começar com dois valores iguais esconderia o erro?

___

<details><summary>Consultar dica</summary>

Onde podes guardar o valor antigo de `x` antes de lhe atribuíres o valor de `y`?

<details><summary>Ver solução</summary>

A instrução `x = y` perde o 7. A versão inicial mostra `3 3`. Se os valores forem iguais, até uma troca incorreta parece funcionar.

```python
temporario = x
x = y
y = temporario
print(x, y)
```

</details>

</details>

## 7. Calcula o quociente e o resto · 5 min

Há 17 fotografias para distribuir por páginas com 5 lugares cada. Quantas páginas ficam completas? Quantas fotografias sobram?

```python
>>> 17 / 5
>>> 17 // 5
>>> 17 % 5
```

A **divisão inteira** (`//`) indica quantos grupos completos podes formar com estas fotografias. O operador `%` dá o resto. Compara `17 / 5` e `17 // 5`. Qual dos dois resultados indica quantas páginas ficaram completas? ____

| Fotografias | Páginas completas | Fotografias que sobram |
| --- | --- | --- |
| 4 | | |
| 5 | | |
| 6 | | |

Que operação usarias para saber se a última página ficou cheia? ____

<details><summary>Consultar dica</summary>

Faz grupos de cinco. Conta primeiro os grupos completos e depois as fotografias soltas.

<details><summary>Ver solução</summary>

Com 17 fotografias obténs 3 páginas completas e sobram 2. Para 4, 5 e 6 fotografias, os pares são `(0, 4)`, `(1, 0)` e `(1, 1)`. Quando há fotografias, o resto zero indica que a última página ficou cheia.

</details>

</details>

## 8. Converte segundos em horas, minutos e segundos · 10 min

Abre `tempo.py`. Um vídeo dura 3672 segundos. Calcula à mão a duração em horas, minutos e segundos.

Horas ____   Minutos ____   Segundos ____

1. Calcula quantas horas completas cabem no total. Uma hora tem 3600 segundos.
2. Guarda os segundos que sobram depois de retirar as horas completas.
3. A partir dessa sobra, calcula os minutos completos e os segundos finais.
4. Mostra os três valores com `print(horas, minutos, segundos)`.

Altera apenas `total` entre execuções. Testa os três valores da tabela.

| Total | Previsão em h, min, s | Resultado |
| --- | --- | --- |
| 3599 | | |
| 3600 | | |
| 3601 | | |

- [ ] Confirmei que `horas * 3600 + minutos * 60 + segundos` recupera o total e que os minutos e os segundos ficam entre 0 e 59.

<details><summary>Consultar dica</summary>

Depois de retirar as horas completas, divide apenas os segundos restantes em grupos de 60.

<details><summary>Ver solução</summary>

```python
horas = total // 3600
resto = total % 3600
minutos = resto // 60
segundos = resto % 60
print(horas, minutos, segundos)
```

3672 segundos dão 1 h 1 min 12 s. Na tabela deves obter `0 59 59`, `1 0 0` e `1 0 1`.

</details>

</details>

## 9. Divide um ficheiro em blocos · 10 min

Quantos blocos completos de 1024 bytes cabem em 2500 bytes? Quantos bytes sobram? Faz as contas à mão.

Blocos ____   Bytes que sobram ____

Abre `main.py`. Usa `tamanho` e `bloco` para calcular `completos` e `sobra`. Mostra os dois resultados. Compara com a tua previsão.

Preenche as duas colunas centrais antes de executar. Na última linha escolhe um tamanho com resto. Altera `tamanho` no ficheiro e usa **Ctrl+R** para cada linha.

| Bytes | Blocos previstos | Resto previsto | Resultado observado |
| --- | --- | --- | --- |
| 0 | | | |
| 1024 | | | |
| 2048 | | | |
| | | | |

Que erro pode passar despercebido se só testares múltiplos de 1024?

___

- [ ] Confirmei que `completos * bloco + sobra` recupera o tamanho inicial.

Muda `bloco` para 512 e volta a testar com 2500 bytes. Se tiveste de alterar a fórmula, revê onde usaste o número 1024 em vez da variável.

<details><summary>Consultar dica</summary>

O tamanho do bloco faz o papel dos lugares por página. Muda o tamanho do bloco sem alterar as duas expressões.

<details><summary>Ver solução</summary>

```python
completos = tamanho // bloco
sobra = tamanho % bloco
print(completos, sobra)
```

2500 bytes dão 2 blocos de 1024 ou 4 blocos de 512. Sobram 452 bytes em ambos os casos. Com múltiplos de 1024, um programa que mostrasse sempre resto zero passaria nos testes.

</details>

</details>

## 10. Encontra três erros · 10 min

Abre `erros.py`. Uma pasta tem 6 ficheiros e outra tem 4. O programa deve mostrar o total e a média de ficheiros por pasta.

Total esperado ____   Média esperada ____

1. Executa com **Ctrl+R**. Lê a última linha da mensagem de erro. Clica na ligação para o código e corrige o nome que o Python não reconhece.
2. Executa novamente. Usa `type` para descobrir qual dos dois valores é texto. Corrige o valor na atribuição.
3. Quando o programa chegar ao fim, compara os dois resultados com as previsões. Corrige a expressão que ainda dá um resultado errado.

| Problema | Instrução corrigida |
| --- | --- |
| Nome desconhecido | |
| Tipos incompatíveis | |
| Cálculo incorreto | |

Testa agora com 0 e 5 ficheiros. Qual dos três erros só conseguiste detetar porque sabias o resultado esperado?

___

<details><summary>Consultar dica</summary>

Confere os nomes letra a letra. A seguir, procura aspas num número e confirma que a divisão se aplica à soma toda.

<details><summary>Ver solução</summary>

```python
pasta_a = 6
pasta_b = 4
total = pasta_a + pasta_b
media = total / 2
print(total, media)
```

O total é 10 e a média é 5.0. Com 0 e 5, obténs 5 e 2.5. O erro na média não provoca uma exceção.

</details>

</details>

## 11. Concebe testes para um álbum · 10 min

Um álbum tem 8 lugares por página. Desta vez queremos o número de páginas **usadas**. Uma página com uma única fotografia também conta. Um álbum vazio usa zero páginas.

Abre `paginas.py`. O programa dá a resposta certa para 17 fotografias. Será que funciona sempre?

1. Escolhe três casos. Inclui um álbum vazio, uma página que acaba de ficar cheia e um caso que exija abrir outra página.
2. Calcula os resultados esperados antes de executar. Regista o que observaste sem corrigir o programa.

| Fotografias | Esperado | Antes da correção | Depois da correção |
| --- | --- | --- | --- |
| | | | |
| | | | |
| | | | |

3. Explica em que casos o programa conta uma página a mais. Corrige o cálculo usando apenas as operações desta ficha.
4. Repete os três testes. Muda a capacidade para 5 e testa dois valores à tua escolha.

Qual dos teus testes revelaria o erro logo na primeira execução? Porquê?

___

- [ ] Verifiquei a correção com os mesmos dados que revelaram o erro.

<details><summary>Consultar dica</summary>

Com 8 lugares, os números de 1 a 8 devem dar 1 página. Quanto podes somar a cada número antes de dividir por 8 para obter esse resultado?

<details><summary>Ver solução</summary>

```python
paginas = (fotografias + capacidade - 1) // capacidade
print(paginas)
```

Para 0, 8 e 9 fotografias, a versão inicial dá 1, 2 e 2. A correta dá 0, 1 e 2. A versão inicial conta uma página a mais em todos os múltiplos da capacidade, incluindo zero.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Espaço para imagens · 10 min

Uma imagem tem 640 colunas e 480 linhas de píxeis. Cada píxel ocupa 3 bytes. Ignora a compressão e os cabeçalhos. Calcula o tamanho de uma imagem e quantas imagens completas cabem em 10 MiB. Um MiB tem `1024 ** 2` bytes.

Testa primeiro com uma imagem de 2 por 2 píxeis. Quantos bytes esperas? ____

<details><summary>Consultar dica</summary>

Calcula os bytes de uma imagem antes de dividir o espaço disponível pelo tamanho dessa imagem.

<details><summary>Ver solução</summary>

```python
tamanho = 640 * 480 * 3
espaco = 10 * 1024 ** 2
print(tamanho, espaco // tamanho)
```

Uma imagem de 2 por 2 ocupa 12 bytes. A imagem maior ocupa 921600 bytes. Cabem 11 imagens completas.

</details>

</details>

### B. Um vídeo acaba depois da meia-noite · 10 min

Um vídeo começa às 23 h 58 min 40 s e dura 200 segundos. Calcula a hora de fim num relógio de 24 horas. Converte a hora inicial em segundos e usa o resto da divisão pelo número de segundos de um dia.

Hora de fim prevista ____   Resultado ____

Escolhe uma duração que faça o vídeo acabar exatamente à meia-noite e volta a testar.

<details><summary>Consultar dica</summary>

Um dia tem 86400 segundos. O resto da divisão por esse valor dá os segundos decorridos desde a última meia-noite.

<details><summary>Ver solução</summary>

```python
inicio = 23 * 3600 + 58 * 60 + 40
fim = (inicio + 200) % 86400
print(fim // 3600, fim % 3600 // 60, fim % 60)
```

O vídeo acaba às 00 h 02 min 00 s. Com 80 segundos de duração acabaria à meia-noite.

</details>

</details>

### C. Da posição à linha e à coluna · 10 min

Uma grelha tem 8 colunas. As posições são numeradas da esquerda para a direita, linha a linha. As posições, as linhas e as colunas começam em 0.

Calcula a linha e a coluna das posições 0, 7, 8 e 19. Depois escreve a expressão inversa para recuperar a posição a partir da linha e da coluna.

Que par de posições testa a passagem da primeira linha para a segunda?

___

<details><summary>Consultar dica</summary>

Quantas linhas completas existem antes desta posição? Quantos lugares avançaste na linha atual?

<details><summary>Ver solução</summary>

```python
posicao = 19
linha = posicao // 8
coluna = posicao % 8
print(linha, coluna, linha * 8 + coluna)
```

Os pares são `(0, 0)`, `(0, 7)`, `(1, 0)` e `(2, 3)`. As posições 7 e 8 testam a mudança de linha.

</details>

</details>
