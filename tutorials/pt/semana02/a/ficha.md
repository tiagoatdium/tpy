# 03 · Funções, parâmetros e âmbito das variáveis

*Semana 02 · Aula A · 90 min*

Até agora, para testar outro valor, alteravas o programa ou voltavas a escrever os dados. Com uma função, escreves o cálculo uma vez e testas vários casos na mesma execução.

Clica em **Começar**. Abre os ficheiros desta aula em `semana02/a`. Faz sempre a previsão antes de executar. Se precisares, abre **Consultar dica** e tenta novamente antes de escolher **Ver solução**.

## 1. Reconhece chamadas que já usaste · 5 min

`int("25")` é uma **chamada** da função `int`. O valor entre parênteses é o **argumento**. A função **devolve** um valor que podes usar noutra expressão.

Prevê cada valor. Depois clica na expressão e carrega em Enter na consola.

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `int("25") + 5` | | |
| `str(25) + "5"` | | |
| `int(float("3.9"))` | | |
| `0 <= int("60") < 60` | | |

Na terceira linha, que função é executada primeiro? ____

Escreve uma expressão com duas chamadas que transforme o texto `"7"` no texto `"8"`. ________________________

<details><summary>Consultar dica</summary>

A chamada de dentro dá o argumento à chamada de fora. Para somar 1 a `"7"`, que tipo de valor precisas de obter primeiro?

<details><summary>Ver solução</summary>

Os resultados são `30`, `'255'`, `3` e `False`. Na terceira linha, `float` devolve 3.9 e `int` recebe esse valor. A última comparação é falsa porque 60 não é menor do que 60.

```python
>>> str(int("7") + 1)
```

A consola mostra `'8'`. `int` devolve 7, a soma dá 8 e `str` devolve o texto.

</details>

</details>

## 2. Descobre quando corre uma função · 5 min

`def` define uma função. O **corpo**, indentado com dois espaços, só corre quando a função é chamada.

```python
def avisar(nome):
  print("A guardar", nome)
```

O **parâmetro** `nome` recebe o argumento da chamada. Há funções sem parâmetros. As linhas fora das funções formam o **programa principal**.

Abre `ordem.py` e escreve a saída prevista.

___

1. Executa. Corrige a instrução que não mostra nada nem dá erro.
2. Passa `avisar("mapa.png")` para antes do primeiro `def`. Prevê e executa. Que erro aparece? ____________ Repõe a linha.

<details><summary>Consultar dica</summary>

Compara as duas linhas em que aparece `separar` depois de «Início». No passo 2, lê o ficheiro de cima para baixo. A função já existe quando o Python chega à chamada?

<details><summary>Ver solução</summary>

O programa inicial mostra estas linhas.

```text
Início
A guardar mapa.png
-----
A guardar notas.txt
Fim
```

A linha `separar` só refere a função. Para a chamar, escreve `separar()`. Os parênteses ficam vazios porque a função não tem parâmetros. No passo 2 ocorre um `NameError` antes de «Início», porque o Python lê o ficheiro de cima para baixo e ainda não executou o `def`.

</details>

</details>

## 3. Escreve a tua primeira função · 5 min

`return` termina a chamada e entrega um valor a quem chamou a função. Aqui, `dobro(4)` devolve 8.

```python
def dobro(n):
  resultado = 2 * n
  return resultado
```

Em `temperatura.py`, escreve `celsius(fahrenheit)`, que converte a temperatura de um processador para graus Celsius. Subtrai 32, multiplica por 5 e divide por 9.

Calcula à mão os valores da tabela e acrescenta um caso teu. Escreve um `assert` por linha.

| Fahrenheit | Celsius previsto |
| --- | --- |
| 212 | |
| -40 | |
| 36.5 | |
| | |

<details><summary>Consultar dica</summary>

Em que ordem calcula o Python `fahrenheit - 32 * 5 / 9`? Recorda a média da ficha 1. Para o teu caso, escolhe uma temperatura fácil de converter à mão.

<details><summary>Ver solução</summary>

```python
def celsius(fahrenheit):
  return (fahrenheit - 32) * 5 / 9


assert celsius(212) == 100
assert celsius(-40) == -40
assert celsius(36.5) == 2.5
assert celsius(32) == 0
```

