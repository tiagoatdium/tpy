# tpy — aprende a programar em Python

O tpy é um editor simples com um curso completo de introdução à programação lá dentro.
Lês a ficha, escreves o programa e testas, tudo na mesma janela e no teu computador.

- **28 fichas em português,** da primeira expressão até um motor de pesquisa feito por ti.
- **Sem contas e sem anúncios.** As dicas e as soluções estão em cada ficha, para abrires só quando quiseres.
- **Vês o que o programa faz:** passo a passo, variáveis em caixas e setas, árvore das chamadas.
- **Não precisas de saber programar.** Cada ficha foi pensada para 90 minutos.

![O tpy com o código, a ficha ao lado e as variáveis em caixas e setas](docs/imagens/tpy.png)

*In English: tpy is a beginner-friendly Python editor. The interface is available in English,
Spanish, French and German. The course is only in Portuguese for now (other languages planned).*

## Instalar

**1. Instala o Python,** versão 3.13 ou mais recente.

| Sistema | Como |
| --- | --- |
| Windows (só com testes automáticos) | Descarrega-o de <https://www.python.org/downloads/> e instala com as opções propostas |
| macOS (não testado) | Descarrega-o de <https://www.python.org/downloads/> |
| Ubuntu, Debian | `sudo apt install python3 python3-tk python3-venv` |

Em Linux, confirma a versão com `python3 --version`. O Ubuntu 24.04, por exemplo, traz a 3.12, que não foi testada.

**2. Descarrega o tpy.** Nesta página, clica em **Code** e em **Download ZIP**. Extrai o ZIP
para uma pasta à tua escolha. Precisas da pasta inteira, porque o curso está em `tutorials`.
No Windows, clica no ZIP com o botão direito e escolhe **Extrair tudo**. Não abras o tpy de dentro do ZIP.

**3. Abre o tpy.**

- Windows: duplo clique em `tpy.pyw`.
- Linux e macOS: num terminal, na pasta que extraíste, `python3 tpy.pyw`.

## Começar o curso

1. Escolhe a língua. Depois, o tpy propõe criar a pasta `Python` nos teus Documentos. É lá que fica o teu
   trabalho. Depois instala o **pytest**, o programa que vai verificar os teus exercícios a partir da
   ficha 04. Precisa de Internet, demora cerca de um minuto e só acontece uma vez. Vês o progresso na
   consola, em baixo. Fica numa pasta do tpy e não altera o teu Python.
2. Clica em **Fichas** e abre a ficha 01.
3. Clica em **Começar**. O tpy copia os ficheiros da ficha para a tua pasta e abre o primeiro.
4. A ficha fica ao lado do código. Com **F4**, passa para um separador, e volta com outro **F4**.

Faz as fichas por ordem, porque cada uma usa o que as anteriores ensinaram. Escreve a tua previsão
antes de executares. Se não conseguires avançar, abre primeiro a dica e só depois a solução.

O [índice do curso](tutorials/pt/README.md) mostra os temas das 14 semanas. As fichas 22 a 24 e o projeto
final usam o Matplotlib e o NumPy. Carrega em **F7** e escolhe **Instalar pacote** quando lá chegares.

## O mais usado

| Tecla | O que faz |
| --- | --- |
| Ctrl+R ou F5 | Executar o programa |
| Ctrl+T ou F6 | Correr os testes |
| Shift+F5 | Parar o programa |
| Alt+R | Passo a passo |
| F4 | Ficha ao lado do código ou num separador |
| F1 | Ajuda, com todos os atalhos |

## Se algo correr mal

- **Em Linux, aparece `No module named 'tkinter'`.** Instala o `python3-tk`, como na tabela acima.
- **A lista de fichas está vazia.** Extraíste só o `tpy.pyw`. Descarrega e extrai a pasta inteira.
- **Os testes não correm.** Carrega em **F7** e escolhe **Verificar pacotes**. Precisas de Internet na primeira vez.
- **O programa não acaba.** Clica em **Parar**.

Se nada disto resolver, abre uma *issue* neste repositório. Em **Ajuda**, no fim da página, há um botão que
copia a informação de que precisamos. Mostra também os nomes das tuas pastas. Apaga o que não quiseres partilhar.

## Os teus dados

O teu trabalho fica no teu computador. Por omissão, o tpy só usa a Internet para instalar pacotes
de Python. Não recolhe nem envia nada sobre ti.

## Onde foi testado

**Em Windows, os testes automáticos passam, mas ainda ninguém usou o tpy no dia a dia. Em macOS, não foi
testado.** Deve funcionar, porque só usa o Python e o Tk que vêm com o instalador. Se experimentares num
destes sistemas, conta como correu numa *issue*.

| | Sistema | Python | Tk |
| --- | --- | --- | --- |
| Testes automáticos e curso completo | Linux, Debian 13 | 3.13.5 | 8.6.16 |
| Testes automáticos e curso completo | Linux, Debian 13 | 3.14.7 | 9.0.4 |
| Testes automáticos e curso completo | Linux (Ubuntu) e Windows, no GitHub | 3.13 e 3.14 | a do Python |
| Uso manual durante o desenvolvimento | Linux, Ubuntu com GNOME | 3.14.4 | 8.6.17 |

As soluções das fichas foram verificadas com Python 3.13.5, pytest 9.1.1, NumPy 2.5.3 e Matplotlib 3.11.2.

## Saber mais

- [Manual](docs/manual.md): todas as funcionalidades e a configuração.
- [Sobre o curso](tutorials/README.md): o que se aprende e como usar as fichas em aulas.
- [Desenvolvimento](docs/development.md), para quem quer alterar o tpy.
- [Alterações](CHANGELOG.md) em cada versão.

## Licença

O código está sob a [licença MIT](LICENSE). O curso, na pasta `tutorials`, está sob a licença
[Creative Commons Atribuição 4.0](tutorials/LICENSE): podes usá-lo e adaptá-lo, mesmo em aulas, se
indicares a origem.
