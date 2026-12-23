# Manual do tpy

Referência completa das funcionalidades, da configuração e do funcionamento interno.
Para instalar e começar a aprender, ver o [README](../README.md).

É um único ficheiro (`tpy.pyw`) e usa apenas a biblioteca padrão. Não tem
extensões e só completa nomes quando o aluno o pede (Ctrl+Espaço). A instalação de
pacotes com pip e a transferência de fichas remotas usam a rede.

## Pacotes e ambientes

Carrega em **F7** ou clica na versão de Python na barra inferior. Vês aí a
pasta e o Python do ficheiro ativo. «Verificar pacotes» tenta importar pytest,
NumPy e Matplotlib e mostra as versões ou os erros na consola. Se faltar algum,
escolhe «Instalar pacote» e volta a verificar. «Copiar comando de testes» usa o
caminho desse Python no terminal da pasta indicada (PowerShell no Windows).

Se o Python de arranque já tiver pytest e não existir um ambiente da pasta ou
do tpy, a primeira utilização conserva os pacotes disponíveis, mesmo sem rede.
Numa sala de aula, preparar uma `.venv` na pasta do curso com pytest, numpy e matplotlib
e confirmar com F7 na conta do estudante. As instalações feitas pelo editor usam um
ambiente próprio e nunca alteram o Python do sistema.

## O que faz

- **Explorador** com uma ou mais pastas: abrir, criar, mudar o nome e eliminar
  ficheiros e pastas. Reabre as pastas da última vez; «Abrir pasta» (Ctrl+O) mostra um
  menu com as pastas recentes que não estão abertas e «Escolher outra pasta…» (sem
  pastas recentes, abre logo o diálogo). Cada pasta aberta junta-se às outras (uma
  subpasta de uma pasta já aberta só é revelada); o botão direito no nome dá
  «Fechar a pasta «…»», que fecha também os ficheiros dela. A consola começa na
  última pasta aberta. Na primeira utilização propõe
  criar `Documentos\Python` como pasta do curso, ou escolher outra (no Windows, os
  Documentos indicados pelo sistema, incluindo o OneDrive). O explorador tem largura fixa quando a
  janela muda de tamanho (mínimo de 160 px; o editor fica com pelo menos 320 px).
  A largura escolhida ao arrastar a divisória fica guardada.
- **Editor** com realce de sintaxe, números de linha, indentação de 2 espaços
  (`INDENT_WIDTH`; o PEP 8 recomenda 4, mas no curso usam-se 2)
  (Tab, Shift+Tab, Enter depois de `:`), comentar com Ctrl+/, procurar com Ctrl+F
  e zoom com Ctrl+= e Ctrl+−.
  - **Edição**: Ctrl+G vai para uma linha; Ctrl+H procura e substitui («Substituir»
    e «Substituir tudo»); Ctrl+D duplica a linha ou a seleção. Cada substituição,
    colagem ou duplicação desfaz-se com um só Ctrl+Z.
  - **Indentação**: ao abrir um ficheiro Python, as tabulações da indentação são
    convertidas em 2 espaços (o ficheiro fica por guardar e a barra de estado
    avisa); o código colado tem a mesma conversão.
  - **Verificação de sintaxe enquanto se escreve**: 0,8 s depois de parar de
    escrever, o ficheiro é compilado (nunca executado). Um erro fica sublinhado a
    vermelho, com uma bolinha na margem, e a barra de estado mostra a linha e uma
    dica.
  - **Parênteses**: com o cursor junto a um parêntese, o par fica realçado; sem
    par, a vermelho. Parênteses dentro de textos e comentários não contam.
- **Executar (Ctrl+R; também F5)** guarda os ficheiros e executa o programa na sua pasta, por
  isso `open("dados.csv")` funciona. No fim, a consola fica com `>>>` e com as
  variáveis e funções do programa disponíveis. Cada execução começa do zero.
- **Completar nomes** (Ctrl+Espaço ou Ctrl+J), só a pedido. No editor sugere os
  nomes do ficheiro, as palavras-chave e funções do Python e o conteúdo dos
  módulos da biblioteca padrão importados (`math.` → `sqrt`). Na consola sugere
  também os atributos dos objetos reais (`texto.` → `upper`), sem chamar funções.
  Para desligar (por exemplo, em avaliação): `"autocomplete": false` na
  configuração.