Sem os parênteses, só o 32 seria multiplicado por 5 e dividido por 9. Os quatro testes falhariam. Com 32 graus, por exemplo, obterias cerca de 14.2 em vez de zero.

</details>

</details>

## 4. Compara mostrar com devolver · 10 min

Abre `main.py`. A função deve indicar quantos blocos completos de 1024 bytes cabem num ficheiro. Prevê o que mostra cada `print` e executa.

| Instrução | Previsão | Observado |
| --- | --- | --- |
| print dentro da função | | |
| print no programa principal | | |

Uma função que termina sem `return` devolve `None`, o valor que indica a ausência de resultado.

1. No fim, escreve um `assert` que exija 2 blocos para 2049 bytes. O ecrã mostra 2. O teste passa?
2. Na consola, usa o resultado numa conta. Lê a última linha do erro.

```python
>>> blocos_completos(2049) + 1
```

3. Corrige a função sem alterar o programa principal. Repete o teste e acrescenta outro à tua escolha.
4. Logo a seguir ao `return`, acrescenta `print("Contagem terminada")` com a mesma indentação. Prevê, executa e retira a linha.

Que erro na fórmula revela o teste que escolheste? O que descobriste no passo 4?

___

<details><summary>Consultar dica</summary>

O número no ecrã foi escrito pelo `print` da função. O que ficou guardado em `valor`? Procura no exercício 3 a instrução que entrega um valor a quem chamou a função.

<details><summary>Ver solução</summary>

```python
def blocos_completos(tamanho):
  completos = tamanho // 1024
  return completos


valor = blocos_completos(2049)
print("Valor devolvido", valor)
assert blocos_completos(2049) == 2
assert blocos_completos(1023) == 0
```

A versão inicial mostra 2 e devolve `None`. Por isso, o teste dá `AssertionError` e a soma dá `TypeError`. O caso de 1023 bytes falha se a fórmula arredondar para cima. A mensagem do passo 4 não aparece porque `return` termina logo a chamada.

</details>

</details>

## 5. Escolhe os argumentos pela ordem ou pelo nome · 10 min

Os argumentos são atribuídos aos parâmetros pela ordem. Também podes indicar o nome do parâmetro, depois dos argumentos sem nome. Um parâmetro pode ter um **valor por omissão**, usado quando a chamada não dá outro. No `def`, esses parâmetros ficam no fim.

```python
def etiqueta(nome, sinal="#"):
  return sinal + nome
```

`etiqueta("python")` devolve `"#python"`. `etiqueta(sinal="@", nome="python")` devolve `"@python"`.

Em `transferencia.py`, escreve `duracao(tamanho, velocidade)`, que divide o tamanho em MiB pela velocidade em MiB/s e devolve os segundos.

1. Escreve dois testes, um deles com tamanho 0.
2. Acrescenta o parâmetro `espera`, os segundos que o servidor demora a responder, e soma-o à duração. Testa 2 segundos de espera. Os testes anteriores têm de passar **sem alterações**.
3. Prevê e experimenta cada chamada na consola.

| Chamada | Previsão | Valor ou erro |
| --- | --- | --- |
| `duracao(12, 4)` | | |
| `duracao(4, 12)` | | |
| `duracao(velocidade=4, tamanho=12)` | | |
| `duracao(12, espera=2, velocidade=4)` | | |
| `duracao(12)` | | |

Na segunda linha, trocar os argumentos não dá erro. Escreve um teste que passe apesar dessa troca. ______________________________

<details><summary>Consultar dica</summary>

Que valor deve ter a espera para não alterar os testes antigos? Para esconder a troca, pensa em dois argumentos que não se distingam.

<details><summary>Ver solução</summary>

```python
def duracao(tamanho, velocidade, espera=0):
  return tamanho / velocidade + espera


assert duracao(12, 4) == 3
assert duracao(0, 8) == 0
assert duracao(12, 4, 2) == 5
```

As chamadas da tabela dão `3.0`, `0.3333333333333333`, `3.0`, `5.0` e `TypeError`. Falta a velocidade na última. `assert duracao(5, 5) == 1` passa com qualquer ordem. Para revelar a troca, escolhe valores diferentes.

