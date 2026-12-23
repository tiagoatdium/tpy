# Introdução à programação em Python

28 fichas de 90 minutos, duas por semana durante 14 semanas. Podes fazê-las por tua conta ou numa turma, ao teu ritmo, e começar sem experiência de programação.

## Começar no tpy

1. Carrega em **Fichas**. O curso já vem com o tpy. Se a lista estiver vazia, escolhe **Abrir pasta de fichas…** e seleciona a pasta `tutorials/pt`.
2. Escolhe uma pasta para o teu trabalho, fora da pasta do tpy. Em cada ficha, **Começar** copia os ficheiros iniciais para essa pasta. Edita a tua cópia.
3. A ficha fica ao lado do código. Se a janela for estreita, abre num separador. **F4** troca entre as duas vistas. **Ctrl+R** executa o ficheiro aberto e **F5** também serve. **Alt+R** inicia o passo a passo e **Alt+→** avança uma linha.
4. Com **F7**, confirma os pacotes necessários. Vais usar pytest a partir da ficha 04, Matplotlib na 22 e NumPy na 23. Se faltar algum, escolhe **Instalar pacote**. Depois de instalados, podes trabalhar sem rede.

## Experimentar e pedir ajuda

Clica numa linha que começa por `>>>` ou num trecho de código numa tabela. O tpy copia o exemplo para a consola. Podes alterá-lo antes de carregar em Enter. Para copiar só parte do texto, seleciona-a e usa Ctrl+C.

Se ficares com dúvidas, abre **Consultar dica** e tenta outra vez. Dentro da dica, **Ver solução** mostra uma forma de resolver o exercício. Fecha a solução e experimenta com outros dados. Abrir a ajuda não executa código nem preenche as respostas.

## Testar desde a primeira aula

Antes de executar, escolhe uma entrada e calcula o resultado esperado. Regista a previsão na ficha. Compara-a com o resultado do programa e explica qualquer diferença.

Na ficha 02 vais usar `assert`. A partir da 04, abre o ficheiro `test_*.py` da aula e acrescenta pelo menos um teste teu. Dá a cada teste um nome diferente que comece por `test_`. Usa **Ctrl+T** no ficheiro de testes para executar só esse ficheiro ou no programa para executar os testes da pasta. A tecla **F6** também serve.

Algumas funções estão incompletas e outras contêm erros propositados. Lê o primeiro teste que falhou, confirma o resultado esperado e corrige uma coisa de cada vez. Repete os testes anteriores. Mesmo que todos passem, procura um caso que ainda ninguém tenha testado.

## Aulas

| Semana | Aula A | Aula B |
| --- | --- | --- |
| 01 | [01 · Variáveis, expressões e tipos de dados](semana01/a/ficha.md) | [02 · Entrada e saída de dados, conversões e testes com assert](semana01/b/ficha.md) |
| 02 | [03 · Funções, parâmetros e âmbito das variáveis](semana02/a/ficha.md) | [04 · Módulos e testes unitários com pytest](semana02/b/ficha.md) |
| 03 | [05 · Lógica booleana e instruções condicionais](semana03/a/ficha.md) | [06 · Cadeias de caracteres e validação de texto](semana03/b/ficha.md) |
| 04 | [07 · Ciclos for e iteração sobre sequências](semana04/a/ficha.md) | [08 · Ciclos while e conversão para binário](semana04/b/ficha.md) |
| 05 | [09 · Listas e compreensões de listas](semana05/a/ficha.md) | [10 · Mutabilidade, referências, cópias e pilhas](semana05/b/ficha.md) |
| 06 | [11 · Dicionários, tuplos e contagem de frequências](semana06/a/ficha.md) | [12 · Conjuntos e índices invertidos](semana06/b/ficha.md) |
| 07 | [13 · Ficheiros, caminhos e tratamento de exceções](semana07/a/ficha.md) | [14 · Leitura e escrita de dados em CSV e JSON](semana07/b/ficha.md) |
| 08 | [15 · Ordenação por seleção e complexidade algorítmica](semana08/a/ficha.md) | [16 · Pesquisa linear e pesquisa binária](semana08/b/ficha.md) |
| 09 | [17 · Recursão e pilha de chamadas](semana09/a/ficha.md) | [18 · Árvores, filas e pesquisa em largura](semana09/b/ficha.md) |
| 10 | [19 · Classes, objetos e atributos de instância](semana10/a/ficha.md) | [20 · Métodos e encapsulamento](semana10/b/ficha.md) |
| 11 | [21 · Experiências aleatórias e estatística descritiva](semana11/a/ficha.md) | [22 · Visualização de dados com Matplotlib](semana11/b/ficha.md) |
| 12 | [23 · Arrays e matrizes com NumPy](semana12/a/ficha.md) | [24 · Processamento de imagens e vetorização com NumPy](semana12/b/ficha.md) |
| 13 | [25 · Projeto final — Arquitetura e integração de módulos](semana13/a/ficha.md) | [26 · Projeto final — Implementação da pesquisa na consola](semana13/b/ficha.md) |
| 14 | [27 · Projeto final — Análise e visualização de dados](semana14/a/ficha.md) | [28 · Projeto final — Testes de regressão, revisão e demonstração](semana14/b/ficha.md) |

## Projeto final

Nas fichas 25 a 28 vais construir um motor de pesquisa. Mantém o projeto em `semana13/a` na tua pasta de trabalho. Exercita cada módulo na ficha respetiva e copia para o projeto apenas os ficheiros indicados.

| Ficha | Ficheiros a juntar ao projeto |
| --- | --- |
| 25 | Começa com os ficheiros da pasta. Crias `texto.py`, `referencia.py`, `frases.py` e `test_frases.py`. |
| 26 | `consola.py`, `test_consola.py`, `sugestoes.py` e `test_sugestoes.py` |
| 27 | `analise.py`, `test_analise.py`, `semelhantes.py` e `test_semelhantes.py` |
| 28 | `main.py`, `custo.py`, `regressao.py`, `test_main.py`, `test_motor.py`, `test_custo.py` e `test_regressao.py` |

No fim, abre `main.py` em `semana13/a`. Usa **Ctrl+T** para testar o conjunto e **Ctrl+R** para pesquisar no catálogo.
