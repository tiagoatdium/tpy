# 02 · Entrada e saída de dados, conversões e testes com assert

*Semana 01 · Aula B · 90 min*

Na ficha anterior, alteraste valores no código para testar o programa. Agora vais ler dados na consola e pôr o Python a verificar os resultados.

Clica em **Começar**. Abre os ficheiros desta aula em `semana01/b`. Usa **Ctrl+R** para executar o ficheiro aberto. Se precisares, abre **Consultar dica** e tenta novamente antes de escolher **Ver solução**.

## 1. Recorda os tipos e as operações · 5 min

Prevê o valor e o tipo de cada expressão. Depois clica na expressão e carrega em Enter na consola. Usa `type(...)` para conferir o tipo.

| Expressão | Valor previsto | Tipo previsto | Observação |
| --- | --- | --- | --- |
| `8 / 2` | | | |
| `8 // 2` | | | |
| `8 % 3` | | | |
| `"8" + "2"` | | | |

<details><summary>Consultar dica</summary>

Compara `type(8 / 2)` com `type(8 // 2)`. Na última linha, repara nas aspas.

<details><summary>Ver solução</summary>

Os resultados são `4.0` do tipo `float`, `4` do tipo `int`, `2` do tipo `int` e `"82"` do tipo `str`. A última expressão junta dois textos.

</details>

</details>

## 2. Lê um valor com input · 10 min

Executa `main.py`. Quando aparecer a pergunta, escreve `2049` sem aspas e carrega em Enter. Lê a última linha do erro e clica na ligação para o programa.

`input` mostra uma pergunta, espera pela resposta e devolve **texto**. Na consola, experimenta uma linha de cada vez. Quando o programa pedir um código, escreve `007`.

```python
>>> codigo = input("Código? ")
>>> codigo
>>> type(codigo)
>>> codigo + codigo
```

Que resultado deu a última expressão? ____

Em `main.py`, coloca `print(texto, type(texto))` logo depois da leitura. Volta a executar com `2049`. Observa o tipo antes do erro. A operação `//` precisa de números.

Que valor deves converter antes da divisão? ____

<details><summary>Consultar dica</summary>

Segue o valor que sai de `input`. A instrução `tamanho = texto` muda o tipo do valor?

<details><summary>Ver solução</summary>

`codigo + codigo` dá `"007007"`. A entrada `2049` fica guardada como `"2049"` em `texto`. A atribuição conserva o tipo `str`. É preciso converter esse texto num número inteiro antes de o dividir.

</details>

</details>

## 3. Converte texto e números · 10 min

Abre `conversoes.py`. `int` converte para inteiro, `float` para número de vírgula flutuante e `str` para texto. Executa o exemplo e compara o código original com o código convertido.

Prevê o que acontece em cada linha da tabela. Testa cada expressão na consola. Se ocorrer um erro, regista o nome do erro e continua.

| Expressão | Previsão | Valor e tipo ou erro |
| --- | --- | --- |
| `int("42")` | | |
| `float("42")` | | |
| `int(3.9)` | | |
| `int(-3.9)` | | |
| `str(42)` | | |
| `int("3.9")` | | |
| `float("3,9")` | | |
| `int("Python")` | | |

Um `TypeError` indica que uma operação recebeu um tipo incompatível. Um `ValueError` pode surgir quando a conversão aceita texto, mas o conteúdo não representa um número no formato esperado.

Volta a `main.py`. Corrige a atribuição a `tamanho` para converter a entrada num inteiro. Testa com `2049`.

Em que situação preferes guardar `"007"` como texto?

___

<details><summary>Consultar dica</summary>

Experimenta `int("007")` e depois `str(7)`. Compara ainda `int(3.9)` com `int("3.9")`.

<details><summary>Ver solução</summary>

Por ordem, obténs `42`, `42.0`, `3`, `-3` e `"42"`. As últimas três expressões dão `ValueError`. Ao receber um número, `int` descarta a parte fracionária. Ao receber texto, espera a escrita de um inteiro.

Para um identificador como `"007"`, os zeros podem ser importantes. Para contar bytes, usa `tamanho = int(texto)`.

</details>

</details>

## 4. Apresenta os resultados · 10 min

Abre `formatacao.py`. O programa pede o nome e o tamanho de um ficheiro. Usa inteiros não negativos para os tamanhos.

`print` mostra os valores separados por espaços. Numa f-string, o `f` antes das aspas permite incluir expressões entre chavetas.

```python
nome = "mapa.png"
tamanho = 2500
print(nome, tamanho)
print(f"{nome} ocupa {tamanho} bytes.")
```