</details>

</details>

## 6. Segue as variáveis de uma chamada · 10 min

Os parâmetros e as variáveis criadas no corpo são **locais**. Cada chamada cria as suas, que desaparecem no fim. O **âmbito** de uma variável é a parte do programa onde a podes usar.

Abre `pontos.py`. O jogador tem 100 pontos e recebe 50 de bónus. Que número aparece? ____ Executa.

Avança passo a passo com **Alt+R** e **Alt+→**. No painel **Variáveis**, em **Tabela**, clica em «programa principal», na lista das chamadas em curso, para veres as suas variáveis. Usa um traço se a variável não existir.

| Momento | pontos na função | pontos no programa principal |
| --- | --- | --- |
| No início da chamada | | |
| Antes do return | | |
| Depois da chamada | | |

1. Escreve no fim um `assert` que exija 150 pontos e vê-o falhar. Corrige o programa principal **sem alterar a função**.
2. Acrescenta `print(extra)` no fim. Prevê, executa e retira a linha.
3. Na função, muda `pontos` para `valor`, no parâmetro e no corpo. Tens de mudar o programa principal?

Por que motivo a atribuição dentro da função não alterou os pontos do jogador?

___

<details><summary>Consultar dica</summary>

A função devolve o valor novo. O que faz a linha `com_bonus(pontos)` com esse valor? Compara com a linha em que `main.py` chama a função.

<details><summary>Ver solução</summary>

Aparece 100. Os pares da tabela são `(100, 100)`, `(150, 100)` e `(–, 100)`. Há duas variáveis com o mesmo nome e a atribuição só altera a local. O programa principal tem de guardar o valor devolvido.

```python
pontos = 100
pontos = com_bonus(pontos)
print("Pontos do jogador", pontos)
assert pontos == 150
```

`print(extra)` dá `NameError` porque `extra` só existe durante a chamada. Mudar o nome do parâmetro não afeta o programa principal.

</details>

</details>

## 7. Retira uma dependência escondida · 5 min

Uma função pode ler uma variável **global**, criada fora das funções.

Em `impressao.py`, uma página a preto custa 5 cêntimos e uma a cores custa 15. Executa. O teste passa. O custo do relatório está certo? ____

1. Copia o `assert` para o fim e executa. A chamada é igual. E o resultado?
2. Passa o preço a `custo` através de um segundo parâmetro e elimina a variável global. Adapta as chamadas.

Por que razão o teste inicial não revelou o erro?

___

<details><summary>Consultar dica</summary>

Quanto vale `preco` na primeira chamada `custo(10)`? E na última? O cálculo deve receber tudo aquilo de que precisa através dos parâmetros.

<details><summary>Ver solução</summary>

```python
def custo(paginas, preco):
  return paginas * preco


assert custo(10, 5) == 50
print("Fotografias a cores", custo(2, 15))
print("Relatório a preto", custo(10, 5))
assert custo(10, 5) == 50
```

A versão inicial mostra 30 e 150, em vez de 30 e 50. O teste corria antes de `preco` passar a 15. A mesma chamada dava 50 no início e 150 no fim. Agora `preco` é um parâmetro e o resultado depende só dos argumentos.

</details>

</details>

## 8. Compõe três funções · 10 min

Um vídeo sem compressão é uma sequência de imagens com 3 bytes por píxel. O ritmo é o número de imagens por segundo.

Escreve estas funções em `video.py`. A segunda chama a primeira e a terceira chama a segunda.

- `bytes_imagem(largura, altura)` devolve os bytes de uma imagem.
- `bytes_video(largura, altura, ritmo, segundos)` devolve os bytes de um vídeo.
- `segundos_completos(espaco, largura, altura, ritmo)` devolve quantos segundos completos cabem em `espaco` bytes.

Usa imagens de 2 por 2 píxeis e 10 imagens por segundo. Calcula à mão e testa os bytes de uma imagem e de um vídeo de 3 segundos. Testa também o menor espaço em que cabem 4 segundos e um byte a menos.

