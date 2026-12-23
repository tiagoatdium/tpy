import os
import re
import shutil
import sys
import tempfile
import threading
import time
import webbrowser

from .documents import document_column, document_text, hand_cursor, smooth_wheel, try_in_console
from .formulas import tex_spans
from .math_view import math_canvas
from .i18n import _, _n
from .markdown import parse_inline, parse_markdown, strip_markdown
from .storage import (
    atomic_write, data_dir, decode_source, folder_label, is_inside, save_version,
)
from .shortcuts import with_keys
from .testing import is_test_file
from .ui import COLORS, TEXT_EXTENSIONS, THEME, Tooltip, ask_choice, ask_directory, dialogs, show_dialog, tk, ttk
from .worksheets import (
    ANSWERS_FILE, FICHA_IGNORED, FichaAnswers, _same_content, copy_ficha_files, download_fichas,
    exercise_number, ficha_files, ficha_markdown, fichas_cache_dir, fichas_cache_time, fichas_source,
    fichas_zip_url, file_stamp, list_fichas, plan_ficha, read_worksheet, worksheet_folders,
)


# Um programa no enunciado, como `ola.py`.
PROGRAM_NAME = re.compile(r"[\w-]+(?:/[\w-]+)*\.py")


class FichasTab(ttk.Frame):
    """As fichas do curso: a lista e, ao abrir uma, o enunciado
    com o botão «Começar» (cria a pasta e copia os ficheiros iniciais)."""

    def __init__(self, master, app):
        super().__init__(master, style="Panel.TFrame")
        self.app = app
        scale = app.ui_scale
        self.current = None          # caminho relativo da ficha aberta («semana04/t»)
        self.root_dir = None         # pasta com as fichas (local ou cópia descarregada)
        self._listing = None
        self.loading = False
        self.note = None             # aviso sobre a origem (sem rede, erro)
        self.images = []
        self._files = frozenset()    # os ficheiros iniciais da ficha aberta
        self._fetch = None
        self.answers = None          # FichaAnswers da ficha aberta
        self._save_id = None
        self._section = 0
        self._counts = {}
        self._tables = []            # (grelha, larguras naturais), para acompanhar a largura
        self._answers_boxes = []     # caixas de resposta, idem
        self._refit_id = None
        self._fitted_width = None
        bar = self.bar = ttk.Frame(self, style="Panel.TFrame",
                                   padding=(int(30 * scale), int(10 * scale), int(30 * scale), 0))
        bar.pack(side="top", fill="x")
        self.back_button = ttk.Button(bar, text="← " + _("All worksheets"),
                                      style="Link.TButton", command=lambda: self.show_list(reuse=True))
        self.start_button = ttk.Button(bar, text=" " + _("Start"), style="Run.TButton",
                                       image=app.icons["run_white"], compound="left",
                                       command=self.start)
        Tooltip(self.start_button, _("Create the folder of this worksheet in your course "
                                     "folder, with the initial files, and open it"))
        self.refresh_button = ttk.Button(bar, text=" " + _("Update"), style="Link.TButton",
                                         image=app.icons["restart"], compound="left",
                                         command=self.refresh)
        Tooltip(self.refresh_button, _("Look for new worksheets"))
        self.view_button = ttk.Button(bar, style="Link.TButton", compound="left",
                                      command=app.worksheet_pane.toggle)
        Tooltip(self.view_button, lambda: with_keys(self._view_label(), "side"))
        self.close_button = ttk.Button(bar, style="Tool.TButton", image=app.icons["close"],
                                       command=lambda: app.close_tab(self))
        Tooltip(self.close_button, with_keys(_("Close"), "close"))
        Tooltip(self.back_button, _("All worksheets"))
        self.text = document_text(self, app)
        # Sem margem interior em cima: o Tk não esconde lá os widgets embutidos
        # (o «Copiar» de um bloco que já saiu ficava a flutuar). O espaço fica na barra.
        self.text.configure(pady=int(2 * scale))
        self.text.bind("<Configure>", self._refit_tables, add=True)
        self._actions = {}
        self.text.tag_bind("action", "<Button-1>", self._activate)
        hand_cursor(self.text, "action")
        self.refresh()

    # -- origem das fichas ------------------------------------------------

    def refresh(self):
        """Lê as fichas da pasta local, ou descarrega o repositório (em fundo)."""
        self._listing = None
        source = fichas_source(self.app.config)
        url = fichas_zip_url(source) if source else None
        self.note = None
        if source and url is None:
            self.root_dir = os.path.abspath(os.path.expanduser(source))
            if not os.path.isdir(self.root_dir):
                self.note = _("The worksheets folder was not found: {path}").format(
                    path=self.root_dir)
            self.redraw()
            return
        cache = fichas_cache_dir()
        self.root_dir = cache if os.path.isdir(cache) else None
        if url and self._fetch is None:
            self.loading = True
            result = {}

            def work():
                try:
                    download_fichas(url)
                except Exception as exc:          # sem rede, URL errado, ZIP estragado
                    result["error"] = exc

            self._fetch = threading.Thread(target=work, daemon=True)
            self._fetch.start()
            self.after(150, self._wait_fetch, result)
        self.redraw()

    def _wait_fetch(self, result):
        if self._fetch is not None and self._fetch.is_alive():
            self.after(150, self._wait_fetch, result)
            return
        self._fetch = None
        self.loading = False
        self._listing = None
        cache = fichas_cache_dir()
        self.root_dir = cache if os.path.isdir(cache) else None
        if "error" in result:
            when = fichas_cache_time(cache) if self.root_dir else None
            if when:
                self.note = _("No connection: showing the worksheets saved on {date}.").format(
                    date=time.strftime("%d/%m/%Y %H:%M", time.localtime(when)))
            else:
                self.note = _("The worksheets could not be downloaded: {error}").format(
                    error=result["error"])
        if self.current is None:
            self.redraw()

    def redraw(self):
        if self.current is not None and self.root_dir and \
                os.path.isfile(self.ficha_path(self.current)):
            self.show_ficha(self.current)
        else:
            self.show_list()

    def ficha_folder(self, rel):
        return os.path.join(self.root_dir, *rel.split("/"))

    def ficha_path(self, rel):
        return ficha_markdown(self.ficha_folder(rel))

    def answers_path(self, rel):
        """Onde ficam as respostas: na pasta da ficha, dentro da pasta do curso
        (ou, sem pasta do curso, na pasta de dados do tpy)."""
        course = self.app.course_folder()
        if course:
            return os.path.join(course, *rel.split("/"), ANSWERS_FILE)
        return self._answers_fallback(rel)

    @staticmethod
    def _answers_fallback(rel):
        return os.path.join(data_dir(), "respostas", rel.replace("/", "__") + ".json")

    # -- desenho ------------------------------------------------------------

    def _activate(self, event):
        # Um só conjunto de eventos do Tk para todas as páginas.
        for tag in self.text.tag_names("current"):
            if tag in self._actions:
                return self._actions[tag](event)

    def _begin(self):
        t = self.text
        self._actions.clear()
        # Antes de apagar o texto, libertar também os comandos Python dos
        # campos embutidos. Depois de delete, o Tk já não os enumera.
        for child in t.winfo_children():
            child.destroy()
        t.configure(state="normal")
        t.delete("1.0", "end")
        for tag in t.tag_names():
            if tag.startswith(("try", "go", "url", "open:", "task", "copy", "details_")) and \
                    tag not in ("try", "try_hint", "task_box", "task_done"):
                t.tag_delete(tag)
        self.images = []
        self.answers = None
        self._tables = []
        self._answers_boxes = []
        self._fitted_width = None
        return t

    def _end(self):
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)
        self.arrange_buttons()

    def _view_label(self):
        return _("Show in a tab") if self.app.worksheet_pane.split else _("Side by side")

    def arrange_buttons(self):
        side = self.app.worksheet_pane.split
        for button in self.bar.pack_slaves():
            button.pack_forget()
        if side:
            self.close_button.pack(side="right")
        if self.current is not None:
            self.start_button.pack(side="right", padx=2)
            self.back_button.pack(side="left")
        else:
            self.refresh_button.pack(side="right")
        self.view_button.pack(side="left", padx=2)
        self._align_bar()

    def _align_bar(self):
        """Os botões de cima ficam alinhados com a coluna de texto."""
        scale = self.app.ui_scale
        side = max(0, int(self.text.cget("padx")) - int(6 * scale))
        self.bar.configure(padding=(side, int(8 * scale), side, int(8 * scale)))
        width = (self.text.winfo_width() - 2 * side) / scale
        icon = "tab_book" if self.app.worksheet_pane.split else "layout_side"
        self.view_button.configure(image=self.app.icons[icon],
                                   text=" " + self._view_label() if width >= 365 else "")
        self.back_button.configure(text="← " + _("All worksheets") if width >= 485 else "←")
        self.start_button.configure(text=" " + _("Start") if width >= 245 else "")
        self.refresh_button.configure(text=" " + _("Update") if width >= 245 else "")

    def _embed(self, text, command):
        t = self.text
        button = ttk.Button(t, text=text, style="Link.TButton", command=command)
        t.window_create("end", window=button, padx=int(4 * self.app.ui_scale))
        return button

    def _started(self, course, rel):
        """As respostas contam mesmo quando o exercício é apenas de leitura."""
        target = os.path.join(course, *rel.split("/"))
        if FichaAnswers(os.path.join(target, ANSWERS_FILE)).values:
            return True
        source = self.ficha_folder(rel)
        for folder, dirs, names in os.walk(target):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in FICHA_IGNORED]
            for name in names:
                if name.startswith(".") or name.endswith((".novo", ".pyc")):
                    continue
                path = os.path.join(folder, name)
                if not _same_content(path, os.path.join(source, os.path.relpath(path, target))):
                    return True
        return False

    def _source_line(self):
        """Com as fichas numa pasta local: de onde vêm, com «Mudar…»
        (a «Pasta do curso» é outra coisa: onde fica o trabalho do aluno)."""
        source = fichas_source(self.app.config)
        if not source or fichas_zip_url(source) is not None:
            return
        t = self.text
        t.insert("end", _("Worksheets from:") + "  "
                 + folder_label(os.path.abspath(os.path.expanduser(source))), ("meta", "muted"))
        if os.environ.get("TPY_FICHAS"):
            t.insert("end", "  " + _("(set by the TPY_FICHAS variable)"), ("meta", "muted"))
        else:
            self._embed(_("Change…"), self.choose_local_source)
        t.insert("end", "\n", "meta")

    def _course_line(self, rel=None):
        """Onde fica o trabalho do aluno, com o botão para mudar a pasta do curso."""
        t = self.text
        course = self.app.course_folder()
        saved = self.app.config.get("course_folder")
        if course:
            if rel:
                target = os.path.join(course, *rel.split("/"))
                home = os.path.expanduser("~")
                if is_inside(target, home):
                    # Mais curto: «Documents/Python/semana04/t» em vez do caminho completo.
                    target = os.path.relpath(target, home)
                text = _("Your work for this worksheet goes to {folder}").format(folder=target)
            else:
                text = _("Course folder:") + "  " + folder_label(course)
            t.insert("end", text, ("meta", "muted"))
            self._embed(_("Change…"), self.change_course_folder)
        elif isinstance(saved, str) and os.path.isdir(saved) and self.app.inside_fichas(saved):
            t.insert("end", _("The course folder ({folder}) is inside the worksheets folder: "
                              "choose another one.").format(folder=saved), ("meta", "warn"))
            self._embed(_("Choose…"), self.change_course_folder)
        else:
            t.insert("end", _("You have not chosen the folder for your course work yet."),
                     "meta")
            self._embed(_("Choose…"), self.change_course_folder)
        t.insert("end", "\n", "meta")

    def show_list(self, reuse=False):
        if not self.leave_answers():
            return
        previous = self.current
        self.current = None
        t = self._begin()
        t.insert("end", _("Worksheets") + "\n", "h1")
        self._course_line()
        self._source_line()
        course = self.app.course_folder()
        if self.note:
            t.insert("end", self.note + "\n", ("p", "muted"))
        # Ao voltar, só a ficha aberta precisa de nova verificação. «Atualizar»
        # volta a ler os títulos e o estado de todas as pastas de trabalho.
        if reuse and self._listing and self._listing[0] == course:
            course, fichas, started = self._listing
            if course and previous:
                started[previous] = self._started(course, previous)
        else:
            fichas = list_fichas(self.root_dir)
            started = {rel: self._started(course, rel) for rel, title in fichas} if course else {}
            self._listing = (course, fichas, started)
        if not fichas:
            if self.loading:
                t.insert("end", _("Loading the worksheets…") + "\n", ("p", "muted"))
            elif not fichas_source(self.app.config):
                t.insert("end", _("Extract the ZIP. Choose the folder with the weeks, separate from your work.")
                         + "\n", "p")
                self._embed(_("Open worksheets folder…"), self.choose_local_source)
                t.insert("end", "\n", "p")
            elif not self.note:
                t.insert("end", _("No worksheets have been published yet.") + "\n", "p")
            self._end()
            return
        group = None
        for n, (rel, title) in enumerate(fichas):
            top = rel.split("/", 1)[0] if "/" in rel else ""
            if top != group:
                group = top
                if top:
                    t.insert("end", top + "\n", "h3")
            tag = f"go{n}"
            t.insert("end", "•\t", "entry")
            t.insert("end", title, ("entry", "link", "action", tag))
            t.insert("end", "   " + rel, ("entry", "muted"))
            if started.get(rel):
                t.insert("end", "   ✔ " + _("started"), ("entry", "done"))
            t.insert("end", "\n", "entry")
            self._actions[tag] = lambda e, r=rel: self.show_ficha(r)
        self._end()

    def show_ficha(self, rel):
        if not self.leave_answers():
            return
        path = self.ficha_path(rel)
        try:
            source = read_worksheet(path)
        except OSError as exc:
            self.note = str(exc)
            self.show_list()
            return
        self.current = rel
        t = self._begin()
        self.answers = FichaAnswers(self.answers_path(rel), self._answers_fallback(rel), source)
        if self.answers.dirty:
            self.save_answers()
        folder = self.ficha_folder(rel)
        files = ficha_files(folder)
        self._files = frozenset(files)
        self._course_line(rel)
        if files:
            before, after = _("Files: {files}").split("{files}")
            t.insert("end", before, ("meta", "muted"))
            for k, name in enumerate(files):
                t.insert("end", ", " if k else "", ("meta", "muted"))
                t.insert("end", name, ("meta", "muted") + (
                    ("file_link",) + self._file_tags(name) if self._is_file(name) else ()))
            t.insert("end", after + "\n", ("meta", "muted"))
        t.insert("end", "\n", "code_gap")
        self.render(parse_markdown(source), folder)
        self._end()

    def rerender(self):
        """Volta a desenhar a ficha aberta (por exemplo, depois do zoom)."""
        self._align_bar()
        if self.current is None:
            return
        position = self.text.yview()[0]
        self.show_ficha(self.current)
        self.text.yview_moveto(position)

    # Respostas do aluno: a chave de cada campo é «tipo:secção:número» (a secção é
    # o número do título ## onde está). answer_fields calcula as mesmas chaves a
    # partir do enunciado, para as respostas acompanharem as perguntas quando o
    # autor o altera.

    def _key(self, kind):
        self._counts[kind] = self._counts.get(kind, 0) + 1
        return f"{kind}:{self._section}:{self._counts[kind]}"

    def save_answers(self):
        if self.answers is None or self.answers.save():
            return True
        self.app.set_status(_("The answers could not be saved.") + " " + self.answers.path)
        return False

    def leave_answers(self):
        """Só destruir a ficha após gravar ou descartar explicitamente."""
        if self._save_id is not None:
            self.after_cancel(self._save_id)
            self._save_id = None
        while not self.save_answers():
            if self.answers.conflicts:
                choice = show_dialog(
                    self.app.root, _("Worksheets"),
                    _("Another window changed the same answers. Replace those changes?"),
                    detail=self.answers.path,
                    buttons=((_("Cancel"), None, "Tool.TButton"),
                             (_("Discard"), False, "Tool.TButton"),
                             (_("Replace"), True, "Danger.TButton")), default=0)
                if choice is None:
                    return False
                if not choice:
                    self.answers.dirty = False
                    break
                self.answers.accept_local_edits()
                continue
            choice = dialogs.askyesnocancel(
                _("Worksheets"), _("The answers could not be saved.") + "\n\n" + self.answers.path,
                parent=self.app.root, no=_("Discard"))
            if choice is None:
                return False
            if not choice:
                self.answers.dirty = False
                break
        return True

    def _changed(self):
        """Guarda as respostas pouco depois da última alteração."""
        if self._save_id is not None:
            self.after_cancel(self._save_id)
        self._save_id = self.after(600, self._save_now)

    def _save_now(self):
        self._save_id = None
        self.save_answers()

    def _scroll_with(self, widget):
        """A roda do rato sobre um campo continua a deslocar a ficha."""
        smooth_wheel(self.text, self.app.ui_scale, widget)

    def _entry(self, master, key, width, font):
        """Campo de uma linha para o aluno preencher (guardado em ``key``)."""
        T = THEME
        var = tk.StringVar(master, value=self.answers.get(key, ""))
        entry = tk.Entry(master, textvariable=var, width=width, font=font,
                         background=COLORS["hint_bg"], foreground=T["text"],
                         insertbackground=T["text"], relief="flat", highlightthickness=1,
                         highlightbackground=T["border"], highlightcolor=T["accent"],
                         selectbackground=COLORS["select"], selectforeground=T["text"])
        entry._var = var

        def changed(*_args):
            self.answers.set(key, var.get())
            self._changed()

        trace = var.trace_add("write", changed)
        entry.bind("<Destroy>", lambda e: var.trace_remove("write", trace))
        self._scroll_with(entry)
        return entry

    def _math_tags(self):
        """Estilos das fórmulas no meio do texto (com índices)."""
        t = self.text
        fonts = self.app.help_fonts
        size = abs(int(fonts["math"].cget("size")))
        t.tag_configure("math_mr", font=fonts["math"])
        t.tag_configure("math_mi", font=fonts["math_italic"])
        for pos, offset in (("_sub", -0.25), ("_sup", 0.4)):
            t.tag_configure("math_mr" + pos, font=fonts["math_small"],
                            offset=f"{offset * size:.1f}p")
            t.tag_configure("math_mi" + pos, font=fonts["math_small_italic"],
                            offset=f"{offset * size:.1f}p")

    def _is_file(self, text):
        """``text`` é um ficheiro da ficha, ou um programa que o aluno vai criar? Um nome
        como random.py não conta: esconderia o módulo do Python."""
        if text in self._files:
            return os.path.splitext(text)[1].lower() in TEXT_EXTENSIONS
        return bool(PROGRAM_NAME.fullmatch(text)) and \
            text[:-3] not in sys.stdlib_module_names

    def _file_tags(self, name):
        """As etiquetas que abrem o ficheiro ``name`` com um clique."""
        tag = "open:" + name
        self._actions[tag] = lambda e: self.open_worksheet_file(name)
        return "action", tag

    def _inline(self, content, tags, *, fields=True):
        t = self.text
        for piece, style in parse_inline(content):
            extra = ()
            if style in ("b", "i"):
                extra = (style,)
            elif style == "code":
                extra = ("file",) + self._file_tags(piece) if self._is_file(piece) else ("icode",)
            elif isinstance(style, tuple) and style[0] == "math":
                for text, math_style in tex_spans(style[1]):
                    t.insert("end", text, tags + ("math_" + math_style,))
                continue
            elif isinstance(style, tuple) and style[0] == "blank":
                if self.answers is None or not fields:
                    t.insert("end", piece, tags)
                    continue
                entry = self._entry(t, self._key("blank"), min(40, max(6, style[1])),
                                    self.app.help_fonts["body"])
                t.window_create("end", window=entry, align="center")
                continue
            elif isinstance(style, tuple):
                url = style[1]
                tag = f"url{len(t.tag_names())}"
                extra = ("link", tag)
                if re.match(r"https?://", url):
                    extra += ("action",)
                    self._actions[tag] = lambda e, u=url: webbrowser.open(u)
            t.insert("end", piece, tags + extra)

    def render(self, blocks, folder):
        t = self.text
        width = self._table_width()
        self._section = 0
        self._counts = {}
        self._math_tags()
        tables = 0
        for n, block in enumerate(blocks):
            kind = block[0]
            if kind in ("h1", "h2", "h3"):
                if kind == "h2":
                    self._section += 1
                    self._counts = {}
                code = self._line_start(block[1], (kind,))
                self._inline(block[1], (kind,))
                self._line_end((kind,), code)
            elif kind == "p":
                code = self._line_start(block[1], ("p",))
                self._inline(block[1], ("p",))
                self._line_end(("p",), code)
            elif kind == "li":
                _kind, content, level, marker = block
                tags = self._item_tags(level, blocks, n)
                code = self._line_start(content, tags)
                t.insert("end", (marker or ("•" if level == 0 else "◦")) + "\t", tags)
                self._inline(content, tags)
                self._line_end(tags, code)
            elif kind == "task":
                self._task(block, self._item_tags(block[2], blocks, n))
            elif kind == "code":
                self._code(block, n)
            elif kind == "details":
                self._details(block, str(n))
            elif kind == "note":
                for part in block[1]:
                    self._inline(part, ("note",))
                    t.insert("end", "\n", "note")
                t.insert("end", "\n", "code_gap")
            elif kind == "table":
                tables += 1
                self._table(block[1], tables)
            elif kind == "math":
                self._display_math(block[1])
            elif kind == "answer":
                self._answer_box(block[1])
            elif kind == "image":
                self._image(os.path.join(folder, *block[1].split("/")), block[2], width)
            elif kind == "hr":
                t.insert("end", "\n", "code_gap")

    # O fundo do `código` ocupa a altura toda da linha, incluindo o espaço
    # antes e depois do parágrafo (spacing1/spacing3): numa linha com código,
    # esse espaço passa para linhas vazias finas, sem fundo.

    @staticmethod
    def _item_tags(level, blocks, n):
        """Etiquetas de um item de lista; o último leva o espaço de um parágrafo."""
        tags = ("li", f"li{min(level, 2)}") if level else ("li",)
        last = n + 1 >= len(blocks) or blocks[n + 1][0] not in ("li", "task")
        return tags + (("li_end",) if last else ())

    def _space(self, tags, option):
        """Valor de ``option`` (spacing1, spacing3) na etiqueta que manda."""
        for tag in reversed(tags):
            value = self.text.tag_cget(tag, option)
            if value not in ("", None):
                return value
        return 0

    def _line_start(self, content, tags):
        """Prepara uma linha de texto: devolve se tem `código` e, nesse caso,
        põe antes o espaço que ``tags`` deixa acima da linha."""
        if not any(style == "code" for _piece, style in parse_inline(content)):
            return False
        self._gap(self._space(tags, "spacing1"))
        return True

    def _line_end(self, tags, code):
        """Termina a linha começada com ``_line_start``."""
        t = self.text
        if not code:
            t.insert("end", "\n", tags)
            return
        start = t.index("end-1c linestart")
        t.insert("end", "\n", tags)
        t.tag_add("flush", start, "end-1c")
        self._gap(self._space(tags, "spacing3"))

    def _gap(self, pixels):
        """Linha vazia com ``pixels`` de altura."""
        t = self.text
        pixels = int(t.winfo_fpixels(pixels or 0))
        if pixels <= 0:
            return
        font = self.app.gap_font
        tag = f"gap{pixels}"
        if tag not in t.tag_names():
            t.tag_configure(tag, font=font, spacing1=0, spacing2=0, spacing3=max(
                0, pixels - font.metrics("linespace")))
        t.tag_configure("flush", spacing1=0, spacing3=0)
        t.tag_raise("flush")
        t.insert("end", "\n", tag)

    def _window(self, widget, tags):
        """Põe ``widget`` numa linha própria, com o estilo ``tags`` (margens,
        alinhamento): a etiqueta tem de estar no próprio widget embutido."""
        t = self.text
        start = t.index("end-1c")
        t.window_create("end", window=widget)
        t.insert("end", "\n", tags)
        t.tag_add(tags if isinstance(tags, str) else tags[0], start, "end-1c")
        if not isinstance(tags, str):
            for tag in tags[1:]:
                t.tag_add(tag, start, "end-1c")

    def _details(self, block, ident):
        """Ajuda de leitura opcional. Abrir ou fechar não recria os campos."""
        t = self.text
        _, label, body = block
        tag = "details_" + ident
        button = ttk.Button(t, text="+ " + label, style="Link.TButton")
        self._scroll_with(button)
        self._window(button, "li")
        start = t.index("end-1c")
        for i, part in enumerate(body):
            child = f"{ident}_{i}"
            if part[0] == "details":
                self._details(part, child)
            elif part[0] == "code":
                self._code(part, child)
            else:
                self._inline(part[1], ("note",), fields=False)
                t.insert("end", "\n", "note")
        t.insert("end", "\n", "code_gap")
        # A etiqueta exterior tem prioridade sobre as interiores quando
        # fechada. Aberta, deixa cada bloco interior decidir a visibilidade.
        t.tag_configure(tag, elide=True)
        t.tag_add(tag, start, "end-1c")

        def toggle():
            opening = bool(t.tag_cget(tag, "elide"))
            t.tag_configure(tag, elide="" if opening else True)
            button.configure(text=("− " if opening else "+ ") + label)

        button.configure(command=toggle)

    def _task(self, block, tags):
        """Caixa que o aluno marca com um clique (☐ / ☑)."""
        t = self.text
        _kind, content, _level, default = block
        key = self._key("task")
        checked = bool(self.answers.get(key, default))
        tag = f"task{len(self._counts)}_{key}"
        code = self._line_start(content, tags)
        t.insert("end", ("☑" if checked else "☐"),
                 tags + ("task_box", "action", tag) + (("task_done",) if checked else ()))
        t.insert("end", "\t", tags)
        self._inline(content, tags)
        self._line_end(tags, code)

        def toggle(event=None):
            value = not bool(self.answers.get(key, default))
            self.answers.set(key, value)
            self._changed()
            start, end = t.tag_ranges(tag)[:2]
            all_tags = [x for x in t.tag_names(start) if x != "task_done"]
            t.configure(state="normal")
            t.delete(start, end)
            t.insert(start, "☑" if value else "☐",
                     tuple(all_tags) + (("task_done",) if value else ()))
            t.configure(state="disabled")
            return "break"

        self._actions[tag] = toggle

    def _code(self, block, n):
        t = self.text
        code = block[1]
        # Botão «Copiar», à direita, na primeira linha do bloco.
        T = THEME
        copy = tk.Label(t, text=_("Copy"), cursor="hand2", background=T["code_bg"],
                        foreground=T["accent"], font=self.app.help_fonts["small"],
                        padx=int(6 * self.app.ui_scale))

        def do_copy(event=None):
            t.clipboard_clear()
            t.clipboard_append(code)
            copy.configure(text="✓ " + _("Copied"))
            self.app.set_status(_("Code copied: paste it in the editor with Ctrl+V."))
            self.after(1500, lambda: copy.winfo_exists() and copy.configure(text=_("Copy")))

        copy.bind("<Button-1>", do_copy)
        Tooltip(copy, _("Copy the code"))
        self._scroll_with(copy)
        self._window(copy, ("code", "code_tools"))
        for k, line in enumerate(code.split("\n")):
            if line.startswith(">>> "):
                tag = f"try{n}_{k}"
                t.insert("end", "  " + line + "  ", ("code", "try", "action", tag))
                t.insert("end", "\n", "code")
                self._actions[tag] = lambda e, c=line[4:]: try_in_console(self.app, c)
            else:
                t.insert("end", "  " + line + "  \n", "code")
        t.insert("end", "\n", "code_gap")

    def _display_math(self, source):
        t = self.text
        T = THEME
        size = abs(int(self.app.help_fonts["math"].cget("size"))) * 1.12
        canvas = math_canvas(t, source, size, T["text"], T["panel"])
        if canvas is None:
            for text, math_style in tex_spans(source):
                t.insert("end", text, ("math_block", "math_" + math_style))
            t.insert("end", "\n", "math_block")
            return
        self._scroll_with(canvas)
        self._window(canvas, "math_block")

    def _answer_box(self, rows):
        """Caixa de resposta (uma linha só com «___» no enunciado)."""
        t = self.text
        T = THEME
        key = self._key("answer")
        font = self.app.help_fonts["body"]
        box = tk.Text(t, height=max(2, rows + 1), width=self._answer_chars(), wrap="word",
                      font=font, undo=True, background=COLORS["hint_bg"],
                      foreground=T["text"], insertbackground=T["text"], relief="flat",
                      highlightthickness=1, highlightbackground=T["border"],
                      highlightcolor=T["accent"], padx=6, pady=4,
                      selectbackground=COLORS["select"], selectforeground=T["text"])
        box.insert("1.0", self.answers.get(key, ""))
        box.edit_modified(False)

        def changed(event=None):
            if box.edit_modified():
                self.answers.set(key, box.get("1.0", "end-1c"))
                box.edit_modified(False)
                self._changed()

        box.bind("<<Modified>>", changed)
        self._answers_boxes.append(box)
        self._scroll_with(box)
        self._window(box, "answer")

    def _answer_chars(self):
        """Largura de uma caixa de resposta (em carateres): a da coluna."""
        font = self.app.help_fonts["body"]
        return max(20, (self._table_width() - 16) // max(1, font.measure("0")))

    def _table(self, rows, number):
        """Tabela com grelha, da largura da ficha; as células vazias do corpo são
        campos para preencher e as outras têm texto que se pode selecionar."""
        t = self.text
        T = THEME
        fonts = self.app.help_fonts
        scale = self.app.ui_scale
        columns = max(len(row) for row in rows)
        rows = [row + [""] * (columns - len(row)) for row in rows]
        grid = tk.Frame(t, background=T["border"], padx=1, pady=1)
        self._scroll_with(grid)
        natural = [0] * columns
        pad = int(8 * scale)
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                head = r == 0
                stripped = cell.strip()
                place = {"row": r, "column": c, "sticky": "nsew",
                         "padx": (0 if c == 0 else 1, 0), "pady": (0 if r == 0 else 1, 0)}
                if not head and (not stripped or re.fullmatch(r"_{3,}", stripped)):
                    key = f"cell:{self._section}:{number}:{r}:{c}"
                    widget = self._entry(grid, key, 4, fonts["body"])
                    widget.configure(highlightthickness=0)
                    widget.grid(ipady=int(3 * scale), **place)
                    header = fonts["bold"].measure(strip_markdown(rows[0][c]))
                    natural[c] = max(natural[c], header + 2 * pad,
                                     fonts["body"].measure("0" * 12))
                    continue
                widget, width = self._cell_text(grid, cell, head)
                widget.grid(**place)
                natural[c] = max(natural[c], width + 2 * pad + 4)
        self._tables.append((grid, natural))
        self._fit_table(grid, natural)
        self._window(grid, "table")

    def _cell_text(self, master, content, head):
        """Uma célula: texto só de leitura (selecionável), com `código`, negrito e
        fórmulas. Devolve o widget e a largura do texto numa só linha."""
        T = THEME
        fonts = self.app.help_fonts
        scale = self.app.ui_scale
        base = fonts["bold"] if head else fonts["body"]
        cell = tk.Text(master, wrap="word", width=1, height=1, font=base,
                       background=T["panel_alt"] if head else T["panel"],
                       foreground=T["text"], relief="flat", borderwidth=0,
                       highlightthickness=0, padx=int(8 * scale), pady=int(3 * scale),
                       cursor="xterm", insertwidth=0, takefocus=0, spacing1=0, spacing3=0,
                       selectbackground=COLORS["select"], selectforeground=T["text"],
                       inactiveselectbackground=COLORS["select"])
        cell.tag_configure("b", font=fonts["bold"])
        cell.tag_configure("i", font=fonts["italic"])
        cell.tag_configure("code", font=fonts["mono_bold" if head else "mono"])
        cell.tag_configure("file", font=fonts["mono_bold" if head else "mono"],
                           foreground=T["accent"], background=T["accent_soft"])
        size = abs(int(fonts["math"].cget("size")))
        for name, font in (("mr", "math"), ("mi", "math_italic")):
            cell.tag_configure("math_" + name, font=fonts[font])
            for pos, offset in (("_sub", -0.25), ("_sup", 0.4)):
                small = "math_small_italic" if name == "mi" else "math_small"
                cell.tag_configure("math_" + name + pos, font=fonts[small],
                                   offset=f"{offset * size:.1f}p")
        width = 0
        for piece, style in parse_inline(content.strip()):
            if isinstance(style, tuple) and style[0] == "math":
                for text, math_style in tex_spans(style[1]):
                    tag = "math_" + math_style
                    cell.insert("end", text, tag)
                    width += fonts["math_small" if "_s" in math_style else "math"].measure(text)
                continue
            tag = {"b": "b", "i": "i", "code": "code"}.get(style, "") if isinstance(
                style, str) else ""
            font = {"b": fonts["bold"], "i": fonts["italic"],
                    "code": fonts["mono_bold" if head else "mono"]}.get(tag, base)
            cell.insert("end", piece, "file" if tag == "code" and self._is_file(piece)
                        else tag or ())
            width += font.measure(piece)
        cell.configure(state="disabled")
        if cell.tag_ranges("file"):
            cell.tag_bind("file", "<Enter>", lambda e: cell.configure(cursor="hand2"))
            cell.tag_bind("file", "<Leave>", lambda e: cell.configure(cursor="xterm"))

            def open_cell(event):
                span = cell.tag_prevrange("file", "current + 1c")
                if span and not cell.tag_ranges("sel"):
                    self.open_worksheet_file(cell.get(*span))

            cell.tag_bind("file", "<ButtonRelease-1>", open_cell)
        # Um clique simples prepara a expressão na consola. Arrastar continua
        # a selecionar texto, sem substituir o que está a ser escrito.
        if not head and cell.tag_ranges("code"):
            cell.tag_configure("code", foreground=T["accent"])
            cell.tag_bind("code", "<Enter>", lambda e: cell.configure(cursor="hand2"))
            cell.tag_bind("code", "<Leave>", lambda e: cell.configure(cursor="xterm"))

            def try_cell(event):
                if cell.tag_ranges("sel"):
                    return
                span = cell.tag_prevrange("code", "current + 1c")
                if span:
                    try_in_console(self.app, cell.get(*span))

            cell.tag_bind("code", "<ButtonRelease-1>", try_cell)
        # Selecionar com o rato e copiar com Ctrl+C.
        cell.bind("<Button-1>", lambda e: cell.focus_set(), add=True)
        cell.bind("<Configure>", lambda e: self._fit_cell_height(cell))
        self._scroll_with(cell)
        return cell, width

    @staticmethod
    def _fit_cell_height(cell):
        """A altura da célula acompanha o número de linhas do texto (com quebras)."""
        try:
            lines = int(cell.tk.call(cell._w, "count", "-displaylines", "1.0", "end-1c")) + 1
        except (tk.TclError, ValueError):
            return
        if int(cell.cget("height")) != max(1, lines):
            cell.configure(height=max(1, lines))

    def _table_width(self):
        """Largura disponível para uma tabela (a do texto, sem margens)."""
        t = self.text
        width = t.winfo_width() - 2 * int(t.cget("padx"))
        if t.winfo_width() <= 1:
            width = document_column(t, self.app)
        return max(120, width - 8)

    def _fit_table(self, grid, natural):
        """Reparte a largura da ficha pelas colunas, na proporção do conteúdo."""
        available = self._table_width() - (len(natural) + 1)
        total = sum(natural) or 1
        # Reservar o mínimo antes de repartir o resto. Impor o mínimo no
        # fim empurrava as últimas colunas para fora de uma ficha estreita.
        minimum = min(int(60 * self.app.ui_scale), available // len(natural))
        extra = available - minimum * len(natural)
        for c, size in enumerate(natural):
            grid.columnconfigure(c, minsize=minimum + int(extra * size / total), weight=0)

    def _refit_tables(self, event=None):
        self._align_bar()
        if self._refit_id is not None:
            self.after_cancel(self._refit_id)
        self._refit_id = self.after(80, self._refit_now)

    def _refit_now(self):
        self._refit_id = None
        width = self._table_width()
        if width == self._fitted_width:
            return
        self._fitted_width = width
        for grid, natural in self._tables:
            if grid.winfo_exists():
                self._fit_table(grid, natural)
        for i, (name, original, shown, factor) in enumerate(self.images):
            new_factor = -(-original.width() // width)
            if new_factor != factor:
                resized = original if new_factor == 1 else original.subsample(new_factor)
                self.text.image_configure(name, image=resized)
                self.images[i] = (name, original, resized, new_factor)
        chars = self._answer_chars()
        for box in self._answers_boxes:
            if box.winfo_exists():
                box.configure(width=chars)

    def _image(self, path, alt, width):
        t = self.text
        try:
            image = tk.PhotoImage(master=t, file=path)
        except (tk.TclError, OSError):
            t.insert("end", "[" + (alt or os.path.basename(path)) + "]\n", ("p", "muted"))
            return
        factor = -(-image.width() // width) if image.width() > width else 1
        shown = image.subsample(factor) if factor > 1 else image
        name = t.image_create("end", image=shown)
        self.images.append((name, image, shown, factor))
        t.insert("end", "\n", "image")

    # -- ações -------------------------------------------------------------

    def change_course_folder(self):
        if not self.leave_answers():
            return
        if self.app.choose_course_folder(force=True):
            self.redraw()
            self.save_answers()

    def choose_local_source(self):
        if not self.leave_answers():
            return
        source = fichas_source(self.app.config)
        local = source and fichas_zip_url(source) is None
        path = ask_directory(self.app.root, _("Folder with the worksheets"),
                             initialdir=os.path.expanduser(source) if local else self.app.folder)
        if path:
            self.app.config["fichas_source"] = os.path.abspath(path)
            self.app.save_settings()
            self.current = None             # a lista das fichas da pasta nova
            self.refresh()

    def open_worksheet_file(self, name, ask=None):
        """Um clique no nome de um ficheiro abre-o. Se for preciso, começa a ficha."""
        rel, app = self.current, self.app
        if rel is None:
            return
        given = os.path.isfile(os.path.join(self.ficha_folder(rel), *name.split("/")))

        def path():
            course = app.course_folder()
            return course and os.path.join(course, *rel.split("/"), *name.split("/"))

        if not path() or not os.path.isfile(path()) and (
                given or not os.path.isdir(os.path.dirname(path()))):
            self.start()
            if not path() or not os.path.isdir(os.path.dirname(path())):
                return                             # o aluno cancelou
        target = path()
        if not os.path.isfile(target):
            if given:
                return
            ask = ask or (lambda: show_dialog(
                app.root, _("Worksheets"), _("{name} does not exist yet. Create it?").format(
                    name=name), icon="question",
                buttons=((_("Cancel"), False, "Tool.TButton"),
                         (_("Create file"), True, "Run.TButton")), default=1, cancel=False))
            if not ask():
                return
            try:
                with open(target, "x", encoding="utf-8"):
                    pass
            except OSError as exc:
                dialogs.showerror(_("New file"), str(exc), parent=app.root)
                return
            app.file_tree.refresh()
        tab = app.open_file(target)
        if tab is not None:
            app.file_tree.reveal(target)
            tab.text.focus_set()

    def start(self, ask=None):
        """Cria <pasta do curso>/<ficha>, copia os ficheiros iniciais que faltam, fecha
        os ficheiros de outras pastas e abre o programa do primeiro exercício.

        Nunca escreve por cima do trabalho do aluno. A exceção são os testes
        que o autor corrigiu depois: pergunta antes, e a versão antiga fica
        nas versões anteriores do ficheiro."""
        app = self.app
        if self.current is None:
            return
        rel = self.current
        folder = self.ficha_folder(rel)
        saved = app.config.get("course_folder")
        if app.course_folder() is None and isinstance(saved, str) and app.inside_fichas(saved):
            app.warn_course_inside_fichas(saved)
            course = app.choose_course_folder(force=True)
        else:
            course = app.course_folder() or app.choose_course_folder()
        if not course:
            return
        # A ficha pode ter sido aberta antes de escolher a pasta do curso.
        if self.answers.path != self.answers_path(rel):
            if not self.leave_answers():
                return
            self.show_ficha(rel)
            if not self.save_answers():
                return
        target = os.path.join(course, *rel.split("/"))
        # Os ficheiros de outras fichas saem do caminho. Pergunta por todos
        # antes de mexer em alguma coisa: ao cancelar, fica tudo como estava.
        previous = [tab for path, tab in app.tabs.items() if not is_inside(path, target)]
        if not all(app._confirm_close(tab) for tab in previous):
            return
        new, same, changed = plan_ficha(folder, target)
        # Quem estuda altera os próprios testes. Só uma nova distribuição
        # justifica propor a atualização. Sem base conhecida, preservar ambos.
        versions = app.config.setdefault("worksheet_tests", {}).setdefault(target, {})
        tests, separate, stamps = [], [], {}
        try:
            for name in new + same + changed:
                if not is_test_file(name):
                    continue
                stamp = stamps[name] = file_stamp(os.path.join(folder, name))
                if name not in changed or stamp == versions.get(name):
                    continue
                mine = os.path.join(target, name)
                tab = app.tabs.get(mine)
                if tab:
                    tab.refresh_now()
                if (not app.keep_history or (tab and tab.dirty)
                        or file_stamp(mine) != versions.get(name)):
                    separate.append(name)
                else:
                    tests.append(name)
        except OSError as exc:
            dialogs.showerror(_("Worksheets"), str(exc), parent=app.root)
            return
        replace = []
        if tests:
            ask = ask or (lambda title, message, detail: ask_choice(
                app.root, title, message, detail,
                yes=_("Replace"), no=_("Keep mine")))
            if ask(_("Updated tests"),
                   _n("There is a new version of the test file {names}. Replace yours?",
                      "There are new versions of the test files {names}. Replace yours?",
                      len(tests), names=", ".join(tests)),
                   _("Your current version stays in \"Previous versions…\" "
                     "(right-click the tab).")):
                replace = tests
        try:
            os.makedirs(target, exist_ok=True)
            for f in replace:
                mine = os.path.join(target, *f.split("/"))
                tab = app.tabs.get(mine)
                if tab is not None:
                    tab.refresh_now()
                    if tab.dirty:
                        return
                if file_stamp(mine) != versions[f]:
                    return
                with open(mine, "rb") as old:
                    text, _encoding = decode_source(old.read())
                if app.keep_history:
                    save_version(mine, text.replace("\r\n", "\n"))
            copy_ficha_files(folder, target, new)
            for name in replace:
                with open(os.path.join(folder, name), "rb") as source:
                    atomic_write(os.path.join(target, name), source.read())
            for name in separate:
                mine = os.path.join(target, name)
                with tempfile.NamedTemporaryFile(dir=os.path.dirname(mine),
                        prefix=os.path.basename(mine) + ".", suffix=".novo", delete=False) as copy:
                    with open(os.path.join(folder, name), "rb") as source:
                        shutil.copyfileobj(source, copy)
                app.console.separator(_("New tests saved separately in {path}. Your file was kept.")
                                      .format(path=copy.name), kind="info")
            for name in new + same + replace + separate:
                if name in stamps:
                    versions[name] = stamps[name]
            if stamps:
                app.save_settings()
        except OSError as exc:
            dialogs.showerror(_("Worksheets"),
                              _("The files could not be copied:\n{error}").format(error=exc),
                              parent=app.root)
            return
        files = [f for f in new + same + changed if f.endswith(".py")]
        work = worksheet_folders(files)[0]
        working_dir = os.path.normpath(os.path.join(target, work))
        if os.path.normcase(working_dir) != os.path.normcase(app.folder or ""):
            app.set_folder(working_dir, show=course)
        else:
            app.file_tree.refresh()
            app.file_tree.reveal(working_dir)
        files.sort(key=lambda f: (os.path.dirname(f) != work, is_test_file(f),
                                  exercise_number(os.path.join(folder, f)), f))
        for name in replace:
            tab = app.tabs.get(os.path.join(target, name))
            if tab:
                tab.reload_if_changed()
        for tab in previous:
            app.close_tab(tab, ask=False)          # já perguntou
        primary = next((name for name in files if os.path.dirname(name) == work
                        and not is_test_file(name)), None)
        if primary:
            app.open_file(os.path.join(target, primary))
        app.file_tree.open_folder(working_dir, primary and os.path.join(target, primary))
        app.console.separator(_n("Worksheet ready in {folder}: {n} new file.",
                                 "Worksheet ready in {folder}: {n} new files.",
                                 len(new), folder=target), kind="info")
        # Se não mudámos de pasta, não chega outro evento «ready» depois da faixa.
        if app.state == "idle":
            app.console.prompt(continuation=bool(app.console.buffer))