1. Completa o programa para calcular os blocos completos de 1024 bytes e o resto. Usa as variáveis `completos` e `sobra`.
2. Para `mapa.png` e `2500`, apresenta exatamente estas duas linhas.

```text
mapa.png ocupa 2500 bytes.
Blocos completos = 2 | Bytes de sobra = 452
```

3. Retira o `f` de uma das mensagens. O que aparece em vez dos valores? Repõe o `f`.

Prevê o resultado para 1023 e para 1024 bytes. Executa duas vezes.

| Bytes | Saída prevista | Saída observada |
| --- | --- | --- |
| 1023 | | |
| 1024 | | |

<details><summary>Consultar dica</summary>

Faz as contas antes dos dois `print`. Escreve as unidades fora das chavetas.

<details><summary>Ver solução</summary>

Depois das duas leituras, usa este bloco.

```python
completos = tamanho // 1024
sobra = tamanho % 1024
print(f"{nome} ocupa {tamanho} bytes.")
print(f"Blocos completos = {completos} | Bytes de sobra = {sobra}")
```

Sem o `f` aparecem as próprias chavetas e o texto entre elas. Com 1023 bytes obténs 0 blocos e sobram 1023 bytes. Com 1024 obténs 1 bloco e sobram 0 bytes.

</details>

</details>

## 5. Compara valores · 5 min

`=` atribui um valor. `==` compara dois valores e devolve `True` ou `False`. Estes dois valores têm o tipo `bool`.

```python
>>> n = 4
>>> n == 5
>>> n
>>> type(n == 5)
```

Prevê as respostas. `<` significa «menor do que», `<=` inclui a igualdade e `>=` significa «maior ou igual a».

| Expressão | Previsão | Resultado |
| --- | --- | --- |
| `4 == 4.0` | | |
| `"4" == 4` | | |
| `type(4.0) == int` | | |
| `4 < 4` | | |
| `4 <= 4` | | |

Depois de avaliar `n == 5`, que valor continua guardado em `n`? ____

<details><summary>Consultar dica</summary>

Compara primeiro os valores numéricos. Depois compara os tipos com `type`. A segunda linha da tabela tem aspas de um só lado.

<details><summary>Ver solução</summary>

Os resultados são `True`, `False`, `False`, `False` e `True`. Os números `4` e `4.0` têm o mesmo valor e tipos diferentes. A comparação `n == 5` não altera `n`, que continua a valer 4.

</details>

</details>

## 6. Escreve os primeiros testes com assert · 10 min

Um teste compara o que o programa fez com o que esperavas. Calcula o valor esperado antes de escrever o teste.

```python
>>> 2049 // 1024 == 2
>>> assert 2049 // 1024 == 2
>>> assert 2049 / 1024 == 2
```

Quando o teste passa, a consola volta a mostrar `>>>`. Quando falha, aparece `AssertionError`.

Abre `testes.py`. Podes juntar uma mensagem ao teste para identificar a falha.

```python
assert completos == 2, "Esperava dois blocos completos"
```

1. Prevê qual dos dois testes de `testes.py` vai falhar. Executa e lê a mensagem. O último `print` chegou a correr?
2. Confere o resto à mão. Corrige o cálculo ou o valor esperado, conforme a causa do erro.
3. Acrescenta um teste para confirmar que `completos` tem o tipo `int`.
4. Substitui temporariamente `//` por `/`. Repete os testes e repõe o operador correto.

Escolhe um tamanho que distinga `/` de `//`. Escreve na consola um teste com o valor esperado calculado à mão.

___

- [ ] Vi o teste falhar com o operador errado e passar com o correto.

<details><summary>Consultar dica</summary>

Dois blocos ocupam 2048 bytes. Quantos bytes faltam para chegar a 2049? Compara essa conta com o valor escrito no segundo teste.

<details><summary>Ver solução</summary>

O cálculo do resto está correto. O segundo teste espera 0, mas sobra 1 byte. A falha interrompe a execução antes do último `print`.

```python
assert sobra == 1, "Esperava um byte de sobra"
assert type(completos) == int
```

Outro caso possível é `assert 1025 // 1024 == 1`. Se usares `/`, o valor é maior do que 1.

</details>

</details>

## 7. Calcula a duração de uma transferência · 10 min

Abre `transferencia.py`. O programa deve pedir o tamanho de um ficheiro em MiB e a velocidade em MiB por segundo. Admite tamanhos não negativos e velocidades positivas. Ambos podem ter parte decimal.

