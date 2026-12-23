import os

from .backend import (
    BANNER_KINDS, MAX_CONSOLE_LINE, MAX_CONSOLE_LINES, PYTEST_LINK_RE, TRACEBACK_RE,
)
from .i18n import _, shortcut
from .shortcuts import bind_shortcut, main_key, with_keys
from .language import INDENT_WIDTH
from .memory import VariablesPanel
from .ui import (
    COLORS, Completer, GuardedText, Tooltip, bind_caps_lock, menu_label, themed_menu, tk, ttk,
)


class Console(ttk.Frame):
    """Saída dos programas, input() e interpretador ``>>>``.

    Tudo o que está antes da marca ``iomark`` é só de leitura; depois dela
    está o que o utilizador está a escrever.
    """

    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        header = ttk.Frame(self, style="Panel.TFrame")
        header.pack(fill="x")
        self.title = ttk.Label(header, text=_("CONSOLE"), style="Pane.TLabel", anchor="w")
        self.title.pack(side="left")
        self.variables_button = ttk.Button(header, text=" " + _("Variables"),
                                           style="Small.TButton", command=self.toggle_variables)
        self.variables_button.pack(side="right", padx=(0, 8), pady=2)
        Tooltip(self.variables_button, _("Show or hide the variables panel"))
        self.clear_button = ttk.Button(header, text=_("Clear"), style="Small.TButton",
                                       command=self.clear)
        self.clear_button.pack(side="right", padx=(0, 4), pady=2)
        Tooltip(self.clear_button, with_keys(_("Clear the console"), "clear"))
        self.restart_button = ttk.Button(header, text=" " + _("Restart"), style="Small.TButton",
                                         image=app.icons["restart"], compound="left",
                                         command=app.restart_shell)
        self.restart_button.pack(side="right", padx=(0, 4), pady=2)
        Tooltip(self.restart_button, _("Restart the interpreter: clears all variables"))
        hint = ttk.Label(header, text=_("Type Python after >>> and press Enter"),
                         style="Hint.TLabel")

        def fit_hint(event):
            needed = (self.title.winfo_reqwidth() + self.variables_button.winfo_reqwidth()
                      + self.clear_button.winfo_reqwidth() + self.restart_button.winfo_reqwidth()
                      + hint.winfo_reqwidth() + 40 * app.ui_scale)
            if event.width >= needed:
                hint.pack(side="left", padx=(4, 8), pady=(8, 4))
            else:
                hint.pack_forget()

        header.bind("<Configure>", fit_hint)
        self.split = ttk.Panedwindow(self, orient="horizontal")
        self.split.pack(fill="both", expand=True)
        body = ttk.Frame(self.split, style="Panel.TFrame")
        self.split.add(body, weight=3)
        # Filho de work_pane (e não da consola): assim pode passar para a
        # direita da janela (disposição lateral) sem perder o conteúdo.
        self.variables = VariablesPanel(app.work_pane, app)
        if app.config.get("variables_panel", True) and not app.variables_side:
            self.split.add(self.variables, weight=1)
        self._split_done = False
        self.split.bind("<Configure>", self._initial_split, add=True)
        self.text = GuardedText(
            body, self._allow_edit, wrap="char", undo=False, font=app.console_font,
            bg=COLORS["console_bg"], fg=COLORS["out"], insertbackground=COLORS["fg"],
            insertwidth=2, selectbackground=COLORS["select"],
            selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"], relief="flat",
            borderwidth=0, padx=10, pady=6, highlightthickness=0)
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        # O botão «Variáveis» acaba antes da coluna das barras de deslocamento
        # (a da consola, ou a das variáveis), sem entrar por elas.
        self.variables_button.pack_configure(
            padx=(0, scroll.winfo_reqwidth() + int(4 * app.ui_scale)))

        self.text.tag_configure("prompt", font=app.console_bold)
        for kind in BANNER_KINDS:
            self.text.tag_configure(f"banner_{kind}", font=app.console_banner,
                                    spacing1=4, spacing3=4, lmargin1=8)
        self.apply_colors()
        self.text.tag_configure("link", underline=True)
        self.text.tag_bind("link", "<Enter>",
                           lambda e: self.text.configure(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>",
                           lambda e: self.text.configure(cursor="xterm"))
        self.text.tag_bind("link", "<Button-1>", self._on_link)
        self.text.tag_raise("sel")
        self.text.mark_set("iomark", "end-1c")
        self.text.mark_gravity("iomark", "left")

        self.history = []
        self.history_pos = None
        self.buffer = []
        self._links = {}
        self._link_count = 0

        t = self.text
        t.bind("<Key>", self._on_key)
        t.bind("<Return>", self._on_return)
        t.bind("<KP_Enter>", self._on_return)
        t.bind("<BackSpace>", self._on_backspace)
        t.bind("<Up>", lambda e: self._history_move(-1))
        t.bind("<Down>", lambda e: self._history_move(+1))
        t.bind("<Home>", self._on_home)
        t.bind("<Tab>", self._on_tab)
        bind_shortcut(t, "interrupt", self._on_ctrl_c)
        bind_shortcut(t, "eof", self._on_ctrl_d)
        t.bind("<<Paste>>", self._before_paste)
        bind_caps_lock(t)
        if app.autocomplete:
            self.completer = Completer(app, t, app.console_completions,
                                       enabled=lambda: not t.compare("insert", "<", "iomark"))
        t.bind("<Button-3>", self._on_menu)
        t.bind("<Button-2>", self._on_menu)
        self.menu = themed_menu(self)
        self.menu.add_command(label=menu_label(_("Copy")), accelerator=main_key("interrupt"),
                              command=lambda: t.event_generate("<<Copy>>"))
        self.menu.add_command(label=menu_label(_("Paste")), accelerator=shortcut("Ctrl+V"),
                              command=lambda: t.event_generate("<<Paste>>"))
        self.menu.add_separator()
        self.menu.add_command(label=menu_label(_("Clear console")), accelerator=main_key("clear"),
                              command=self.clear, image=app.icons["clear"], compound="left")

    def _initial_split(self, event=None):
        """A consola fica com 60 % da largura e o painel das variáveis com o resto."""
        width = self.split.winfo_width()
        if self._split_done or width < 300 or len(self.split.panes()) < 2:
            return
        self._split_done = True
        try:
            self.split.sashpos(0, int(width * 0.6))
        except tk.TclError:
            pass

    def variables_holder(self):
        """Onde fica o painel das variáveis: ao lado da consola ou à direita
        da janela (disposição lateral)."""
        return self.app.work_pane if self.app.variables_side else self.split

    def variables_shown(self):
        return str(self.variables) in self.variables_holder().panes()

    def show_variables(self, show=True):
        holder = self.variables_holder()
        if show == self.variables_shown():
            return
        if not show:
            holder.forget(self.variables)
            self.app.worksheet_pane.arrange()
            return
        # Peso 0 ao lado: mantém a largura quando a janela muda de tamanho.
        holder.add(self.variables, weight=0 if self.app.variables_side else 1)
        # A divisória só se pode pôr depois de o Tk arrumar o painel.
        holder.update_idletasks()
        if self.app.variables_side:
            self.app.worksheet_pane.arrange()
            self.app.apply_side_width()
        else:
            self._split_done = False
            self._initial_split()

    def toggle_variables(self):
        show = not self.variables_shown()
        self.show_variables(show)
        self.app.config["variables_panel"] = show

    def apply_colors(self):
        self.text.configure(
            bg=COLORS["console_bg"], fg=COLORS["out"], insertbackground=COLORS["fg"],
            selectbackground=COLORS["select"], selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"])
        for tag in ("out", "err", "stdin", "prompt", "info", "test_pass", "test_fail"):
            self.text.tag_configure(tag, foreground=COLORS[tag])
        self.text.tag_configure("hint", background=COLORS["hint_bg"],
                                foreground=COLORS["hint_fg"], lmargin1=8, lmargin2=8,
                                spacing1=2, spacing3=4)
        for kind in BANNER_KINDS:
            self.text.tag_configure(f"banner_{kind}",
                                    background=COLORS[f"banner_{kind}_bg"],
                                    foreground=COLORS[f"banner_{kind}_fg"])

    # -- edição protegida -------------------------------------------------

    def _allow_edit(self, op, args):
        try:
            return not self.text.compare(args[0], "<", "iomark")
        except (tk.TclError, IndexError):
            return True

    def _input_text(self):
        return self.text.get("iomark", "end-1c")

    def _set_input(self, value):
        self.text.delete("iomark", "end-1c")
        self.text.insert("end-1c", value)
        self.text.mark_set("insert", "end-1c")
        self.text.see("end")

    def _at_bottom(self):
        return self.text.yview()[1] >= 0.999

    def write(self, s, tag="out", link_base=None, link=None):
        """Escreve saída antes da linha que o utilizador está a escrever.

        ``link`` = (caminho, linha): o texto escrito abre esse ficheiro."""
        if not s:
            return
        s = s.replace("\r\n", "\n")
        t = self.text
        s = self._cut_long_lines(s, int(t.index("iomark").split(".")[1]))
        if not s:
            return
        follow = self._at_bottom()
        t.mark_set("outmark", "iomark")
        t.mark_gravity("outmark", "right")
        start = t.index("iomark")
        t.raw("insert", "outmark", s, (tag,))
        t.mark_set("iomark", "outmark")
        if tag == "err" or link_base:
            self._mark_links(start, t.index("iomark"), link_base)
        if link:
            self._add_link(start, t.index("iomark"), *link)
        self._trim()
        if follow:
            t.see("end")

    @staticmethod
    def _cut_long_lines(s, column):
        """Corta as linhas com mais de MAX_CONSOLE_LINE caracteres; ``column``
        é onde a linha atual da consola já vai (a saída chega aos bocados)."""
        if column + len(s) <= MAX_CONSOLE_LINE:
            return s
        parts = s.split("\n")
        for i, part in enumerate(parts):
            room = MAX_CONSOLE_LINE - column
            if len(part) > room:
                # Uma linha já cortada passa do limite com o aviso: o resto sai.
                parts[i] = part[:room] + " " + _("… (line too long: the rest is not shown)") \
                    if room > 0 else ""
            column = 0
        return "\n".join(parts)

    def _mark_links(self, start, end, base=None):
        """Ligações para ficheiro e linha: tracebacks do Python e, com ``base``
        (pasta onde o pytest correu), as linhas "ficheiro.py:23:" do pytest."""
        first = int(start.split(".")[0])
        last = int(end.split(".")[0])
        for line in range(first, last + 1):
            content = self.text.get(f"{line}.0", f"{line}.end")
            found = [(m.group(1), int(m.group(2)), m.start(), m.end())
                     for m in TRACEBACK_RE.finditer(content)]
            if base:
                m = PYTEST_LINK_RE.match(content)
                if m:
                    found.append((os.path.join(base, m.group(1)), int(m.group(2)),
                                  0, m.end() - 1))
            for path, number, a, b in found:
                if "link" not in self.text.tag_names(f"{line}.{a}"):
                    self._add_link(f"{line}.{a}", f"{line}.{b}", path, number)

    def _add_link(self, start, end, path, number):
        if not os.path.isfile(path):
            return
        self._link_count += 1
        tag = f"link{self._link_count}"
        self._links[tag] = (os.path.abspath(path), number)
        self.text.tag_add("link", start, end)
        self.text.tag_add(tag, start, end)

    def _on_link(self, event):
        index = self.text.index(f"@{event.x},{event.y}")
        for tag in self.text.tag_names(index):
            if tag in self._links:
                path, number = self._links[tag]
                self.app.open_file(path, line=number, mark_error=True)
                return "break"

    def _trim(self):
        lines = int(self.text.index("end-1c").split(".")[0])
        excess = lines - MAX_CONSOLE_LINES
        if excess > 200:
            self.text.raw("delete", "1.0", f"{excess + 1}.0")
            self._drop_dead_links()

    def _drop_dead_links(self):
        """Apaga as marcas das ligações cujo texto já saiu da consola (um
        programa que escreve muitos erros criava milhares de marcas no Text)."""
        for tag in list(self._links):
            if not self.text.tag_ranges(tag):
                self.text.tag_delete(tag)
                del self._links[tag]

    def clear(self):
        pending = self._input_text()
        self.text.raw("delete", "1.0", "iomark")
        self._drop_dead_links()
        if self.app.state == "idle":
            self.text.raw("delete", "1.0", "end")
            self.text.mark_set("iomark", "1.0")
            self.prompt(continuation=bool(self.buffer))
            self._set_input(pending)

    def _ensure_newline(self):
        if self.text.compare("iomark", ">", "1.0"):
            if self.text.get("iomark-1c", "iomark") != "\n":
                self.write("\n")

    def _drop_empty_prompt(self):
        """Retira um ``>>> `` que ficou por usar (antes de Executar)."""
        if self._input_text():
            return
        line_start = self.text.index("iomark linestart")
        if self.text.get(line_start, "iomark") in (">>> ", "... "):
            self.text.raw("delete", line_start, "iomark")

    def separator(self, label, kind="info"):
        """Faixa a toda a largura: início de uma execução ou reinício."""
        self._drop_empty_prompt()
        self._ensure_newline()
        self.write(f"{label}\n", f"banner_{kind}")

    def prompt(self, continuation=False):
        # Um interpretador novo (por exemplo, noutra pasta) não repete um >>> vazio.
        if not continuation and self.text.get("end-1c linestart", "end-1c") == ">>> " \
                and not self._input_text():
            return
        self._ensure_newline()
        self.write("... " if continuation else ">>> ", "prompt")

    # -- teclas ----------------------------------------------------------

    def _move_to_input(self):
        if self.text.compare("insert", "<", "iomark"):
            self.text.mark_set("insert", "end-1c")
        self.text.see("insert")

    def _on_key(self, event):
        if event.char and event.char.isprintable():
            try:
                if self.text.compare("sel.first", "<", "iomark"):
                    self.text.tag_remove("sel", "1.0", "end")
            except tk.TclError:
                pass
            self._move_to_input()

    def _before_paste(self, event):
        try:
            if self.text.compare("sel.first", "<", "iomark"):
                self.text.tag_remove("sel", "1.0", "end")
        except tk.TclError:
            pass
        self._move_to_input()

    def _on_backspace(self, event):
        if self.text.tag_ranges("sel"):
            if self.text.compare("sel.first", "<", "iomark"):
                return "break"
            return None
        if self.text.compare("insert", "<=", "iomark"):
            return "break"
        return None

    def _on_home(self, event):
        if self.text.compare("insert", ">=", "iomark"):
            self.text.mark_set("insert", "iomark")
            return "break"
        return None

    def _on_tab(self, event):
        self._move_to_input()
        self.text.insert("insert", " " * INDENT_WIDTH)
        return "break"

    def _on_menu(self, event):
        self.menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _on_ctrl_c(self, event):
        if self.text.tag_ranges("sel"):
            self.text.event_generate("<<Copy>>")
            return "break"
        self.app.interrupt()
        return "break"

    def _on_ctrl_d(self, event):
        if self.app.state == "busy" and self.app.waiting_input and not self._input_text():
            self.app.backend.send(cmd="eof")
            self.app.waiting_input = False
        return "break"

    def cancel_input(self):
        """Ctrl+C sem programa a correr: descartar o que estava escrito."""
        self.text.mark_set("iomark", "end-1c")
        self.buffer = []
        self.write("\nKeyboardInterrupt\n", "err")
        self.prompt()

    def _on_return(self, event):
        t = self.text
        if t.compare("insert", "<", "iomark"):
            t.mark_set("insert", "end-1c")
            return "break"
        line = self._input_text()
        start = t.index("iomark")
        t.raw("insert", "end-1c", "\n")
        t.tag_add("stdin", start, "end-1c")
        t.mark_set("iomark", "end-1c")
        t.see("end")
        self.history_pos = None
        self.app.console_line(line)
        return "break"

    def _history_move(self, step):
        if self.app.state != "idle" or not self.history:
            return None
        if self.text.compare("insert", "<", "iomark"):
            return None
        if self.history_pos is None:
            if step > 0:
                return "break"
            self.history_pos = len(self.history)
        self.history_pos = max(0, min(len(self.history), self.history_pos + step))
        value = self.history[self.history_pos] if self.history_pos < len(self.history) else ""
        self._set_input(value)
        return "break"
