# Desenvolvimento e distribuição

Quem usa o tpy só precisa do [tpy.pyw](../tpy.pyw) e da pasta `tutorials`. O
`tpy.pyw` é gerado a partir de `src/` e fica na raiz do repositório. Para trabalhar nas
fontes, usar a raiz do repositório e Python com Tk.

```sh
python -m src
python tools/build.py
python tools/build.py --check
python -m unittest discover -s tests -v
```

O primeiro comando abre diretamente as fontes. O segundo atualiza a cópia
para distribuição. O terceiro verifica se a cópia está atualizada sem escrever
no disco. A bateria de testes usa essa cópia, verifica o arranque das fontes
e experimenta o ficheiro único numa pasta vazia. Em Linux sem ecrã, antepor
`xvfb-run -a` aos comandos que usam Tk. Instalar pytest, NumPy e Matplotlib no
ambiente de testes para incluir os casos que dependem desses pacotes.

## Onde fazer alterações

| Em `src/` | Responsabilidade |
| --- | --- |
| constants, app, __main__ | Versão, janela, ações e arranque |
| helper, backend | Execução, rastreio, protocolo e processos |
| storage, environments, testing | Configuração, histórico, ambientes e pytest |
| language, editor, explorer | Código Python, edição e ficheiros |
| shortcuts | A lista única dos atalhos de teclado |
| console, debugger, memory | Consola, comandos de depuração, Caixas e Chamadas |
| worksheets, worksheet_view, worksheet_pane | Distribuição, respostas e interface das fichas |
| markdown, formulas, math_view, documents | Leitura e apresentação dos documentos |
| ui, icons, i18n, translations, help_text | Componentes comuns, temas, ícones e línguas |

Os módulos são importáveis separadamente. No ficheiro distribuído partilham
um espaço de nomes. Usar nomes globais únicos, importar explicitamente com
`from .modulo import nome` ao nível do módulo e manter os imports locais
do projeto sem aliases. Ao acrescentar um módulo, registá-lo em `MODULES`
em `tools/build.py` depois das suas dependências. O gerador remove estes
imports relativos, identifica cada secção com o nome da fonte e compila
o resultado antes de gravar. O auxiliar arranca antes de importar Tk. Manter
`helper.py` autónomo para poder arrancar também durante o desenvolvimento.

## Testes no GitHub

Cada push e cada pull request correm [estes testes](../.github/workflows/tests.yml) em Linux, Windows e
macOS, com Python 3.13 e 3.14: as fontes e o `tpy.pyw`, os testes do editor e as 28 fichas. Em Linux as
fichas abrem também lado a lado.

## Verificar o curso

```sh
python -c "import shutil; shutil.make_archive('curso', 'zip', 'tutorials', 'pt')"
python tests/check_course.py curso.zip --expected 28
python tests/check_course.py curso.zip --expected 28 --side
```

O teste extrai uma cópia temporária, abre e inicia cada ficha, compara os ficheiros, preenche
as respostas e volta a abri-las, em separador e lado a lado. Indica também os tempos de abertura.

Cada ficha é uma pasta em `tutorials/pt/semanaNN/a` ou `b`, com um `ficha.md` e os ficheiros
iniciais. O [manual](manual.md) descreve o formato. Os programas começam por um comentário com o
número do exercício. **Começar** abre o que tiver o número mais baixo.

## Testes

São necessários um Python com Tkinter e, para os testes da interface, um ecrã
(no Linux sem ecrã, por exemplo Xvfb com `DISPLAY=:99`). Sem ecrã, os testes da
interface são ignorados.

```bash
python -m unittest discover -s tests -v
python -m pytest tests          # o mesmo, com o pytest
```

- `test_build.py` verifica as fontes e o ficheiro único.
- `test_worksheet_pane.py` cobre a mudança de vista, as respostas, o foco e a execução com a ficha aberta.
- `test_review.py`: **Começar**, respostas, testes atualizados e pastas das fichas.
- `test_shortcuts.py`: os atalhos ligados, documentados e pedidos nas fichas são os mesmos.
- `test_worksheet_help.py`: dicas, soluções e expressões das tabelas.
- `test_robustness.py`: ficheiros sem `close()`, nomes iguais aos da biblioteca
  padrão, pastas apagadas ou com outro nome e fichas alteradas depois de respondidas.
- `test_helper.py`: o processo auxiliar (protocolo, interpretador, passo a passo,
  janelas) e as funções sem interface;
- `test_gui.py`: as funcionalidades principais do editor;
- `test_interactions.py`: explorador, teclas do editor e da consola, separadores,
  menus, diálogos, dicas e temporizadores;
- `test_scenarios.py`: situações de quem está a aprender (recursão funda, ciclos longos,
  ficheiros em Windows-1252, linhas enormes, duas janelas do tpy...);
- `support.py`: carrega o `tpy.pyw` e tem as bases `HelperTestCase` e
  `GuiTestCase`.

Os testes usam só a biblioteca padrão (`unittest`), por isso também correm com
o pytest.

## Notas técnicas

- O recolector de ciclos (`gc`) está desligado no processo do editor e é chamado
  periodicamente na thread principal. Assim, objetos Tk nunca são libertados nas
  threads que leem o processo auxiliar. Isso bloqueava a consola de forma rara.
- `TPY_FAULTHANDLER=1`: o processo auxiliar escreve as pilhas das threads ao
  receber SIGUSR1. Os testes usam isto para diagnosticar bloqueios.

## Ícones

Os ícones são PNG em `src/icons.py` (base64), com variantes para o tema
escuro. Para os alterar, editar `tools/make_icons.py` e executar
`python tools/make_icons.py` e `python tools/build.py`. É necessário o Pillow, mas só para quem mantém
o editor.