A duração em segundos é o tamanho dividido pela velocidade. Para mostrar duas casas decimais usa `print(f"{duracao:.2f} s")`. A formatação só altera o texto apresentado.

1. Prevê a saída para cada caso.
2. Implementa o programa. Na consola, escreve o ponto decimal.
3. Depois de cada execução, usa `assert` na consola para comparar `duracao` com o valor esperado antes da formatação.

| MiB | MiB/s | Saída prevista | Saída observada |
| --- | --- | --- | --- |
| 12 | 4 | | |
| 5 | 2 | | |
| 1.5 | 4 | | |
| 0 | 8 | | |

Para 1.5 MiB a 4 MiB/s, compara `duracao` com o que aparece no ecrã. Que valor usarias num cálculo seguinte?

___

<details><summary>Consultar dica</summary>

Converte ambas as entradas com `float`. Guarda o quociente antes de criar a mensagem.

<details><summary>Ver solução</summary>

```python
tamanho = float(input("Tamanho em MiB? "))
velocidade = float(input("Velocidade em MiB/s? "))
duracao = tamanho / velocidade
print(f"{duracao:.2f} s")
```

As saídas são `3.00 s`, `2.50 s`, `0.38 s` e `0.00 s`. Para o terceiro caso, `assert duracao == 0.375` passa. Usa o valor guardado para não perder precisão.

</details>

</details>

## 8. Verifica uma propriedade geral · 10 min

Na ficha 1 verificaste à mão se os blocos e o resto permitiam recuperar o tamanho inicial. Agora vais automatizar essa verificação em `blocos.py`.

Para qualquer tamanho inteiro não negativo e blocos de 1024 bytes, devem cumprir-se duas regras.

- Os bytes dos blocos completos mais o resto dão o tamanho inicial.
- O resto é pelo menos 0 e menor do que 1024.

A comparação `0 <= sobra < bloco` verifica os dois limites do resto. Escreve um `assert` por regra e testa 0, 1023, 1024 e 1025 bytes.

Agora força um erro. Acrescenta estas duas linhas **antes** dos testes e executa com 2049 bytes.

```python
completos = completos - 1
sobra = sobra + bloco
```

Que teste continua a passar? Por que motivo o outro é necessário?

___

Retira as duas linhas e volta a executar os testes.

<details><summary>Consultar dica</summary>

Se retirares um bloco e transferires os seus bytes para o resto, o total muda? Quanto passa a valer o resto?

<details><summary>Ver solução</summary>

```python
assert completos * bloco + sobra == tamanho
assert 0 <= sobra < bloco
```

Com o erro, 1 bloco e 1025 bytes ainda somam 2049. O primeiro teste passa. O segundo falha porque no resto ainda cabe um bloco completo.

</details>

</details>

## 9. Encontra um erro que passa num teste · 10 min

Em `erros.py`, `completos` deve ser um inteiro. Executa com 1024 e, na consola, escreve `assert completos == 1`. Depois consulta `type(completos)`.

| Bytes | Blocos esperados | Resto esperado | Valor e tipo de completos |
| --- | --- | --- | --- |
| 0 | | | |
| 1 | | | |
| 1023 | | | |
| 1024 | | | |
| 1025 | | | |
| 2048 | | | |

1. Preenche as previsões e executa o programa para cada tamanho.
2. Escolhe um caso em que o valor esteja certo e o tipo errado. Escreve dois testes na consola, um para o valor e outro para o tipo.
3. Escolhe um tamanho que também revele o erro no valor. Corrige a operação no ficheiro. Repete os dois casos.

Que informação se perderia se só verificasses `completos == 1` para 1024 bytes?

___

<details><summary>Consultar dica</summary>

Na ficha 1 observaste que `8 / 2` e `8 // 2` produzem valores escritos de formas diferentes. Recorda o resultado de `4 == 4.0`.

<details><summary>Ver solução</summary>

Com 1024 bytes, o programa inicial calcula `1.0`. O primeiro teste passa e o segundo falha.

```python
>>> assert completos == 1
>>> assert type(completos) == int
```

Com 1025 bytes, até o valor está errado. Corrige para `completos = tamanho // 1024`. Os pares de blocos e resto da tabela são `(0, 0)`, `(0, 1)`, `(0, 1023)`, `(1, 0)`, `(1, 1)` e `(2, 0)`.

</details>

</details>

## 10. Divide uma mensagem em pacotes · 10 min

Abre `pacotes.py`. Cada pacote leva até 1000 bytes da mensagem e acrescenta 20 bytes de cabeçalho. Só se transmitem os dados e os cabeçalhos. Uma mensagem vazia usa zero pacotes.