Prevê a tabela para a chamada com o menor espaço. Executa o ficheiro. No painel **Variáveis**, escolhe **Chamadas** e faz essa chamada na consola. Por baixo de cada caixa ficam as chamadas que essa função fez.

| Função | Argumentos | Valor devolvido |
| --- | --- | --- |
| segundos_completos | | |
| bytes_video | | |
| bytes_imagem | | |

Qual é a primeira a devolver um valor? __________________

<details><summary>Consultar dica</summary>

Para saber quantos segundos cabem, precisas dos bytes de um só segundo. Que argumentos deves dar a `bytes_video` para os obter?

<details><summary>Ver solução</summary>

```python
def bytes_imagem(largura, altura):
  return largura * altura * 3


def bytes_video(largura, altura, ritmo, segundos):
  return bytes_imagem(largura, altura) * ritmo * segundos


def segundos_completos(espaco, largura, altura, ritmo):
  return espaco // bytes_video(largura, altura, ritmo, 1)


assert bytes_imagem(2, 2) == 12
assert bytes_video(2, 2, 10, 3) == 360
assert segundos_completos(480, 2, 2, 10) == 4
assert segundos_completos(479, 2, 2, 10) == 3
```

Em **Chamadas** vês `segundos_completos(480, 2, 2, 10)`, `bytes_video(2, 2, 10, 1)` e `bytes_imagem(2, 2)`, que devolvem 4, 120 e 12. A primeira a começar é a última a terminar, porque espera pelas outras duas.

</details>

</details>

## 9. Separa a leitura, o cálculo e a apresentação · 10 min

Em `pacotes.py`, o cálculo da ficha 2 foi copiado para tratar um pedido e uma resposta. Cada pacote leva até 1000 bytes da mensagem e mais 20 de cabeçalho.

1. Com 500 e 800 bytes, os totais estão certos. Encontra dois tamanhos que deem um total errado.

| Pedido | Resposta | Totais esperados | Totais observados |
| --- | --- | --- | --- |
| | | | |

2. Escreve uma função que receba o tamanho de uma mensagem e devolva o total transmitido. Dá-lhe um nome em minúsculas, com `_` entre palavras, que diga o que devolve. Aplica a conclusão do exercício 7 à capacidade e ao cabeçalho.
3. Acrescenta uma **docstring**, um texto entre três aspas na primeira linha do corpo que diz o que a função devolve. Indica a unidade.

```python
def dobro(n):
  """Devolve o dobro de n."""
  return 2 * n
```

4. Antes do primeiro `input`, testa a mensagem vazia e os dois lados da passagem de um para dois pacotes.
5. No programa principal, substitui as duas cópias por chamadas e repete o caso da tabela.

- [ ] A função não usa `input`, `print` nem variáveis globais.

<details><summary>Consultar dica</summary>

Experimenta mensagens que precisem de números de pacotes diferentes e compara as duas cópias linha a linha. A capacidade e o cabeçalho costumam ser iguais. Que tipo de parâmetro viste no exercício 5 para essa situação?

<details><summary>Ver solução</summary>

Com 500 e 2500 bytes devias obter 520 e 2560. O programa inicial mostra 520 e 2520, porque a segunda cópia usa `pacotes_pedido`.

```python
def total_transmitido(tamanho, capacidade=1000, cabecalho=20):
  """Devolve os bytes transmitidos, incluindo os cabeçalhos."""
  pacotes = (tamanho + capacidade - 1) // capacidade
  return tamanho + pacotes * cabecalho


assert total_transmitido(0) == 0
assert total_transmitido(1000) == 1020
assert total_transmitido(1001) == 1041

pedido = int(input("Bytes do pedido? "))
resposta = int(input("Bytes da resposta? "))
print(f"Pedido = {total_transmitido(pedido)} bytes")
print(f"Resposta = {total_transmitido(resposta)} bytes")
```

Com uma só fórmula, uma correção chega às duas mensagens. Os testes repetem-se em cada execução sem escreveres dados.

</details>

</details>

## 10. Projeta um programa para um parque de estacionamento · 20 min