- **Consola**: `input()`, tracebacks com ligação para a linha do ficheiro e
  interpretador com `...` automático, indentação e histórico (↑/↓).
- **Dicas para os erros**: por baixo de cada traceback, uma linha curta na língua
  do aluno explica a causa mais provável (por exemplo, "O nome «totl» não existe.
  Querias escrever «total»?", ou o `input()` que devolve texto). O processo
  auxiliar envia o tipo, a mensagem e uma sugestão calculada com os nomes reais
  do programa; `explain_exception()` aplica regras fixas, que explicam o erro sem
  dar a solução.
- **Faixa de fim de programa**: cada execução termina com "Programa terminado em
  0,42 s" (verde), "… com erro …" (vermelho) ou "… interrompido …".
- **Painel de variáveis**, à direita da consola: nome, tipo e valor resumido das
  variáveis do programa (sem módulos nem nomes `_privados`; funções com os
  parâmetros), atualizado depois de cada execução ou instrução. Os valores que
  mudaram ficam realçados; duplo clique escreve o nome na consola. O botão
  «Variáveis» mostra ou esconde o painel (fica guardado).
- **Caixas** (modelo de memória): «Tabela | Caixas», no cabeçalho do painel,
  mostra as variáveis em caixas, com setas para as listas, tuplos, dicionários,
  conjuntos e objetos das classes do estudante. Dois nomes com setas para a
  mesma caixa partilham o mesmo objeto (`b = a`, ao contrário de `b = a[:]`);
  `[[0] * 3] * 3` mostra três setas para a mesma linha. Números, textos, `None`
  e funções (`def`) ficam escritos dentro da caixa, sem setas. As listas
  mostram os índices; o que mudou fica realçado (a variável que passou a
  apontar para outro objeto, o elemento acrescentado). No passo a passo, cada
  chamada em curso tem a sua caixa (a atual a azul; clicar no título mostra a
  linha), e vê-se o parâmetro de uma função a apontar para a lista de quem a
  chamou. Disposição: uma faixa por variável, pela ordem; o objeto fica à
  direita da variável e o que está dentro dele à sua direita, na mesma faixa,
  antes da faixa da variável seguinte (setas curtas, para a direita; um objeto
  partilhado fica onde apareceu primeiro). Uma lista que se contém a si própria
  é um pequeno laço. Limites: 40 objetos e 12 elementos
  por objeto («+N» para o resto); o que já não cabe fica escrito no sítio.
  Índices: os nomes que a função atual usa como posições de uma lista ficam
  com uma seta por baixo da célula (`v[i]`, `v[i + 1]`, `v[lo:hi]`,
  `for i in range(len(v))`, `enumerate(v)`, `hi = len(v) - 1` e, a partir
  destes, `mid = (lo + hi) // 2` e `while i < n`), quando o valor é um número
  dentro da lista; `i` e `j` na mesma célula ficam juntos («i, j»), um índice
  igual ao tamanho aponta para uma célula a tracejado depois do fim, e um que
  passa das células desenhadas fica junto do «+N» (`k=20`).
- **Chamadas** (terceira vista do painel, «Tabela | Caixas | Chamadas»): a
  árvore das chamadas às funções do aluno, de cima para baixo, com os
  argumentos e o valor devolvido (uma seta desenhada e o valor; «erro» a
  vermelho quando a chamada terminou com uma exceção; os construtores aparecem
  como `Conta(10)`). No passo a passo a árvore cresce a cada passo: as chamadas
  em curso a azul, a atual preenchida, o valor acabado de devolver realçado, e
  «Recuar» mostra a árvore desse passo; o desenho acompanha a chamada atual.
  Numa execução normal (também com Contar) ou na consola, as chamadas só são
  seguidas com esta vista aberta (abranda o programa); na consola, cada
  instrução que chame funções substitui a árvore. Clicar numa chamada mostra a
  linha que a fez. Zoom próprio, como nas Caixas. Limite: 500 chamadas (o resto
  em «mais N chamadas»).
  Zoom próprio, de 50 % a 300 %: Ctrl + roda do rato sobre o desenho (o ponto
  debaixo do rato fica no sítio; no Windows, juntar dois dedos no touchpad
  também), ou as lupas no canto; a percentagem volta a 100 % (fica guardado).
- **Disposição**: F8 dá mais espaço ao código e às Caixas, que acompanham a chamada atual. O botão na barra de cima passa as variáveis para a direita da
  janela, com a altura toda (código e consola ficam à esquerda, um por cima do
  outro), e volta atrás. O painel muda de sítio sem perder o conteúdo, também a
  meio do passo a passo. Como o explorador, a largura arrastada fica guardada e
  é reposta quando a janela volta a alargar.
- **Parar** (Shift+F5 em qualquer sítio ou Ctrl+C na consola) interrompe o programa, também dentro do
  `mainloop` do Tk (`plt.show()`, `turtle.done()`, janelas tkinter). Se não
  responder em 1,5 s, o processo é terminado.
- **Gráficos e janelas (matplotlib, turtle, tkinter)**: num programa, o
  matplotlib funciona como no terminal (`plt.show()` abre a janela e espera que
  seja fechada). Na consola funciona como no IPython: os gráficos aparecem logo,
  `plt.show()` não bloqueia e a consola continua disponível. Enquanto a consola
  ou um `input()` esperam, as janelas Tk abertas continuam a responder (zoom,
  botões, animações). Um programa que cria gráficos sem `plt.show()` termina com
  uma dica. No Windows, o editor autoriza o processo auxiliar a trazer as suas
  janelas para a frente (`AllowSetForegroundWindow`).
- **Passo a passo** (Alt+R): executa o ficheiro aberto uma linha de cada vez. A
  próxima linha a executar fica marcada a amarelo (com uma seta na margem) e a
  que acabou de correr a verde-claro. Na barra por cima do editor:
  - «Passo seguinte» (Alt+→): executa a linha marcada; se ela chamar uma função
    do aluno, o passo seguinte já é dentro dessa função (as funções do Python e
    dos pacotes correm de uma vez);
  - «Até ao fim da função» (Alt+↑, só dentro de uma função): corre o resto da
    função e para na linha que a chamou;
  - «Continuar» (Alt+R): até ao próximo ponto de paragem ou ao fim;
  - «Recuar» (Alt+←) e «Avançar» (Alt+→ ao rever): voltam a mostrar os passos já
    dados (até 2000), sem mexer no programa, que continua parado no último.

  **Pontos de paragem**: um clique no número de uma linha põe ou tira um (uma
  marca do Text, que acompanha a linha quando o código muda); o botão direito
  na margem tira os do ficheiro ou todos. Ficam guardados na configuração
  (`"breakpoints"`, até 100 ficheiros) e voltam quando o ficheiro abre. Com Alt+Shift+R, para na primeira linha executável, mesmo com pontos de paragem. Se
  houver pontos de paragem na pasta do programa ou nas subpastas, «Passo a passo» corre logo até ao primeiro (o
  processo auxiliar recebe-os em JSON a seguir a `--step`); senão, para na
  linha 1. «Executar» ignora-os.

  Os atalhos usam Alt e nunca Ctrl+Alt, que é o AltGr dos teclados portugueses
  (`@`, `€`, `{`, `[`). O painel de variáveis é atualizado a cada passo, com as
  alterações realçadas; dentro de uma função mostra também as «Chamadas» em
  curso (um clique mostra as variáveis e a linha de cada uma, útil na
  recursão; numa recursão funda, o programa principal e as 29 chamadas mais
  recentes, com «mais N chamadas» no meio). A barra de estado diz o valor
  devolvido por uma função quando ela termina (não para o `__init__` nem para o
  corpo de uma classe). Mudar o código enquanto o programa está parado dá um
  aviso: o programa continua com a versão anterior. O `input()`, «Parar» e as
  janelas Tk e matplotlib funcionam como numa execução normal. Por
  dentro: o processo auxiliar corre com `--step` e usa `sys.settrace`
  (`_Stepper`), só nos ficheiros da pasta do programa; em cada paragem envia
  `paused` (ficheiro, linha, chamadas em curso com as suas variáveis, valor
  devolvido, `hidden` com as chamadas que ficaram de fora, `memory` para as
  Caixas) e espera por `step` (modo e pontos de paragem). O `memory`
  (`memory_graph`, também em `variables`) tem as variáveis de cada chamada,
  cada uma `{"v": texto}` ou `{"id": …}`, e os objetos pela ordem em que se
  encontram (`kind` `list`, `set`, `dict` ou `object`, `items`, `more`) e,
  em `indices`, `[lista, nome, valor]` de cada chamada (os pares vêm de
  `_index_pairs`, que lê o código com o módulo `ast`). Cada `paused` traz
  também `tree` (`_CallTree`): as chamadas novas desde a paragem anterior
  (`id`, `parent`, `name`, `args`, `file` e `line` de quem chamou), os valores
  devolvidos (`returns`, `[id, texto]`, `null` para um erro), `more` e
  `active` (as chamadas em curso). O resto chega em `calltree`, antes de
  `finished`; numa execução com `--calls` (ou `exec` com `"calls": true`, na
  consola), `calltree` traz a árvore toda. Sem Contar, `_RunTracer` desliga os
  eventos de linha (`f_trace_lines`) e só os liga depois de uma exceção, para
  saber se foi apanhada.
- **Contar** (sem atalho): executa o ficheiro aberto como o Executar e depois
  mostra, na margem, à esquerda do número de cada linha, quantas vezes ela
  correu, com uma barra (escala logarítmica: 1, 10 e 100 vêem-se todas). As
  linhas que podiam correr e não correram ficam com 0 (uma função que ninguém
  chamou, um `else` por onde nunca se passou); na consola, uma linha diz qual
  foi a que mais correu. As contagens saem ao alterar o ficheiro ou ao executar
  outra vez. Por dentro: o processo auxiliar corre com `--count` e usa
  `sys.settrace` (`_RunTracer`, só nos ficheiros da pasta do programa); no
  fim envia `counts` (por ficheiro, as contagens e as linhas que podiam correr,
  tiradas de `dis.findlinestarts`), também depois de um erro ou de Parar.
- **Testes** (Ctrl+T; também F6) corre o pytest (`python -m pytest -v --tb=short`) num processo à
  parte: o ficheiro de testes aberto (`test_*.py`) ou os testes da pasta. A partir da ficha, escolhe a pasta se houver vários conjuntos. No fim
  mostra «Resultados dos testes», com ✔ ou ✘ por teste, e um resumo ("Testes: 18
  passaram, 2 falharam"). Para cada teste que falhou: ligação para a linha do
  teste e, se o erro foi noutro ficheiro, para a linha do código do aluno;
  `assert media([1, 2]) == 2` aparece como «Obtido: 1.5 (media([1, 2]))» e
  «Esperado: 2»; outros erros mostram a mensagem e a dica. Os resultados vêm de
  um pequeno módulo carregado no pytest (`-p tpy_pytest_report`, escrito numa
  pasta temporária) que guarda um JSON com o que o pytest já calcula; a saída
  normal do pytest não muda. As linhas `ficheiro.py:23:` também são ligações.
  Se o pytest não estiver instalado, propõe instalá-lo.
- **Fichas** (o primeiro botão da barra) mostra o curso que vem com o tpy,
  na pasta `tutorials/`, ou outras fichas, agrupadas por pasta (`semana04/a`). A ficha
  abre à direita e lá fica enquanto editas, executas ou segues o programa
  passo a passo. Arrasta a divisória para ajustar a largura. **F4** passa-a para
  um separador, e volta a pô-la ao lado. A ficha
  mantém as respostas e a posição de leitura. Se a janela ficar estreita, passa
  temporariamente para um separador e volta ao lado quando houver espaço.
  Com as duas vistas abertas, clica na ficha ou no código para escolher onde
  se aplicam Ctrl+S, Ctrl+W e Ctrl+T. Ctrl+R executa o programa selecionado.

  Cada ficha é um `ficha.md` em Markdown simples (títulos,
  parágrafos, listas, `código`, **negrito**, ligações, blocos de código, tabelas,
  caixas `> **Atenção:**` e imagens PNG/GIF), mostrado como a ajuda. As linhas de
  código começadas por `>>> ` copiam-se para a consola com um clique e cada bloco
  de código tem o botão «Copiar». Nas tabelas, clicar num trecho de código
  também o coloca na consola. É preciso carregar em Enter para o executar.
  Arrastar continua a selecionar texto para copiar com Ctrl+C.
  O nome de um ficheiro da ficha, ou de um programa que o aluno vai criar, aparece
  realçado e abre com um clique. Se for preciso, o tpy começa a ficha ou propõe
  criar o ficheiro.
  Os [exemplos das fichas em português](../tutorials/pt/README.md) incluem
  «Consultar dica» e, dentro da dica, «Ver solução». Para escrever estes blocos,
  usar [o formato da ficha 01](../tutorials/pt/semana01/a/ficha.md) com
  `<details><summary>Consultar dica</summary>` numa linha, parágrafos ou
  blocos de código e `</details>` numa linha própria. Uma solução segue a
  mesma estrutura dentro da dica. Estes blocos são de leitura e começam
  fechados ao abrir a ficha. As respostas ficam fora dos blocos.
  Fórmulas em LaTeX simples: `$…$` no texto
  (numa linha, com índices) e `$$…$$` em bloco (desenhadas num Canvas, com
  frações, raízes, índices e matrizes). Para o aluno preencher: `- [ ]` (caixa que
  se marca), `____` no meio do texto (campo), uma linha só com `___` (caixa de
  resposta) e as células vazias das tabelas. As respostas ficam em
  `<pasta do curso>/<ficha>/.tpy-respostas.json`, com o enunciado a que dizem
  respeito. Se o autor acrescentar, mudar de sítio, corrigir ou traduzir
  perguntas, cada resposta acompanha a sua. As respostas a perguntas retiradas
  ficam no ficheiro e voltam se a pergunta voltar. Uma pergunta nova escrita no
  lugar exato de outra conta como correção e mostra a resposta antiga.
  `ficha.en.md`, `ficha.es.md`…
  substituem o `ficha.md` na língua da interface.
  «Começar» cria `<pasta do curso>/semana04/a`, copia os ficheiros iniciais que
  faltam (os outros ficheiros da pasta da ficha, exceto `imagens/`) e abre apenas o
  programa do primeiro exercício. O número lê-se no comentário inicial (`# 1. …`). Um `main.py`
  sem número abre primeiro. Fecha os ficheiros de outras pastas e pergunta antes se é para guardar as
  alterações. Ao cancelar, não muda nada. A pasta da ficha fica aberta no explorador.
  Quando há testes numa subpasta (por exemplo `aula/`), o explorador,
  a consola e «Novo ficheiro» começam nessa subpasta. Se houver várias,
  começa na primeira por ordem natural. Podes selecionar outra no explorador.
  Ativar um teste não gera avisos. Se houver uma versão nova dos testes,
  o editor pergunta antes de substituir uma cópia intacta e guarda a
  versão anterior. Quando há alterações locais, falta o histórico ou se
  desconhece a versão inicial, deixa a nova cópia ao lado com a extensão
  `.novo`, fora da recolha do pytest. A pasta do curso é escolhida pelo aluno (primeira utilização,
  primeiro «Começar» ou «Mudar…» no separador). As fichas vêm do curso ao lado do tpy, de uma pasta local
  ou do ZIP de um repositório público do GitHub (`FICHAS_URL`, por exemplo
  `"github:dono/fichas"`), descarregado em fundo por HTTPS, sem git e sem
  conta, e guardado em `%LOCALAPPDATA%\tpy\fichas` para funcionar sem rede.
  A linha «Fichas de: … Mudar…» escolhe outra pasta (com `TPY_FICHAS`, diz que é a variável que a define). Não
  confundir com a «Pasta do curso», por cima, que é onde fica o trabalho do aluno.
- **Instalar pacote** corre `python -m pip install` com o Python do editor e
  reinicia o interpretador.
- **Ambiente Python**: o interpretador, os Testes e o Instalar pacote usam o mesmo
  Python, escolhido assim:
  1. um `.venv` na pasta aberta ou numa pasta acima (sem chegar à pasta pessoal);
  2. senão, o ambiente do tpy, criado quando é preciso instalar pacotes, fora
     dos Documentos (longe do OneDrive): `%LOCALAPPDATA%\tpy\venv` no Windows,
     `~/.local/share/tpy/venv` em Linux e `~/Library/Application Support/tpy/venv`
     em macOS;
  3. senão, o Python que corre o editor (sem instalar pacotes nele: evita o erro
     `externally-managed-environment` em Linux e no Homebrew).

  O ambiente do tpy também vê os pacotes que já estavam no Python do editor.

  A barra de estado mostra o ambiente em uso. Um ambiente de outra versão do
  Python é recriado; um `.venv` estragado é assinalado e ignorado.
- **Línguas**: inglês (EN-US, a língua de base do código), português, espanhol,
  francês e alemão. Por omissão é usada a língua do sistema (senão, inglês); o
  botão do globo muda de língua e recarrega a janela. Os textos estão em
  `TRANSLATIONS`, `PLURALS` e `HELP`, com todas as línguas lado a lado. As
  traduções ES/FR/DE ainda não foram revistas por falantes nativos.
  `TPY_LANG` fixa a língua (usado nos testes).
- **Separadores**: Ctrl+P procura um ficheiro aberto pelo nome ou pela pasta. Arrastar um separador muda a sua posição; o menu do
  separador (botão direito) tem também «Mover para a esquerda/direita», com os
  atalhos Ctrl+Shift+PgUp e Ctrl+Shift+PgDn (os do Firefox e do VS Code). A ordem
  fica para a sessão seguinte, em que os separadores abertos são reabertos.
- **Ficheiros de outras origens**: um ficheiro que não está em UTF-8 é lido como
  Windows-1252 (o Bloco de Notas antigo) e gravado em UTF-8. Um programa nessa
  situação fica logo por guardar, porque o Python só lê UTF-8 e «Executar» tem de
  o gravar primeiro; os outros ficheiros (um CSV, por exemplo) só mudam se forem
  editados. Os fins de linha do Windows (CRLF) mantêm-se. Se o ficheiro mudar no
  disco enquanto tem alterações por guardar, não é recarregado; ao guardar, a
  versão do disco vai para as «Versões anteriores» e a barra de estado avisa.
- **Versões anteriores**: cada ficheiro guarda até 50 versões numa pasta do tpy fora
  dos Documentos (`%LOCALAPPDATA%\tpy\history` no Windows; `TPY_HISTORY` muda o
  sítio): uma ao abrir (o estado do disco) e uma a cada gravação, só quando o
  conteúdo mudou. «Versões anteriores…», no menu do separador, mostra a lista com
  data e número de linhas, pré-visualiza cada versão com as linhas diferentes
  realçadas e restaura-a no editor (Ctrl+Z desfaz; o disco só muda ao guardar).
  Para desligar: `"history": false` na configuração.
- **Recuperação**: 5 s depois de uma alteração, as alterações por guardar são
  copiadas para `%LOCALAPPDATA%\tpy\recovery` (`TPY_RECOVERY` muda o sítio); a
  cópia é apagada ao guardar ou fechar o ficheiro. Se o tpy terminar sem fechar a
  janela (falha de energia, computador desligado), ao arrancar pergunta se quer
  «Recuperar» (reabre os ficheiros com as alterações, por guardar; um Ctrl+Z volta
  ao conteúdo do disco) ou «Descartar». Escape adia a pergunta. As cópias de outra
  janela do tpy ainda aberta não são tocadas.
- **Duas janelas do tpy**: ao gravar a configuração, o que esta janela não mudou
  fica com o valor do disco, para a última a fechar não apagar as pastas ou os
  pontos de paragem da outra.
- **Linhas enormes na consola** (`print(list(range(200000)))`) são cortadas aos
  10 000 caracteres, com um aviso: o Text do Tk congelava a janela durante minutos.
- **Reiniciar**, por cima da consola, recomeça o interpretador, sem variáveis.
- **Limpar**, ao lado (ou Ctrl+L), apaga a saída e mantém o que
  está a ser escrito.
- **Tema claro (por omissão) e escuro**: o botão mostra o tema atual (Claro ou
  Escuro). A troca pede confirmação e recarrega a janela, como na mudança de
  língua; a escolha fica guardada.
- **Sobre**, no fim da Ajuda: versão, descrição e página do projeto (`PROJECT_URL`).
- **Sair** (Ctrl+Q ou fechar a janela): pede confirmação e depois pergunta pelos
  ficheiros por guardar; qualquer "Cancelar" interrompe a saída.
- **Zoom**: Ctrl + roda do rato muda só o painel debaixo do rato (código, consola,
  fichas e ajuda, explorador ou variáveis). Ctrl+= e Ctrl+- mudam todos. Ctrl+0 repõe.
- **Barra de botões**: segue a ordem do trabalho, com três grupos. Primeiro preparar
  (Fichas, Abrir pasta, Novo, Guardar), depois executar, parar e testar, e no fim
  investigar (Passo a passo e Contar). «Parar» só fica ativo com um programa a correr.
- Em janelas estreitas ou com escala grande, os botões passam a mostrar só o
  ícone. Executar mantém sempre o texto e Testes e Fichas são os últimos a perdê-lo. Todos têm dica com o nome e o atalho.
- **Ajuda** (F1) num separador, com exemplos que se experimentam na consola
  com um clique e um botão que copia a informação para pedir ajuda.

## Configuração

Em Linux, o tpy não usa o IBus, porque ele atrasava cada campo das fichas. Os acentos
funcionam. Os métodos de escrita do IBus para outras línguas, como o chinês, não.

O ficheiro de configuração (`%APPDATA%\tpy\config.json` no Windows,
`~/.config/tpy/config.json` em Linux; `TPY_CONFIG` muda o sítio) guarda as pastas abertas,
os separadores, os pontos de paragem, o tema, a língua, o tamanho do texto, a disposição e a largura do explorador e das variáveis.
Opções que se podem mudar à mão:

| Chave | Por omissão | Efeito |
| --- | --- | --- |
| `"autocomplete"` | `true` | `false` desliga o Ctrl+Espaço (por exemplo, em avaliação) |
| `"history"` | `true` | `false` deixa de guardar versões anteriores |
| `"variables_panel"` | `true` | `false` começa com o painel de variáveis escondido |
| `"variables_view"` | `"table"` | `"boxes"` começa com as variáveis em caixas e setas; `"calls"`, com a árvore das chamadas |
| `"variables_zoom"` | `1.0` | zoom das Caixas (de `0.5` a `3.0`) |
| `"calls_zoom"` | `1.0` | zoom da árvore das Chamadas (de `0.5` a `3.0`) |
| `"worksheet_side"` | `true` | `false` abre as fichas num separador. Ao lado do editor, só quando há espaço |
| `"worksheet_width"` | automática | largura do painel das fichas em píxeis, guardada ao arrastar a divisória |
| `"variables_side"` | `false` | `true` começa com as variáveis à direita da janela, com a altura toda |
| `"theme"` | `"light"` | `"dark"` para o tema escuro |
| `"language"` | (a do sistema) | `"pt"`, `"en"`, `"es"`, `"fr"` ou `"de"` |
| `"course_folder"` | (perguntada) | pasta do curso, onde «Começar» cria as pastas das fichas |
| `"fichas_source"` | o curso incluído | pasta local, `"github:dono/repo[@ramo]"` ou URL de um ZIP; a variável `TPY_FICHAS` tem prioridade |

## Como funciona

O código dos estudantes corre num processo separado (`python tpy.pyw --helper`).
Um ciclo infinito ou um `sys.exit()` não bloqueia nem fecha o editor. Os dois
processos trocam uma mensagem JSON por linha através de stdin/stdout:

| Editor → auxiliar | Auxiliar → editor |
| --- | --- |
| `exec` (código da consola), `input`, `eof`, `interrupt`, `complete`, `step` | `hello`, `out`, `err`, `need_input`, `exception`, `finished`, `variables`, `completions`, `paused`, `ready` |

O ficheiro a executar é passado na linha de comandos (`--run caminho`). Os
descritores 0 e 1 do processo auxiliar são desviados, para que `os.system()`
e subprocessos não corrompam o protocolo. O processo auxiliar arranca com
`PYTHONUTF8=1`, para que os acentos funcionem em ficheiros e na consola no Windows.

Para alterar o tpy ou correr os testes, ver o [guia de desenvolvimento](development.md).