Antes de programar, escolhe cinco tamanhos. Inclui zero e valores de ambos os lados do ponto em que passa a ser necessário um segundo pacote.

| Bytes | Pacotes | Bytes de cabeçalhos | Total transmitido | Espaço livre no último |
| --- | --- | --- | --- | --- |
| | | | | |
| | | | | |
| | | | | |
| | | | | |
| | | | | |

Lê o tamanho em bytes e mostra os quatro resultados. Quando não há pacotes, o espaço livre é zero. Usa apenas as operações das duas primeiras fichas.

Escreve duas verificações no programa. O espaço livre tem de estar entre 0 e 999 bytes. Os dados e o espaço livre devem preencher a capacidade dos pacotes usados.

- [ ] Comparei os quatro resultados com as minhas cinco previsões.
- [ ] Confirmei um caso com um pacote exatamente cheio e outro com mais um byte.

<details><summary>Consultar dica</summary>

Recorda o álbum da ficha 1. Quantas páginas seriam necessárias se cada uma tivesse 1000 lugares? A capacidade não usada não entra no total transmitido.

<details><summary>Ver solução</summary>

```python
tamanho = int(input("Bytes da mensagem? "))
capacidade = 1000
cabecalho = 20
pacotes = (tamanho + capacidade - 1) // capacidade
extra = pacotes * cabecalho
total = tamanho + extra
livre = pacotes * capacidade - tamanho
assert 0 <= livre < capacidade
assert tamanho + livre == pacotes * capacidade
print(f"Pacotes = {pacotes}")
print(f"Bytes de cabeçalhos = {extra}")
print(f"Total transmitido = {total}")
print(f"Espaço livre = {livre}")
```

Experimenta 0, 1, 999, 1000 e 1001 bytes. Com 1001 bytes são necessários 2 pacotes, 40 bytes de cabeçalhos e 1041 bytes transmitidos. Sobram 999 lugares no último pacote.

</details>

</details>

## Reserva · Três desafios opcionais

### A. Converte unidades de armazenamento · 10 min

Lê um número inteiro de bytes. Mostra o tamanho em KiB, MiB e GiB. Cada unidade vale 1024 vezes a anterior. Testa uma quantidade que dê exatamente 1 MiB e outra que dê meio GiB.

<details><summary>Consultar dica</summary>

Para passar à unidade seguinte, divide por 1024. Conserva a parte decimal.

<details><summary>Ver solução</summary>

```python
tamanho = int(input("Bytes? "))
kib = tamanho / 1024
mib = kib / 1024
gib = mib / 1024
print(f"{kib} KiB, {mib} MiB, {gib} GiB")
```

1048576 bytes dão 1 MiB. 536870912 bytes dão 0.5 GiB.

</details>

</details>

### B. Alinha uma tabela · 10 min

Apresenta três nomes de ficheiros e os respetivos tamanhos em MiB. Reserva 15 posições para o nome e 10 para o tamanho, com duas casas decimais. Experimenta nomes de comprimentos diferentes.

<details><summary>Consultar dica</summary>

Numa f-string, `{nome:<15}` alinha o texto à esquerda e `{valor:>10.2f}` alinha o número à direita. Define um par de valores por linha.

<details><summary>Ver solução</summary>

```python
print(f"{'mapa.png':<15}{1.25:>10.2f}")
print(f"{'dados.csv':<15}{12:>10.2f}")
print(f"{'a.txt':<15}{0.5:>10.2f}")
```

As casas decimais ficam alinhadas porque todos os números ocupam a mesma largura e usam a mesma precisão.

</details>

</details>

### C. Descobre o teste que falta · 15 min

Este programa deve converter segundos em minutos completos e segundos restantes. Os dois testes passam para 120 segundos.

```python
total = 120
minutos = total // 60
segundos = 0
assert minutos == 2
assert segundos == 0
```

Escolhe um valor que revele o erro. Adapta os resultados esperados antes de executar. Corrige o programa e verifica tanto o caso original como o novo.

<details><summary>Consultar dica</summary>

Escolhe uma duração que tenha segundos além dos minutos completos. Qual das duas variáveis nunca depende de `total`?

<details><summary>Ver solução</summary>

Com 121 segundos, o teste do resto deve esperar 1. A versão inicial devolve 0. A correção é calcular também o resto a partir do total.

```python
total = 121
minutos = total // 60
segundos = total % 60
assert minutos == 2
assert segundos == 1
```

Para repetir o caso de 120 segundos, altera o total e volta a esperar 0 segundos de resto.

</details>

</details>