Um parque cobra 40 cêntimos por cada período de 15 minutos **iniciado**. O programa lê a hora de entrada e a hora de saída, cada uma em horas e minutos. As duas são do mesmo dia. Para uma entrada às 9 h 50 e uma saída às 10 h 55, mostra estas duas linhas.

```text
Permanência = 1 h 5 min
Custo = 2.00 €
```

Outro parque cobra 75 cêntimos por cada período de 30 minutos iniciado. As tuas funções têm de servir para os dois parques.

Planeia antes de abrires `parque.py`. Usa pelo menos três funções, cada uma com uma só tarefa e uma docstring. Pelo menos uma deve chamar outra. Deixa a leitura e a apresentação no programa principal.

| Função e parâmetros | O que devolve e em que unidade | Um caso de teste |
| --- | --- | --- |
| | | |
| | | |
| | | |

Escreve os testes de cada função antes de passares à seguinte. Inclui estes casos.

- Uma permanência de 0 minutos e uma em que muda a hora.
- O custo de um período completo e o custo com mais um minuto.
- Um custo no segundo parque.

Que erro revela o teste do segundo parque que os outros não revelam?

___

- [ ] Os custos são inteiros em cêntimos. Só converti para euros ao mostrar o resultado.
- [ ] Todos os testes correm antes do primeiro `input`.

<details><summary>Consultar dica</summary>

Converte cada hora em minutos desde a meia-noite. Depois só precisas de uma subtração. Para contar os períodos iniciados, recorda as páginas usadas do álbum da ficha 1.

<details><summary>Ver solução</summary>

Esta é uma divisão possível.

```python
def minutos_do_dia(horas, minutos):
  """Devolve os minutos decorridos desde a meia-noite."""
  return horas * 60 + minutos


def permanencia(entrada, saida):
  """Devolve os minutos entre duas horas do dia, dadas em minutos."""
  return saida - entrada


def periodos(minutos, duracao=15):
  """Devolve o número de períodos iniciados."""
  return (minutos + duracao - 1) // duracao


def custo(minutos, preco=40, duracao=15):
  """Devolve o custo em cêntimos."""
  return periodos(minutos, duracao) * preco


assert minutos_do_dia(9, 50) == 590
assert permanencia(590, 590) == 0
assert permanencia(minutos_do_dia(9, 50), minutos_do_dia(10, 5)) == 15
assert periodos(0) == 0
assert custo(15) == 40
assert custo(16) == 80
assert custo(65) == 200
assert custo(65, preco=75, duracao=30) == 225

hora_entrada = int(input("Hora de entrada? "))
minuto_entrada = int(input("Minuto de entrada? "))
hora_saida = int(input("Hora de saída? "))
minuto_saida = int(input("Minuto de saída? "))

entrada = minutos_do_dia(hora_entrada, minuto_entrada)
saida = minutos_do_dia(hora_saida, minuto_saida)
tempo = permanencia(entrada, saida)
print(f"Permanência = {tempo // 60} h {tempo % 60} min")
print(f"Custo = {custo(tempo) / 100:.2f} €")
```

Se `custo` chamasse `periodos(minutos)` e se esquecesse de `duracao`, os testes do primeiro parque passavam na mesma. No segundo, o custo de 65 minutos seria 375 em vez de 225.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Estaciona durante a noite · 10 min

Um carro entra às 23 h 50 e sai às 0 h 5 do dia seguinte. A permanência é sempre inferior a 24 horas. Acrescenta ao exercício 10 um teste que exija 15 minutos e confirma que falha.

Na consola, experimenta `-5 % 60`. Cinco minutos antes da hora certa, o ponteiro dos minutos marca esse valor. Usa a mesma ideia com os 1440 minutos de um dia. Altera **uma só função**. Todos os testes anteriores têm de continuar a passar.

Se o carro sair exatamente 24 horas depois, que permanência obténs? Por que motivo os quatro números lidos não chegam para tratar esse caso?

___

<details><summary>Consultar dica</summary>

Que valor devolve a tua função neste caso? Quanto lhe falta para chegar a 15? Pensa na operação que transformou -5 em 55.

<details><summary>Ver solução</summary>

```python
def permanencia(entrada, saida):
  """Devolve os minutos até à saída, no mesmo dia ou no seguinte."""
  return (saida - entrada) % 1440


assert permanencia(1430, 5) == 15
assert permanencia(590, 605) == 15
```

A subtração dá -1425 e o resto da divisão por 1440 é 15. As permanências do mesmo dia já eram menores do que 1440 e não mudam. Com exatamente 24 horas obténs 0, tal como numa saída imediata. Só com as horas, os dois casos são iguais. Seria preciso ler também o dia.

</details>

</details>

### B. Conta as visitas a uma página · 10 min

Cria um ficheiro com **Novo ficheiro** e copia este programa. Prevê o que aparece e executa.

```python
visitas = 0


def registar():
  visitas = visitas + 1


registar()
registar()
print("Visitas", visitas)
```

1. Lê o nome do erro. Uma atribuição no corpo torna o nome local em toda a função. Que valor tem a variável local quando o Python calcula `visitas + 1`?
2. Troca a linha do corpo por `visitas = 1`. O erro desaparece. O total fica certo?
3. Reescreve a função com um parâmetro e um `return`. Conta duas visitas a uma página e uma visita a outra. Testa os dois totais.

___

<details><summary>Consultar dica</summary>

Recorda como o jogador do exercício 6 ficou com os pontos. O valor antigo entra pelo parâmetro e o novo sai pelo `return`. Assim, a mesma função serve para várias páginas.

<details><summary>Ver solução</summary>

O erro é `UnboundLocalError`. A variável local ainda não tem valor quando é lida. Com `visitas = 1`, cada chamada cria uma variável local e o programa mostra 0.

```python
def registar(visitas):
  return visitas + 1


pagina_a = 0
pagina_b = 0
pagina_a = registar(pagina_a)
pagina_a = registar(pagina_a)
pagina_b = registar(pagina_b)
assert pagina_a == 2
assert pagina_b == 1
```

</details>

</details>

### C. Mede distâncias num mapa · 15 min

A distância entre os pontos (x1, y1) e (x2, y2) é a raiz quadrada de (x2 − x1)² + (y2 − y1)². Em Python, `n ** 0.5` calcula a raiz quadrada de `n`.

Escreve `distancia(x1, y1, x2, y2)` e `perimetro(ax, ay, bx, by, cx, cy)`. A segunda devolve o perímetro de um triângulo e usa a primeira. Testa dois pontos iguais e o triângulo com vértices em (0, 0), (3, 0) e (3, 4).

Prevê cada valor. Duas destas chamadas usam os mesmos dois pontos da primeira. Quais?

| Chamada | Previsão | Resultado |
| --- | --- | --- |
| `distancia(0, 0, 3, 4)` | | |
| `distancia(3, 4, 0, 0)` | | |
| `distancia(0, 3, 0, 4)` | | |
| `distancia(y2=4, x2=3, y1=0, x1=0)` | | |

Um colega pensa que a ordem dos parâmetros é x1, x2, y1, y2. O teste com dois pontos iguais em (5, 5) mostrava-lhe o engano?

___

<details><summary>Consultar dica</summary>

Eleva cada diferença ao quadrado, soma e só depois calcula a raiz. Os parênteses são necessários. O perímetro é a soma de três distâncias.

<details><summary>Ver solução</summary>

```python
def distancia(x1, y1, x2, y2):
  """Devolve a distância entre dois pontos."""
  return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5


def perimetro(ax, ay, bx, by, cx, cy):
  """Devolve o perímetro de um triângulo."""
  ab = distancia(ax, ay, bx, by)
  bc = distancia(bx, by, cx, cy)
  ca = distancia(cx, cy, ax, ay)
  return ab + bc + ca


assert distancia(5, 5, 5, 5) == 0
assert distancia(0, 0, 3, 4) == 5
assert perimetro(0, 0, 3, 0, 3, 4) == 12
```

As chamadas dão `5.0`, `5.0`, `1.0` e `5.0`. A segunda troca os pontos e a quarta usa os nomes. A terceira mede a distância entre (0, 3) e (0, 4). Com quatro coordenadas iguais, qualquer ordem dá 0 e o teste não revela o engano. O teste com (0, 0) e (3, 4) revela-o, porque a troca daria 1.

</details>

</details>
