import builtins
import contextlib
import difflib
import gc
import keyword
import os
import queue
import re
import shutil
import sys
import tempfile
import time
import webbrowser

from .backend import Backend, INTERRUPT_GRACE_MS, Job, needs_more, python_executable
from .console import Console
from .constants import APP_NAME, PROJECT_URL, VERSION
from .debugger import StepBar, add_calls, new_call_tree, step_edited_text
from .documents import HelpTab, document_layout
from .editor import EditorTab
from .environments import (
    COURSE_PACKAGES, PACKAGE_RE, PYTEST_MISSING, PythonEnv, launcher_has, managed_venv_dir,
    package_check_command, pip_command, select_environment, share_launcher_packages,
    venv_create_command,
)
from .explorer import FileTree
from .math_view import math_family
from .helper import _Tracer
from .i18n import LANGUAGES, _, _n, current_language, detect_language, set_language
from .shortcuts import SHORTCUTS, bind_shortcut, key_sequence, main_key, with_keys
from .language import (
    INDENT_WIDTH, expand_leading_tabs, explain_exception, format_duration,
)
from .storage import (
    CWD_IS_LOCKED, RECOVERY_BEAT_S, _recovery_file, copy_json, default_folder, drop_recovery,
    folder_label, format_moment, is_inside, list_versions, load_config, move_history, moved_path,
    nearest_folder, pending_recoveries, read_version, remove_record, save_config, touch_recovery,
    update_recent, write_recovery,
)
from .testing import (
    describe_failure, is_test_file, pytest_command, pytest_report_env, read_pytest_report,
    summarize_pytest,
)
from .ui import (
    COLORS, COURSE_FOLDER, EDITOR_MIN_WIDTH, EXPLORER_MIN_WIDTH, EXPLORER_SHARE,
    choose_first_language, GC_INTERVAL_S, MAX_OPEN_BYTES,
    SIDE_WIDTH, TEXT_EXTENSIONS, THEME, Tooltip, _dialog_window, _run_dialog, ask_choice,
    ask_directory, ask_string, bind_caps_lock, dialog_button_pack, dialogs, grey_icon, load_icon, menu_label,
    monospace_family, set_palette, set_title_bar_dark, show_dialog, themed_menu, tk, tkfont,
    ttk, valid_name,
)
from .worksheet_pane import WorksheetPane
from .worksheet_view import FichasTab
from .worksheets import (
    ANSWERS_FILE, ficha_files, fichas_cache_dir, fichas_source, fichas_zip_url,
    worksheet_folders,
)


# -- aplicação --------------------------------------------------------------

# Os painéis com zoom próprio. "text" são as fichas e a ajuda. Os desenhos das variáveis
# (ZoomCanvas) têm o seu. Em pontos acima e abaixo do tamanho normal.
ZOOM_PANELS = ("editor", "console", "text", "explorer", "variables")
ZOOM_MIN, ZOOM_MAX = -4, 20


class App:
    def __init__(self, root, folder=None):
        self.root = root
        self.config = load_config()
        self._config_base = copy_json(self.config)
        self.backend = Backend()
        # Objetos Tk (fontes, imagens) só podem ser libertados na thread
        # principal: se o recolector de ciclos corresse numa thread de leitura,
        # o __del__ ficaria à espera do Tcl e a leitura do processo auxiliar
        # parava. A recolha de ciclos passa a ser feita em _poll().
        self._gc_was_enabled = gc.isenabled()
        gc.disable()
        self._next_gc = time.monotonic() + GC_INTERVAL_S
        self.state = "starting"       # starting | idle | busy
        self._stop_id = None
        self.waiting_input = False
        self.typeahead = []
        self.job = None              # pytest, pip ou venv a correr (Job)
        self.keep_history = self.config.get("history", True) is not False
        self.autocomplete = self.config.get("autocomplete", True) is not False
        self._completion_id = 0
        self._completion_show = None
        self._idle_callbacks = []
        self.env = PythonEnv("base", python_executable())
        self.job_kind = None
        self.job_output = []
        self.job_on_done = None
        self.exec_id = 0
        self.quick_deaths = 0
        self.expected_restart = False
        self.tabs = {}
        self.python_version = sys.version.split()[0]

        self.ui_scale = max(1.0, root.winfo_fpixels("1i") / 96)
        family = monospace_family(root)
        try:
            size = max(8, min(32, int(self.config.get("font_size", 12))))
        except (TypeError, ValueError):      # configuração mudada à mão
            size = 12
        self.font = tkfont.Font(root, family=family, size=size)
        self.bold_font = tkfont.Font(root, family=family, size=size, weight="bold")
        saved = self.config.get("zoom")
        # Quantos pontos cada painel está acima ou abaixo da letra normal.
        self.zooms = {panel: max(ZOOM_MIN, min(ZOOM_MAX, value)) if isinstance(value, int) else 0
                      for panel in ZOOM_PANELS
                      for value in [saved.get(panel) if isinstance(saved, dict) else 0]}
        self.zooms["editor"] = size - 12


        self.restart_requested = False
        language = self.config.get("language") or os.environ.get("TPY_LANG")
        set_language(language if language in LANGUAGES else detect_language())
        self.theme_mode = "dark" if self.config.get("theme") == "dark" else "light"
        set_palette(self.theme_mode)
        self._setup_fonts()
        self._load_icons()
        self._setup_style()
        self._build_ui()
        self._bind_shortcuts()

        first_run = folder is None and "folder" not in self.config
        self.folders = []
        if folder is None:
            self._restore_folders()
        else:
            self.set_folder(os.path.abspath(folder), restart=False)
        if folder is None:
            self._reopen_files()
        geometry = self._saved_geometry()
        if not geometry:
            # Tamanho inicial adaptado ao ecrã e à escala (ex.: portáteis a 150 %).
            width = min(int(root.winfo_screenwidth() * 0.9), int(1200 * self.ui_scale))
            height = min(int(root.winfo_screenheight() * 0.85), int(780 * self.ui_scale))
            geometry = f"{width}x{height}"
        root.geometry(geometry)
        if self.theme_mode == "dark":
            set_title_bar_dark(root, True)
        root.protocol("WM_DELETE_WINDOW", self.request_quit)
        self._app_focused = True
        root.bind("<FocusIn>", self._on_focus_in)
        root.bind("<FocusOut>", self._on_focus_out)
        self.start_shell()
        self._poll_id = self.root.after(20, self._poll)
        self.root.after(RECOVERY_BEAT_S * 1000, self._renew_recoveries)
        if first_run:
            self.root.after(400, self.offer_course_folder)
        else:
            self.root.after(300, self.offer_recovery)

    def _saved_geometry(self):
        """O tamanho e o sítio da última vez, se ainda se virem: a janela pode ter
        ficado num ecrã que já não está ligado. None se não servirem."""
        match = re.fullmatch(r"(\d+)x(\d+)(?:\+(-?\d+)\+(-?\d+))?",
                             str(self.config.get("geometry") or ""))
        if not match:
            return None
        root = self.root
        # A área de todos os ecrãs (no Windows, pode começar antes do zero).
        left, top = root.winfo_vrootx(), root.winfo_vrooty()
        right, bottom = left + root.winfo_vrootwidth(), top + root.winfo_vrootheight()
        width, height = min(int(match[1]), right - left), min(int(match[2]), bottom - top)
        if min(width, height) < 200:
            return None
        if match[3] is None:
            return f"{width}x{height}"
        x, y = int(match[3]), int(match[4])
        if min(x + width, right) - max(x, left) < 100 or not top - 40 <= y <= bottom - 60:
            return f"{width}x{height}"          # o sistema escolhe o sítio
        return f"{width}x{height}+{x}+{y}"

    def _renew_recoveries(self):
        for tab in self.tabs.values():
            if tab.has_recovery:
                touch_recovery(tab.path)
        self.root.after(RECOVERY_BEAT_S * 1000, self._renew_recoveries)

    # -- construção ------------------------------------------------------

    def _setup_fonts(self):
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                     "TkTooltipFont"):
            try:
                font = tkfont.nametofont(name)
            except tk.TclError:
                continue
            if 0 < font.actual("size") < 10:
                font.configure(size=10)
        base = tkfont.nametofont("TkDefaultFont")
        self.ui_bold = base.copy()
        self.ui_bold.configure(weight="bold")
        self.header_font = base.copy()
        self.header_font.configure(size=max(8, base.actual("size") - 1), weight="bold")
        self.title_font = base.copy()
        self.title_font.configure(size=24, weight="bold")
        self.subtitle_font = base.copy()
        self.subtitle_font.configure(size=base.actual("size") + 1)
        self.h2_font = base.copy()
        self.h2_font.configure(size=base.actual("size") + 3, weight="bold")
        self.console_font = self.font.copy()
        self.console_bold = self.bold_font.copy()
        self.console_banner = self.ui_bold.copy()
        self.explorer_font = base.copy()
        self.explorer_bold = self.ui_bold.copy()
        self.small_mono = tkfont.Font(self.root, family=self.font.actual("family"),
                                      size=max(9, base.actual("size")))
        self.vars_font = self.small_mono.copy()
        # As fontes de cada painel e o tamanho normal delas.
        self.panel_fonts = {
            "editor": ((self.font, 12), (self.bold_font, 12)),
            "console": ((self.console_font, 12), (self.console_bold, 12),
                        (self.console_banner, base.actual("size"))),
            "explorer": ((self.explorer_font, base.actual("size")),
                         (self.explorer_bold, base.actual("size"))),
            "variables": ((self.vars_font, self.small_mono.actual("size")),)}
        # Fontes das fichas e da ajuda, que têm o mesmo zoom.
        # O texto para ler é maior do que o da interface (12 pt ≈ 16 px no ecrã).
        body = max(12, base.actual("size") + 2)
        self.help_base = {"body": body, "h1": body + 9, "h2": body + 4, "h3": body + 1,
                          "mono": body - 1}
        self.help_base.update(bold=body, italic=body, mono_bold=body - 1,
                              small=max(8, body - 2), math=body + 1, math_italic=body + 1,
                              math_small=max(7, round((body + 1) * 0.72)),
                              math_small_italic=max(7, round((body + 1) * 0.72)))
        mono = self.font.actual("family")
        self.help_fonts = {
            "body": base.copy(), "h1": base.copy(), "h2": base.copy(), "h3": base.copy(),
            "bold": base.copy(), "italic": base.copy(),
            "mono": tkfont.Font(self.root, family=mono),
            "mono_bold": tkfont.Font(self.root, family=mono, weight="bold"),
            "small": base.copy()}
        serif = math_family(self.root)
        for name in ("math", "math_italic", "math_small", "math_small_italic"):
            self.help_fonts[name] = tkfont.Font(
                self.root, family=serif, slant="italic" if name.endswith("italic") else "roman")
        for name in ("h1", "h2", "h3", "bold"):
            self.help_fonts[name].configure(weight="bold")
        # Letra minúscula das linhas que só servem de espaço (tamanho fixo).
        self.gap_font = tkfont.Font(self.root, family=base.actual("family"), size=-1)
        self.documents = []          # textos com document_text (refeitos no zoom)
        self.help_fonts["italic"].configure(slant="italic")
        self.panel_fonts["text"] = tuple(
            (font, self.help_base[name]) for name, font in self.help_fonts.items())
        for panel in ZOOM_PANELS:
            self._size_fonts(panel)
        # Cada widget começa com a letra por omissão do Tk, mesmo quando recebe
        # outra logo a seguir. Sem ninguém a usá-la, o Tk procurava-a de novo
        # entre todas as letras instaladas para cada campo, célula e botão das
        # fichas. Este texto, que nunca aparece, mantém-nas carregadas.
        self._default_fonts = tk.Text(self.root)
        for name in ("TkDefaultFont", "TkTextFont", "TkFixedFont"):
            self._default_fonts.tag_configure(name, font=name)

    def _load_icons(self):
        px = max(16, round(16 * self.ui_scale))
        names = ("run_white", "stop", "restart", "open", "new", "save", "help",
                 "dot_idle", "dot_busy", "dot_input", "dot_dead", "clear", "test",
                 "package", "book", "step", "layout_below", "layout_side", "zoom_in",
                 "zoom_out", "count")
        self.icons = {name: load_icon(self.root, name, px) for name in names}
        self.icons["stop_off"] = grey_icon(self.icons["stop"], THEME["border"])
        self.icons["tab_py"] = load_icon(self.root, "pyfile", px)
        self.icons["tab_file"] = load_icon(self.root, "file", px)
        self.icons["tab_help"] = load_icon(self.root, "help", px)
        self.icons["tab_book"] = load_icon(self.root, "book", px)
        self.icons["close"] = load_icon(self.root, "close", px)
        self.icons["close_active"] = load_icon(self.root, "close_active", px)
        self.icons["folder"] = load_icon(self.root, "folder", px)
        self.icons["rename"] = load_icon(self.root, "rename", px)
        self.icons["globe"] = load_icon(self.root, "globe", px)
        self.icons["about"] = load_icon(self.root, "about", px)
        self.icon_px = px
        # O botão mostra o tema atual (como o das línguas): sol = claro, lua = escuro.
        self.icons["theme"] = load_icon(self.root,
                                        "moon" if self.theme_mode == "dark" else "sun", px)
        self.app_icons = [load_icon(self.root, "app", 64), load_icon(self.root, "app", 32)]
        try:
            self.root.iconphoto(True, *self.app_icons)
        except tk.TclError:
            pass

    def switch_theme(self, ask=None):
        """Troca entre o tema claro e o escuro: guarda e recarrega a janela."""
        new = "light" if self.theme_mode == "dark" else "dark"
        ask = ask or (lambda: dialogs.askyesno(
            _("Theme"),
            (_("Switch to the light theme?") if new == "light"
             else _("Switch to the dark theme?"))
            + "\n\n" + _("The window will reload. Open files stay open, but the "
                          "variables in the console are lost."),
            parent=self.root, yes=_("Switch"), no=_("Cancel")))
        if ask():
            self._reload(theme=new)

    def _reload(self, **settings):
        """Guarda as definições e recarrega a janela (ver main())."""
        self.config.update(settings)
        self.restart_requested = True
        self.quit()      # pergunta pelos ficheiros por guardar; pode ser cancelado

    def choose_language(self):
        """Menu com as línguas disponíveis, debaixo do botão."""
        menu = themed_menu(self.root)
        for code, name in LANGUAGES.items():
            mark = "✓ " if code == current_language() else "   "
            menu.add_command(label=menu_label(mark + name),
                             command=lambda c=code: self.switch_language(c))
        button = self.language_button
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    def switch_language(self, code, ask=None):
        """Muda a língua da interface: guarda e recarrega a janela."""
        if code == current_language() or code not in LANGUAGES:
            return
        ask = ask or (lambda: dialogs.askyesno(
            _("Language"),
            _("Switch the interface to {language}?").format(language=LANGUAGES[code])
            + "\n\n" + _("The window will reload. Open files stay open, but the "
                          "variables in the console are lost."),
            parent=self.root, yes=_("Switch"), no=_("Cancel")))
        if ask():
            self._reload(language=code)

    def _theme_tip(self):
        return _("Switch to the light theme") if self.theme_mode == "dark" \
            else _("Switch to the dark theme")

    # Ordem pela qual os botões perdem o texto quando falta espaço
    # (primeiro os menos usados).
    COMPACT_ORDER = ("layout", "package", "theme", "save", "help", "new", "open", "count",
                     "step", "stop", "book", "tests", "about")

    def _fit_toolbar(self, event=None):
        """Quando falta espaço (janela estreita ou escala grande), os botões
        perdem o texto um a um, pela ordem de COMPACT_ORDER."""
        if self._toolbar_full_width is None:
            self._toolbar_full_width = self.toolbar.winfo_reqwidth()
            font = tkfont.nametofont("TkDefaultFont")
            self._toolbar_savings = {b: font.measure(str(b.cget("text")))
                                     for b in self._tool_buttons}
        available = self.toolbar.winfo_width()
        needed = self._toolbar_full_width
        by_key = {b.tpy_key: b for b in self._tool_buttons}
        compact = set()
        for key in self.COMPACT_ORDER:
            if needed <= available:
                break
            button = by_key.get(key)
            if button is not None:
                compact.add(button)
                needed -= self._toolbar_savings[button]
        self._toolbar_compact = bool(compact)
        for b in self._tool_buttons:
            wanted = "image" if b in compact else "left"
            if str(b.cget("compound")) != wanted:
                b.configure(compound=wanted)

    def _setup_style(self):
        T = THEME
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        self.root.configure(background=T["window"])
        flat = dict(lightcolor=T["window"], darkcolor=T["window"])
        style.configure(".", background=T["window"], foreground=T["text"],
                        bordercolor=T["border"], troughcolor=T["panel"],
                        focuscolor=T["accent"], selectbackground=T["accent_soft"],
                        selectforeground=T["text"], insertcolor=T["text"], **flat)
        style.configure("TFrame", background=T["window"])
        style.configure("Panel.TFrame", background=T["panel"])
        style.configure("Toolbar.TFrame", background=T["panel"])
        style.configure("Status.TFrame", background=T["panel_alt"])
        style.configure("Status.TLabel", background=T["panel_alt"], foreground=T["muted"],
                        padding=(4, 3))
        style.configure("Pane.TLabel", background=T["panel"], foreground=T["muted"],
                        font=self.header_font, padding=(12, 8, 12, 4))
        style.configure("Hint.TLabel", background=T["panel"], foreground=T["muted"])
        style.configure("TLabel", background=T["window"])

        def button_style(name, bg, fg, hover, pressed, font=None, padding=(10, 6)):
            options = dict(background=bg, foreground=fg, bordercolor=bg,
                           lightcolor=bg, darkcolor=bg, focuscolor=bg,
                           focusthickness=0, relief="flat", padding=padding, width=0)
            if font is not None:
                options["font"] = font
            style.configure(name, **options)
            states = [("pressed", pressed), ("active", hover)]
            style.map(name, background=states, lightcolor=states, darkcolor=states,
                      bordercolor=states, focuscolor=states,
                      foreground=[("disabled", T["muted"])])

        button_style("Tool.TButton", T["panel"], T["text"], T["hover"], T["pressed"])
        button_style("Small.TButton", T["panel"], T["text"], T["hover"], T["pressed"],
                     padding=(8, 3))
        button_style("SmallOn.TButton", T["accent_soft"], T["accent"], T["accent_soft"],
                     T["pressed"], padding=(8, 3))
        button_style("Run.TButton", T["run"], "white", T["run_hover"], T["run_pressed"],
                     font=self.ui_bold, padding=(14, 6))
        button_style("Link.TButton", T["panel"], T["accent"], T["hover"], T["pressed"],
                     padding=(10, 5))
        button_style("Danger.TButton", "#dc2626", "white", "#b91c1c", "#991b1b",
                     font=self.ui_bold, padding=(14, 6))
        style.configure("TButton", padding=(10, 4))

        style.configure("Files.Treeview", background=T["panel"], fieldbackground=T["panel"],
                        foreground=T["text"], borderwidth=0, relief="flat",
                        lightcolor=T["panel"], darkcolor=T["panel"], bordercolor=T["panel"])
        style.map("Files.Treeview", background=[("selected", T["accent_soft"])],
                  foreground=[("selected", T["text"])])
        style.layout("Files.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure("Vars.Treeview", background=T["panel"], fieldbackground=T["panel"],
                        foreground=T["text"], borderwidth=0, relief="flat",
                        lightcolor=T["panel"], darkcolor=T["panel"], bordercolor=T["panel"],
                        font=self.vars_font, rowheight=self._vars_row_height())
        style.map("Vars.Treeview", background=[("selected", T["hover"])],
                  foreground=[("selected", T["text"])])
        style.configure("Vars.Treeview.Heading", background=T["panel_alt"], foreground=T["muted"],
                        relief="flat", borderwidth=0, lightcolor=T["panel_alt"],
                        darkcolor=T["panel_alt"], bordercolor=T["border"], font=self.header_font,
                        padding=(6, 3))
        style.map("Vars.Treeview.Heading", background=[("active", T["hover"])])

        for orient, sticky in (("Vertical", "ns"), ("Horizontal", "ew")):
            name = f"{orient}.TScrollbar"
            style.layout(name, [(f"{orient}.Scrollbar.trough", {"sticky": sticky, "children": [
                (f"{orient}.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
            style.configure(name, background=T["thumb"], troughcolor=T["panel"],
                            bordercolor=T["panel"], lightcolor=T["thumb"],
                            darkcolor=T["thumb"], gripcount=0,
                            arrowsize=max(10, int(10 * self.ui_scale)))
            hover = [("active", T["thumb_hover"])]
            style.map(name, background=hover, lightcolor=hover, darkcolor=hover)

        style.configure("TPanedwindow", background=T["window"])
        style.configure("Sash", sashthickness=max(5, int(5 * self.ui_scale)),
                        gripcount=0, background=T["window"], **flat)

        style.configure("Editor.TNotebook", background=T["window"], borderwidth=0,
                        tabmargins=(0, 0, 0, 0), **flat)
        style.configure("Editor.TNotebook.Tab", background=T["window"],
                        foreground=T["muted"], padding=(10, 6), borderwidth=0,
                        bordercolor=T["window"], **flat)
        style.map("Editor.TNotebook.Tab",
                  background=[("selected", T["panel"]), ("active", T["hover"])],
                  foreground=[("selected", T["text"])],
                  lightcolor=[("selected", T["panel"])],
                  darkcolor=[("selected", T["panel"])],
                  bordercolor=[("selected", T["panel"])],
                  expand=[("selected", (0, 0, 0, 0))])
        if getattr(self, "closable_tabs", None) is not None:
            return  # o elemento e o layout dos separadores só se criam uma vez
        try:
            style.element_create("tab_close", "image", self.icons["close"],
                                 ("active", self.icons["close_active"]),
                                 border=6, sticky="")
            style.layout("Editor.TNotebook", style.layout("TNotebook"))
            style.layout("Editor.TNotebook.Tab", [
                ("Notebook.tab", {"sticky": "nswe", "children": [
                    ("Notebook.padding", {"side": "top", "sticky": "nswe", "children": [
                        ("Notebook.label", {"side": "left", "sticky": ""}),
                        ("tab_close", {"side": "left", "sticky": ""}),
                    ]})]})])
            self.closable_tabs = True
        except tk.TclError:
            self.closable_tabs = False

    def _build_ui(self):
        root = self.root
        T = THEME
        def border(master, **kw):
            return tk.Frame(master, background=T["border"], **kw)

        # Variáveis ao lado da consola ou à direita da janela (toggle_layout).
        self.variables_side = bool(self.config.get("variables_side", False))
        saved = self.config.get("side_width")
        self.side_width = saved if isinstance(saved, int) and saved >= 120 \
            else int(SIDE_WIDTH * self.ui_scale)
        self._side_pending = False
        toolbar = ttk.Frame(root, style="Toolbar.TFrame", padding=(8, 6))
        toolbar.pack(side="top", fill="x")
        border(root, height=1).pack(side="top", fill="x")

        self.toolbar = toolbar
        self._tool_buttons = []      # (botão, texto): perdem o texto se faltar espaço

        def button(text, command, icon, tip, style="Tool.TButton", side="left",
                   compactable=True, key=None):
            b = ttk.Button(toolbar, text=text, command=command, style=style,
                           image=self.icons[icon], compound="left")
            b.tpy_key = key or icon
            b.pack(side=side, padx=2)
            Tooltip(b, tip)
            if compactable:
                self._tool_buttons.append(b)
            return b

        button(" " + _("Worksheets"), self.show_fichas, "book",
               _("The course worksheets"))
        self.open_button = button(" " + _("Open folder"), self.choose_folder, "open",
                                  with_keys(_("Open folder"), "open"))
        button(" " + _("New file"), self.new_file, "new",
               with_keys(_("New file"), "new"))
        button(" " + _("Save"), self.save_current, "save",
               with_keys(_("Save"), "save"))
        border(toolbar, width=1).pack(side="left", fill="y", padx=10, pady=4)
        # A ordem do trabalho: preparar, executar e testar, investigar.
        self.run_button = button(" " + _("Run") + "  " + main_key("run"), self.run_current,
                                 "run_white",
                                 with_keys(_("Save and run the open file"), "run"),
                                 style="Run.TButton", compactable=False)
        self.stop_button = button(" " + _("Stop"), self.stop_running, "stop",
                                  with_keys(_("Stop the program"), "stop") + "\n"
                                  + with_keys(_("In the console"), "interrupt"))
        self.stop_button.configure(image=(self.icons["stop"], "disabled",
                                          self.icons["stop_off"]))
        self.stop_button.state(["disabled"])
        self.tests_button = button(
            " " + _("Tests") + "  " + main_key("tests"), self.run_tests, "test",
            with_keys(_("Run the tests with pytest: the open test file or the tests "
                        "in its folder"), "tests"), key="tests")
        border(toolbar, width=1).pack(side="left", fill="y", padx=10, pady=4)
        self.step_button = button(" " + _("Step by step"), self.step_current, "step",
                                  with_keys(_("Run the open file one line at a time, watching "
                                              "the variables"), "step") + "\n"
                                  + with_keys(_("Start at the first line"), "step_first"))
        button(" " + _("Count"), self.count_current, "count",
               _("Run the open file and show, next to each line, how many times it ran"),
               key="count")
        # À direita, o que se escolhe uma vez. «Reiniciar» e «Limpar» estão por cima
        # da consola, onde atuam.
        self.about_button = button(" " + _("About"), self.show_about, "about",
                                   _("Version, and the tpy page on GitHub"), side="right")
        button(" " + _("Help"), self.show_help, "help", with_keys(_("Help"), "help"), side="right")
        self.theme_button = button(" " + (_("Dark") if self.theme_mode == "dark"
                                          else _("Light")), self.switch_theme, "theme",
                                   lambda: self._theme_tip(), side="right")
        self.language_button = button(" " + current_language().upper(), self.choose_language,
                                      "globe", _("Language"), side="right",
                                      compactable=False)
        self.layout_button = button(" " + _("Layout"), self.toggle_layout,
                                    "layout_side" if self.variables_side else "layout_below",
                                    lambda: self._layout_tip(), side="right", key="layout")
        button(" " + _("Install package"), self.install_package, "package",
               _("Install a package (for example, numpy) with pip"), side="right")
        self._toolbar_compact = False
        self._toolbar_full_width = None
        toolbar.bind("<Configure>", self._fit_toolbar)

        status = ttk.Frame(root, style="Status.TFrame", padding=(8, 1))
        status.pack(side="bottom", fill="x")
        border(root, height=1).pack(side="bottom", fill="x")
        self.status_dot = ttk.Label(status, style="Status.TLabel",
                                    image=self.icons["dot_busy"])
        self.status_dot.pack(side="left")
        self.status_left = ttk.Label(status, text="", style="Status.TLabel")
        self.status_left.pack(side="left")
        self.status_python = ttk.Label(status, text="", style="Status.TLabel")
        self.status_python.pack(side="right")
        self.status_python.configure(cursor="hand2", takefocus=True)
        for event in ("<Button-1>", "<Return>", "<space>"):
            self.status_python.bind(event, lambda e: self.python_tools())
        bind_shortcut(self.root, "packages", lambda e: self.python_tools())
        Tooltip(self.status_python, lambda: self.env.python + "\n"
                + with_keys(_("Check packages"), "packages"))
        self.status_right = ttk.Label(status, text="", style="Status.TLabel")
        self.status_right.pack(side="right", padx=12)

        main = ttk.Panedwindow(root, orient="horizontal")
        main.pack(fill="both", expand=True)
        self.file_tree = FileTree(main, self)
        # Peso 0: o explorador mantém a largura quando a janela muda de tamanho.
        main.add(self.file_tree, weight=0)
        # Código e consola, e (na disposição lateral) as variáveis à direita.
        self.worksheet_pane = WorksheetPane(main, self)
        main.add(self.worksheet_pane, weight=1)
        work = ttk.Panedwindow(self.worksheet_pane, orient="horizontal")
        self.worksheet_pane.add(work, weight=1)
        self.work_pane = work
        work.bind("<Configure>", self._on_work_configure, add=True)
        work.bind("<ButtonRelease-1>", self._on_side_sash_release, add=True)
        right = ttk.Panedwindow(work, orient="vertical")
        work.add(right, weight=1)

        editor_area = ttk.Frame(right, style="Panel.TFrame")
        self.editor_area = editor_area
        style = "Editor.TNotebook" if self.closable_tabs else "TNotebook"
        self.notebook = ttk.Notebook(editor_area, style=style)
        self.notebook.pack(fill="both", expand=True)
        self.step_bar = StepBar(editor_area, self)
        self.step_program = None      # passo a passo: o ficheiro em execução
        self.steps = []               # as paragens recebidas (para Recuar)
        self.call_tree = new_call_tree()
        self.step_index = -1
        self.steps_dropped = 0
        self.step_waiting = False
        self.step_mode = None
        self.step_files = set()       # os ficheiros por onde o programa passou
        self.step_edited = False      # o aluno mudou um deles?
        self.welcome = self._build_welcome(editor_area)
        self.help_tab = None
        self.fichas_tab = None
        self.last_editor = None
        self._fichas_zoom_id = None
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._on_tab_changed())
        self.notebook.bind("<ButtonPress-1>", self._on_tab_press, add=True)
        self.notebook.bind("<ButtonRelease-1>", self._on_tab_release, add=True)
        self.notebook.bind("<B1-Motion>", self._on_tab_drag, add=True)
        self.notebook.bind("<Button-2>", self._on_tab_middle, add=True)
        self.tab_menu = themed_menu(root)
        self.tab_menu.add_command(label=menu_label(_("Previous versions…")),
                                  command=self.show_versions,
                                  image=self.icons["restart"], compound="left")
        self.tab_menu.add_separator()
        self.tab_menu.add_command(label=menu_label(_("Move left")),
                                  accelerator=main_key("tab_left"),
                                  command=lambda: self.move_current_tab(-1))
        self._move_left_entry = self.tab_menu.index("end")
        self.tab_menu.add_command(label=menu_label(_("Move right")),
                                  accelerator=main_key("tab_right"),
                                  command=lambda: self.move_current_tab(1))
        self.tab_menu.add_separator()
        self.tab_menu.add_command(label=menu_label(_("Close")), accelerator=main_key("close"),
                                  command=self.close_current,
                                  image=self.icons["close"], compound="left")
        self.tab_menu.add_command(label=menu_label(_("Open files")), accelerator=main_key("find_open"),
                                  command=self.find_open_file)
        self.notebook.bind("<Button-3>", self._on_tab_menu, add=True)
        right.add(editor_area, weight=3)

        self.console = Console(right, self)
        right.add(self.console, weight=2)
        if self.variables_side and self.config.get("variables_panel", True):
            self.console.show_variables()
        self.right_pane = right
        self.main_pane = main
        self._sash_done = False
        saved = self.config.get("chosen_explorer_width")
        # A largura escolhida ao arrastar; None: acompanha a janela.
        self.explorer_width = saved if isinstance(saved, int) and saved >= 120 else None
        self._explorer_applied = 0
        self.explorer_narrow = False  # F8: só até fechar o tpy
        main.bind("<Configure>", self._on_main_configure, add=True)
        main.bind("<B1-Motion>", self._on_sash_drag, add=True)
        main.bind("<ButtonRelease-1>", self._on_sash_release, add=True)
        self._update_welcome()

    def _build_welcome(self, master):
        """Painel mostrado quando não há ficheiros abertos."""
        def themed(widget, **options):
            widget.configure(**{k: THEME[v] for k, v in options.items()})
            return widget

        outer = themed(tk.Frame(master), background="panel")
        frame = themed(tk.Frame(outer), background="panel")
        frame.place(relx=0.5, rely=0.47, anchor="center")
        themed(tk.Label(frame, image=self.app_icons[0]), background="panel").pack()
        themed(tk.Label(frame, text=APP_NAME, font=self.title_font),
               foreground="text", background="panel").pack(pady=(6, 0))
        themed(tk.Label(frame, text=_("A Python editor for learners"),
                        font=self.subtitle_font),
               foreground="muted", background="panel").pack(pady=(0, 16))
        themed(tk.Label(frame, justify="center",
                        text=_("Double-click a file in the explorer to open it, create a "
                               "new one,\nor type Python directly in the console after >>>")),
               foreground="muted", background="panel").pack()
        keys = themed(tk.Frame(frame), background="panel")
        keys.pack(pady=14)
        shortcuts = ((main_key("run"), _("Run")), (main_key("tests"), _("Tests")),
                     (main_key("save"), _("Save")),
                     (main_key("new"), _("New file")),
                     (main_key("clear"), _("Clear the console")), (main_key("help"), _("Help")))
        for i, (key, what) in enumerate(shortcuts):
            row, col = i % 3, (i // 3) * 2
            themed(tk.Label(keys, text=key, font=self.small_mono, padx=8, pady=1),
                   background="kbd", foreground="text").grid(
                       row=row, column=col, sticky="e", padx=(24 if col else 0, 8), pady=2)
            themed(tk.Label(keys, text=what), background="panel", foreground="text").grid(
                row=row, column=col + 1, sticky="w", pady=2)
        buttons = themed(tk.Frame(frame), background="panel")
        buttons.pack()
        ttk.Button(buttons, text=" " + _("New file"), image=self.icons["new"],
                   compound="left", style="Link.TButton",
                   command=self.new_file).pack(side="left", padx=4)
        ttk.Button(buttons, text=" " + _("Worksheets"), image=self.icons["book"],
                   compound="left", style="Link.TButton",
                   command=self.show_fichas).pack(side="left", padx=4)
        ttk.Button(buttons, text=" " + _("Help"), image=self.icons["help"], compound="left",
                   style="Link.TButton", command=self.show_help).pack(side="left", padx=4)
        ttk.Button(buttons, text=" " + _("About"), image=self.icons["about"], compound="left",
                   style="Link.TButton", command=self.show_about).pack(side="left", padx=4)
        return outer

    def _update_welcome(self):
        if self.notebook.tabs():
            self.welcome.place_forget()
        else:
            self.welcome.place(x=0, y=0, relwidth=1, relheight=1)

    def show_versions(self, tab=None):
        """Versões anteriores do ficheiro aberto: ver e restaurar."""
        tab = tab or self.current_tab()
        if tab is None:
            return
        versions = list_versions(tab.path)
        if not versions:
            dialogs.showinfo(_("Previous versions…").rstrip("…"),
                             _("No previous versions of this file yet."), parent=self.root)
            return
        T = THEME
        scale = self.ui_scale
        win = tk.Toplevel(self.root, background=T["panel"])
        win.title(_("Previous versions of {name}").format(name=os.path.basename(tab.path)))
        win.transient(self.root)
        win.geometry(f"{int(920 * scale)}x{int(540 * scale)}")
        footer = tk.Frame(win, background=T["panel_alt"])
        footer.pack(side="bottom", fill="x")
        tk.Frame(win, height=1, background=T["border"]).pack(side="bottom", fill="x",
                                                             pady=(10, 0))
        tk.Label(win, text=_("Lines that differ from the current text are highlighted."),
                 background=T["panel"], foreground=T["muted"], anchor="w").pack(
                     fill="x", padx=14, pady=(12, 6))
        body = tk.Frame(win, background=T["panel"])
        body.pack(fill="both", expand=True, padx=14)
        listbox = tk.Listbox(body, width=30, activestyle="none", exportselection=False,
                             background=T["panel_alt"], foreground=T["text"],
                             selectbackground=T["accent_soft"], selectforeground=T["text"],
                             relief="flat", highlightthickness=1,
                             highlightbackground=T["border"], highlightcolor=T["border"])
        listbox.pack(side="left", fill="y")
        preview = tk.Text(body, wrap="none", font=self.font, background=COLORS["bg"],
                          foreground=COLORS["fg"], relief="flat", highlightthickness=1,
                          highlightbackground=T["border"], highlightcolor=T["border"],
                          padx=8, pady=6)
        scroll = ttk.Scrollbar(body, orient="vertical", command=preview.yview)
        preview.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        preview.pack(side="left", fill="both", expand=True, padx=(10, 0))
        preview.tag_configure("changed", background=COLORS["found"])
        contents = []
        for moment, version_path in versions:
            try:
                text = read_version(version_path)
            except OSError:
                text = ""
            contents.append(text)
            lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            listbox.insert("end", f" {format_moment(moment)}  ·  "
                           + _n("{n} line", "{n} lines", lines))

        def show(event=None):
            selection = listbox.curselection()
            if not selection:
                return
            text = contents[selection[0]]
            preview.configure(state="normal")
            preview.delete("1.0", "end")
            preview.insert("1.0", text)
            current = tab.content().splitlines()
            old = text.splitlines()
            for op, a1, a2, _b1, _b2 in difflib.SequenceMatcher(None, old, current).get_opcodes():
                if op != "equal":
                    for line in range(a1, a2):
                        preview.tag_add("changed", f"{line + 1}.0", f"{line + 2}.0")
            preview.configure(state="disabled")

        def restore():
            selection = listbox.curselection()
            if not selection:
                return
            moment = versions[selection[0]][0]
            with tab._undo_group():
                tab.text.delete("1.0", "end")
                tab.text.insert("1.0", contents[selection[0]])
            tab.refresh_now()
            win.destroy()
            self.set_status(_("Version from {date} restored (Ctrl+Z undoes it).").format(
                date=format_moment(moment)))

        listbox.bind("<<ListboxSelect>>", show)
        buttons = tk.Frame(footer, background=T["panel_alt"])
        buttons.pack(side="right", padx=14, pady=10)
        ttk.Button(buttons, text=_("Close"), style="Tool.TButton",
                   command=win.destroy).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=_("Restore this version"), style="Run.TButton",
                   command=restore).pack(side="left", padx=(8, 0))
        win.bind("<Escape>", lambda e: win.destroy())
        listbox.selection_set(0)
        show()
        listbox.focus_set()
        self.versions_window = win
        return win

    def show_about(self):
        """Janela «Sobre»: versão, descrição e página do projeto."""
        T = THEME
        dialog, body, footer = _dialog_window(self.root, _("About") + " " + APP_NAME)
        tk.Label(body, image=self.app_icons[0], background=T["panel"]).grid(
            row=0, column=0, rowspan=6, sticky="n", padx=(0, 18))

        def line(row, text, pady=0, **options):
            label = tk.Label(body, text=text, justify="left", background=T["panel"],
                             foreground=options.pop("fg", T["text"]), **options)
            label.grid(row=row, column=1, sticky="w", pady=pady)
            return label

        line(0, APP_NAME, font=self.h2_font)
        line(1, _("Version {version}").format(version=VERSION), fg=T["muted"])
        line(2, _("A Python editor for learners"), pady=8)
        link_font = tkfont.nametofont("TkDefaultFont").copy()
        link_font.configure(underline=True)
        dialog._link_font = link_font
        line(3, _("tpy on GitHub: the code, new versions and where to report problems"))
        link = line(4, PROJECT_URL.replace("https://", ""), fg=T["accent"],
                    font=link_font, cursor="hand2")
        link.bind("<Button-1>", lambda e: webbrowser.open(PROJECT_URL))
        Tooltip(link, _("Open in the browser"))
        line(5, f"Python {self.python_version}  ·  {self.env.label()}", fg=T["muted"],
             pady=(8, 0))
        close = ttk.Button(footer, text=_("Close"), style="Run.TButton", command=dialog.destroy)
        dialog_button_pack(close, self.ui_scale)
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        dialog.bind("<Return>", lambda e: dialog.destroy())
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        _run_dialog(self.root, dialog, close)

    def show_help(self):
        if self.help_tab is None:
            self.help_tab = HelpTab(self.notebook, self)
            self.notebook.add(self.help_tab, text=" " + _("Help") + " ", image=self.icons["tab_help"],
                              compound="left")
            self._update_welcome()
        self.notebook.select(self.help_tab)

    def show_fichas(self):
        if self.current_tab() is not None:
            self.last_editor = self.current_tab()
        if self.fichas_tab is None:
            self.fichas_tab = FichasTab(self.worksheet_pane, self)
        self.worksheet_pane.arrange()
        if not self.worksheet_pane.split:
            self.notebook.select(self.fichas_tab)
        self.fichas_tab.text.focus_set()

    def _initial_sash(self, event=None):
        """Posições iniciais das divisórias, quando a janela já tem tamanho."""
        if self._sash_done or self.right_pane.winfo_height() < 100:
            return
        self._sash_done = True
        self._apply_explorer_width()
        try:
            ratio = 0.47 if self.right_pane.winfo_height() < 530 * self.ui_scale else 0.57
            self.right_pane.sashpos(0, int(self.right_pane.winfo_height() * ratio))
        except tk.TclError:
            pass

    def _explorer_limits(self):
        """Largura mínima do explorador e máxima permitida pela janela."""
        minimum = int(EXPLORER_MIN_WIDTH * self.ui_scale)
        maximum = self.main_pane.winfo_width() - int(EDITOR_MIN_WIDTH * self.ui_scale)
        if len(self.work_pane.panes()) > 1:
            maximum -= self.side_width
        return minimum, max(minimum, maximum)

    def _apply_explorer_width(self):
        """Repõe a largura escolhida, dentro do que a janela permite.

        A largura escolhida (explorer_width) não muda quando a janela encolhe:
        se for preciso encolher o explorador, volta ao tamanho escolhido quando
        a janela voltar a alargar.
        """
        minimum, maximum = self._explorer_limits()
        part, high = EXPLORER_SHARE
        automatic = min(self.main_pane.winfo_width() * part, high * self.ui_scale)
        wanted = minimum if self.explorer_narrow else self.explorer_width or int(automatic)
        width = self._explorer_applied = max(minimum, min(wanted, maximum))
        try:
            if self.main_pane.sashpos(0) != width:
                self.main_pane.sashpos(0, width)
        except tk.TclError:
            pass

    def _on_main_configure(self, event=None):
        if not self._sash_done:
            self._initial_sash()
        else:
            self._apply_explorer_width()

    def _on_sash_drag(self, event=None):
        # Depois de o ttk mover a divisória: nunca abaixo do mínimo.
        self.root.after_idle(self._clamp_sash)

    def _clamp_sash(self):
        if not self._sash_done:
            return
        minimum, maximum = self._explorer_limits()
        try:
            position = self.main_pane.sashpos(0)
            if position < minimum or position > maximum:
                self.main_pane.sashpos(0, max(minimum, min(position, maximum)))
        except tk.TclError:
            pass

    def _on_sash_release(self, event=None):
        """O utilizador arrastou a divisória: esta passa a ser a largura escolhida."""
        if not self._sash_done:
            return
        self._clamp_sash()
        try:
            width = int(self.main_pane.sashpos(0))
            if abs(width - self._explorer_applied) > 2:      # um clique não é uma escolha
                self.explorer_width = width
                self.explorer_narrow = False
        except tk.TclError:
            pass

    def classroom_layout(self):
        """Aumentar o espaço para o código e a chamada em curso."""
        if self.variables_side:
            self.toggle_layout()
        self.console.show_variables()
        self.console.variables.set_view("boxes")
        self.explorer_narrow = True
        self._apply_explorer_width()
        self.right_pane.sashpos(0, int(self.right_pane.winfo_height() * 0.45))
        self.console.split.sashpos(0, self.console.split.winfo_width() // 2)

    def toggle_layout(self):
        """Passa as variáveis para a direita da janela (com a altura toda) ou
        de volta para o lado da consola."""
        console = self.console
        shown = console.variables_shown()
        console.show_variables(False)
        self.variables_side = not self.variables_side
        self.config["variables_side"] = self.variables_side
        # Escolher a disposição lateral é querer ver as variáveis.
        show = shown or self.variables_side
        console.show_variables(show)
        self.config["variables_panel"] = show
        self.layout_button.configure(
            image=self.icons["layout_side" if self.variables_side else "layout_below"])

    def _layout_tip(self):
        return _("Show the variables next to the console") if self.variables_side \
            else _("Show the variables on the right, at full height")

    def _side_limits(self):
        """Largura mínima das variáveis ao lado e máxima permitida pela janela."""
        minimum = int(EXPLORER_MIN_WIDTH * self.ui_scale)
        maximum = self.work_pane.winfo_width() - int(EDITOR_MIN_WIDTH * self.ui_scale)
        return minimum, max(minimum, maximum)

    def apply_side_width(self):
        """Repõe a largura escolhida para as variáveis ao lado, dentro do que a
        janela permite (se ainda não tem tamanho, fica para quando tiver).

        Como no explorador, a largura escolhida (side_width) não muda quando a
        janela encolhe: volta a ela quando a janela voltar a alargar.
        """
        if len(self.work_pane.panes()) < 2:
            return
        width = self.work_pane.winfo_width()
        if width < 300:
            self._side_pending = True
            return
        self._side_pending = False
        minimum, maximum = self._side_limits()
        side = max(minimum, min(self.side_width, maximum))
        try:
            self.work_pane.sashpos(0, width - side)
        except tk.TclError:
            pass

    def _on_side_sash_release(self, event=None):
        """O utilizador arrastou a divisória: esta passa a ser a largura escolhida."""
        if len(self.work_pane.panes()) < 2 or self._side_pending:
            return
        try:
            self.side_width = int(self.work_pane.winfo_width() - self.work_pane.sashpos(0))
        except tk.TclError:
            pass

    def _on_work_configure(self, event=None):
        self.apply_side_width()

    def _bind_shortcuts(self):
        r = self.root
        # Em Linux/macOS, o Text do Tk tem atalhos do Emacs que colidem.
        for sequence in ("<Control-o>", "<Control-n>", "<Control-w>", "<Control-t>"):
            r.unbind_class("Text", sequence)
        for widget_class in ("Entry", "TEntry"):
            r.unbind_class(widget_class, "<Control-t>")   # trocar letras (Emacs)
        # As teclas estão em SHORTCUTS (shortcuts.py), com as alternativas.
        def bind(action, command):
            bind_shortcut(r, action, lambda e: command() or "break")
        bind("run", self.run_current)
        bind("tests", self.run_tests)
        for sequence, command in (("<Control-R>", self.run_current),
                                  ("<Control-T>", self.run_tests)):
            r.bind(sequence, lambda e, command=command: command() or "break")
        bind("stop", self.stop_running)
        for sequence in ("<Alt-r>", "<Alt-R>"):
            r.bind(sequence, lambda e: self.step_key("continue"))
        bind("step_first", lambda: self.run_current(step=True, first_line=True))
        for action, key in (("next", "right"), ("back", "back"), ("out", "out")):
            bind_shortcut(r, action, lambda e, key=key: self.step_key(key))
        bind("help", self.show_help)
        bind("side", self.worksheet_pane.toggle)
        bind("classroom", self.classroom_layout)
        bind("clear", self.console.clear)
        bind("save", self.save_current)
        bind("new", self.new_file)
        r.unbind_class("Text", "<Control-p>")
        bind("find_open", self.find_open_file)
        bind("open", self.choose_folder)
        bind("close", self.close_current)
        # Mover o separador (como no Firefox e no VS Code). Também na classe Text,
        # senão o Text estendia a seleção uma página (Shift+PgUp) antes.
        for action, delta in (("tab_left", -1), ("tab_right", 1)):
            def move(event, delta=delta):
                self.move_current_tab(delta)
                return "break"
            bind_shortcut(r, action, move)
            r.bind_class("Text", key_sequence(SHORTCUTS[action][0]), move)
        bind("quit", self.request_quit)
        r.bind("<Control-Q>", lambda e: self.request_quit() or "break")
        bind("goto", lambda: self.current_tab() and self.current_tab().go_to_line())
        bind_shortcut(r, "zoom_in", lambda e: self.zoom(+1))
        r.bind("<Control-plus>", lambda e: self.zoom(+1))
        r.bind("<Control-KP_Add>", lambda e: self.zoom(+1))
        bind_shortcut(r, "zoom_out", lambda e: self.zoom(-1))
        r.bind("<Control-KP_Subtract>", lambda e: self.zoom(-1))
        bind_shortcut(r, "zoom_reset", lambda e: self.zoom(0))
        # Com a roda, só o painel debaixo do rato. Sem a linha da classe, o Tk também
        # deslocava o texto.
        # O número do botão não serve para decidir: o Tk 9 dá outros números.
        for sequence, step in (("<Control-MouseWheel>", 0), ("<Control-Button-4>", 1),
                               ("<Control-Button-5>", -1)):
            for widget_class in ("Text", "Treeview", "Listbox"):
                r.bind_class(widget_class, sequence, lambda e: None)
            r.bind(sequence, lambda e, step=step: self.zoom(
                step or (1 if e.delta > 0 else -1), self.zoom_panel(e.widget)))
        bind_caps_lock(r)

    # -- pasta e ficheiros -----------------------------------------------

    def set_folder(self, path, restart=True, show=None, replace=False):
        """Passa a trabalhar em ``path`` (a consola começa lá) e mostra-a no explorador.

        Se ``path`` já está dentro de uma pasta aberta, só a revela; senão abre
        ``show`` (por omissão, ``path``) ao lado das outras. ``replace`` fecha as
        outras pastas.
        """
        self.folder = path
        self.config["recent_folders"] = update_recent(self.config.get("recent_folders"), path)
        if replace:
            self.folders = []
        if not any(is_inside(path, root) for root in self.folders):
            new = os.path.abspath(show or path)
            # Uma pasta que contém outras já abertas fica no lugar delas.
            self.folders = [root for root in self.folders if not is_inside(root, new)]
            self.folders.append(new)
        self.file_tree.set_roots(self.folders)
        if path not in self.folders:
            self.file_tree.reveal(path)
        self._set_work_folder(path, restart)

    def _set_work_folder(self, path, restart=True):
        self.folder = path
        self.root.title(f"{os.path.basename(path) or path} — {APP_NAME}" if self.folders
                        else APP_NAME)
        self.env = select_environment(path)
        if self.env.problem:
            self.console.separator(self.env.problem, kind="info")
        self.update_position()
        if restart and self.state != "busy":
            self.start_shell()

    def close_folder(self, root):
        """Fecha uma pasta no explorador (e os ficheiros dela que estão abertos)."""
        for path, tab in list(self.tabs.items()):
            if is_inside(path, root):
                self.notebook.select(tab)
                if not self.close_tab(tab):
                    return False
        self.folders = [p for p in self.folders if p != root]
        self.file_tree.set_roots(self.folders)
        if is_inside(self.folder, root):
            # A consola fica onde está até ao próximo Executar ou Reiniciar.
            others = self.folders[-1:] or [default_folder()]
            self._set_work_folder(others[0], restart=False)
        self.config.update(folder=self.folder, folders=self.folders)
        self.save_settings()
        return True

    def _restore_folders(self):
        """As pastas abertas da última vez (ou a pasta Documentos)."""
        saved = self.config.get("folders")
        active = self.config.get("folder")
        if not isinstance(saved, list):
            saved = [active] if isinstance(active, str) else []
        roots = [os.path.abspath(p) for p in saved if isinstance(p, str) and os.path.isdir(p)]
        if not roots and not isinstance(self.config.get("folders"), list):
            roots = [default_folder()]
        if not isinstance(active, str) or not os.path.isdir(active) or \
                not any(is_inside(active, root) for root in roots):
            active = roots[-1] if roots else default_folder()
        for root in roots:
            if not any(is_inside(root, other) for other in self.folders):
                self.folders.append(root)
        self.file_tree.set_roots(self.folders)
        if active not in self.folders:
            self.file_tree.reveal(active)
        self._set_work_folder(os.path.abspath(active), restart=False)

    def display_path(self, path):
        """Nome curto para a consola: relativo à pasta aberta onde fica."""
        root = self.file_tree.root_of(path)
        if root is None:
            return os.path.basename(path) or path
        return os.path.relpath(path, os.path.dirname(root))

    def _reopen_files(self):
        """Reabre os separadores que estavam abertos da última vez."""
        files = self.config.get("open_files")
        if not isinstance(files, list):
            return
        for path in files:
            if isinstance(path, str) and os.path.isfile(path):
                self.open_file(path)
        active = self.config.get("active_file")
        if isinstance(active, str) and active in self.tabs:
            self.notebook.select(self.tabs[active])

    def offer_recovery(self, ask=None):
        """Depois de o tpy terminar sem fechar a janela (falha de energia,
        computador desligado): reabrir as alterações que não foram guardadas."""
        found = pending_recoveries(with_records=True)
        if not found:
            return
        names = "\n".join("\u2022 " + os.path.basename(path) for path, _text, _record in found[:10])
        ask = ask or (lambda: show_dialog(
            self.root, _("Recover files"),
            _n("tpy was not closed properly. There are unsaved changes in {n} file:",
               "tpy was not closed properly. There are unsaved changes in {n} files:",
               len(found)) + "\n\n" + names,
            detail=_("Recover opens the files with those changes, still unsaved. "
                     "Discard deletes them for good."),
            icon="question",
            buttons=((_("Discard"), False, "Tool.TButton"), (_("Recover"), True, "Run.TButton")),
            default=1, cancel=None))
        answer = ask()
        if answer is None:
            return           # fica para a próxima vez
        for path, text, record in found:
            if not answer:
                remove_record(record)
                continue
            if path in self.tabs and self.tabs[path].dirty:
                # Outra recuperação do mesmo ficheiro já está aberta.
                stem, ext = os.path.splitext(path)
                try:
                    with tempfile.NamedTemporaryFile(dir=os.path.dirname(path),
                            prefix=os.path.basename(stem) + "-", suffix=ext, delete=False) as copy:
                        path = copy.name
                except OSError:
                    continue
            if not os.path.exists(path):
                try:
                    with open(path, "w", encoding="utf-8"):
                        pass
                except OSError:
                    continue
            self.open_file(path)
            tab = self.tabs.get(path)
            if tab is None:
                continue
            with tab._undo_group():
                tab.text.delete("1.0", "end-1c")
                tab.text.insert("1.0", text)
            tab.refresh_now()
            tab._write_recovery()
            if tab.has_recovery and record != _recovery_file(path):
                remove_record(record)

    def offer_course_folder(self, ask=None, prepare=True, browse=None):
        """Primeira utilização: escolher a pasta do curso (propõe Documentos\\Python).

        Se a pasta já existe, abre-a sem perguntar. A escolha fica guardada,
        para a pergunta não se repetir; as fichas são criadas dentro dela.
        """
        documents = default_folder()
        course = self.course_folder() or os.path.join(documents, COURSE_FOLDER)
        if not os.path.isdir(course):
            ask = ask or (lambda title, message: show_dialog(
                self.root, title, message,
                detail=_("The folder will be created at {path}").format(path=course)
                + "\n\n" + _("You can change it later in \"Worksheets\" → \"Change…\"."),
                icon="question",
                buttons=((_("Not now"), False, "Tool.TButton"),
                         (_("Choose another folder…"), "choose", "Tool.TButton"),
                         (_("Create folder"), True, "Run.TButton")),
                default=2, cancel=False))
            answer = ask(
                _("Work folder"),
                _("Create the folder \"{name}\" in your Documents to keep your course "
                  "programs?").format(name=COURSE_FOLDER))
            if answer == "choose":
                course = self.choose_course_folder(force=True, browse=browse)
            elif answer:
                try:
                    os.makedirs(course, exist_ok=True)
                except OSError as exc:
                    dialogs.showerror(_("Work folder"),
                                      _("The folder could not be created:\n{error}").format(error=exc),
                                         parent=self.root)
                    course = None
            else:
                course = None
        if course:
            self.set_course_folder(course)
        target = course or documents
        if os.path.abspath(target) != self.folder or self.folders != [self.folder]:
            # Primeira utilização: a pasta do curso fica no lugar dos Documentos.
            self.set_folder(os.path.abspath(target), replace=True)
        self.config.update(folder=self.folder, folders=self.folders)
        self.save_settings()
        if self.env.kind == "base" and prepare and not launcher_has("pytest"):
            # Primeira utilização: o ambiente do tpy, já com o pytest.
            self._when_idle(self._prepare_environment)

    def course_folder(self):
        """A pasta do curso escolhida pelo aluno (as fichas ficam em subpastas).

        None se ainda não foi escolhida, se já não existe ou se está dentro da
        pasta das fichas (o «Começar» copiaria as fichas para dentro delas mesmas)."""
        path = self.config.get("course_folder")
        if not isinstance(path, str) or not os.path.isdir(path) or self.inside_fichas(path):
            return None
        return path

    def inside_fichas(self, path):
        """``path`` fica dentro da pasta de onde vêm as fichas (local ou descarregada)."""
        source = fichas_source(self.config)
        folders = [fichas_cache_dir()]
        if source and fichas_zip_url(source) is None:
            folders.append(os.path.abspath(os.path.expanduser(source)))
        return any(is_inside(path, folder) for folder in folders)

    def set_course_folder(self, path):
        self.config["course_folder"] = os.path.abspath(path)
        self.save_settings()

    def choose_course_folder(self, force=False, ask=None, browse=None):
        """Pergunta qual é a pasta do curso; devolve-a (None se cancelar)."""
        if not force:
            ask = ask or (lambda: show_dialog(
                self.root, _("Course folder"),
                _("Choose the folder where you keep your course work."),
                detail=_("Each worksheet gets its own folder inside it, for example "
                         "{example}.").format(example=os.path.join("semana04", "a")),
                icon="question",
                buttons=((_("Cancel"), False, "Tool.TButton"),
                         (_("Choose folder…"), True, "Run.TButton")),
                default=1, cancel=False))
            if not ask():
                return None
        browse = browse or (lambda: ask_directory(
            self.root, _("Choose the course folder"),
            initialdir=self.course_folder() or default_folder()))
        while True:
            path = browse()
            if not path:
                return None
            if not self.inside_fichas(path):
                break
            self.warn_course_inside_fichas(path)
        self.set_course_folder(path)
        return self.course_folder()

    def warn_course_inside_fichas(self, path):
        dialogs.showerror(
            _("Course folder"),
            _("The course folder cannot be inside the worksheets folder.") + "\n\n"
            + _("{path} is inside the folder the worksheets come from. Choose a folder of "
                "your own, for example {example}: \"Start\" copies each worksheet into "
                "it.").format(path=path, example=os.path.join(default_folder(), COURSE_FOLDER)),
            parent=self.root)

    def choose_folder(self, anchor=None):
        """Abrir pasta: menu com as pastas recentes (se houver) e «Escolher
        outra pasta…», debaixo de ``anchor`` (o botão «Abrir pasta») ou do rato."""
        recent = [path for path in self.config.get("recent_folders", [])
                  if os.path.isdir(path) and path not in self.folders]
        if not recent:
            self.browse_folder()
            return
        menu = self.folder_menu = themed_menu(self.root)
        for path in recent:
            menu.add_command(label=menu_label(folder_label(path)),
                             command=lambda p=path: self.set_folder(p))
        menu.add_separator()
        menu.add_command(label=menu_label(_("Choose another folder…")),
                         command=self.browse_folder)
        if anchor == "pointer":
            menu.tk_popup(*self.root.winfo_pointerxy())
            return
        b = anchor or self.open_button
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def browse_folder(self):
        path = ask_directory(self.root, _("Choose the folder to open"), initialdir=self.folder)
        if path:
            self.set_folder(os.path.abspath(path))

    def new_file(self):
        folder = self.file_tree.target_folder() or self.folder
        name = ask_string(self.root, _("New file"),
                          self.display_path(folder) + "\n" + _("Name of the new file:"),
                          _("program.py"))
        if not name:
            return
        if "." not in name:
            name += ".py"
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"), _("\"{name}\" is not a valid name.").format(name=name),
                                 parent=self.root)
            return
        path = os.path.join(folder, name)
        if self.file_tree.root_of(folder) is None:
            self.set_folder(folder, restart=False)
        if os.path.exists(path):
            dialogs.showerror(_("New file"),
                              _("\"{name}\" already exists in this folder.").format(name=name),
                                 parent=self.root)
            return
        try:
            with open(path, "w", encoding="utf-8"):
                pass
        except OSError as exc:
            dialogs.showerror(_("New file"), str(exc), parent=self.root)
            return
        self.file_tree.refresh()
        self.file_tree.reveal(path)
        self.open_file(path)

    def open_file(self, path, line=None, mark_error=False):
        path = os.path.abspath(path)
        tab = self.tabs.get(path)
        if tab is None:
            ext = os.path.splitext(path)[1].lower()
            try:
                size = os.path.getsize(path)
                with open(path, "rb") as f:
                    head = f.read(4096)
            except OSError as exc:
                dialogs.showerror(_("Open"), str(exc), parent=self.root)
                return None
            if size > MAX_OPEN_BYTES or (b"\0" in head and ext not in TEXT_EXTENSIONS):
                dialogs.showinfo(
                    _("Open"), _("\"{name}\" does not look like a text file and cannot "
                                 "be opened in the editor.").format(name=os.path.basename(path)),
                    parent=self.root)
                return None
            try:
                tab = EditorTab(self.notebook, self, path)
            except OSError as exc:
                dialogs.showerror(_("Open"), str(exc), parent=self.root)
                return None
            self.tabs[path] = tab
            icon = self.icons["tab_py" if tab.is_python else "tab_file"]
            self.notebook.add(tab, text=self._tab_title(tab), image=icon,
                              compound="left")
            self._update_welcome()
            if tab.converted_from:
                self.set_status(_("{name} was not in UTF-8; it will be saved as UTF-8.")
                                .format(name=os.path.basename(path)))
            if tab.tabs_converted:
                self.set_status(_("Tabs were converted to spaces (2 per tab). Save the file "
                                  "to keep the change."))
        self.notebook.select(tab)
        if line is not None:
            tab.goto_line(line, mark_error=mark_error)
        else:
            tab.text.focus_set()
        return tab

    def current_tab(self):
        try:
            widget = self.notebook.nametowidget(self.notebook.select())
        except (KeyError, tk.TclError):
            return None
        return widget if isinstance(widget, EditorTab) else None

    def _tab_title(self, tab):
        name = os.path.basename(tab.path)
        return f" {name}{'  ●' if tab.dirty else ''} "

    def update_tab_title(self, tab):
        try:
            self.notebook.tab(tab, text=self._tab_title(tab))
        except tk.TclError:
            pass

    def _on_tab_changed(self):
        self.update_position()
        tab = self.current_tab()
        if tab:
            self.last_editor = tab
            tab.reload_if_changed()
            if tab.syntax_error:
                self.set_status(tab.syntax_error[1])

    def _on_tab_press(self, event):
        # Arrastar um separador muda a sua posição (ver _on_tab_drag).
        try:
            self._dragged_tab = self.notebook.tabs()[self.notebook.index(f"@{event.x},{event.y}")]
            self._drag_x = event.x
        except (tk.TclError, IndexError):
            self._dragged_tab = None
        if not self.closable_tabs:
            return None
        if "close" in self.notebook.identify(event.x, event.y):
            self._dragged_tab = None
            try:
                index = self.notebook.index(f"@{event.x},{event.y}")
            except tk.TclError:
                return None
            self.notebook.state(["pressed"])
            self._pressed_tab = index
            return "break"
        return None

    def _on_tab_drag(self, event):
        tab = getattr(self, "_dragged_tab", None)
        if tab is None or event.x == self._drag_x:
            return
        try:
            target = self.notebook.index(f"@{event.x},{event.y}")
            current = self.notebook.index(tab)
        except tk.TclError:
            return
        # Só na direção do movimento: com separadores de larguras diferentes,
        # depois de trocar, o rato pode ficar por cima do vizinho e trocá-los
        # outra vez.
        if (target > current) == (event.x > self._drag_x) and target != current:
            self.notebook.insert(target, tab)
        self._drag_x = event.x

    def move_current_tab(self, delta):
        """Muda o separador atual de posição (delta -1: para a esquerda)."""
        tab = self.notebook.select()
        if not tab:
            return
        target = self.notebook.index(tab) + delta
        if 0 <= target < self.notebook.index("end"):
            self.notebook.insert(target, tab)

    def _on_tab_release(self, event):
        self._dragged_tab = None
        index = getattr(self, "_pressed_tab", None)
        self._pressed_tab = None
        if index is None:
            return None
        self.notebook.state(["!pressed"])
        if "close" in self.notebook.identify(event.x, event.y):
            try:
                if self.notebook.index(f"@{event.x},{event.y}") == index:
                    self.close_tab(self.notebook.nametowidget(self.notebook.tabs()[index]))
            except (tk.TclError, IndexError):
                pass
        return None

    def _on_tab_middle(self, event):
        try:
            index = self.notebook.index(f"@{event.x},{event.y}")
            self.close_tab(self.notebook.nametowidget(self.notebook.tabs()[index]))
        except (tk.TclError, IndexError):
            pass

    def find_open_file(self):
        if not self.tabs:
            return
        dialog, body, buttons = _dialog_window(self.root, _("Open files"))
        query = tk.StringVar(dialog)
        field = ttk.Entry(body, textvariable=query)
        field.pack(fill="x", pady=(0, 8))
        choices = tk.Listbox(body, width=74, height=10, exportselection=False,
                             font=self.small_mono, background=THEME["panel"], foreground=THEME["text"])
        choices.pack(fill="both", expand=True)
        matches = []

        def search(*args):
            choices.delete(0, "end")
            matches.clear()
            for path, tab in self.tabs.items():
                label = self.display_path(path)
                if query.get().casefold() in label.casefold():
                    matches.append(path)
                    choices.insert("end", ("● " if tab.dirty else "  ") + label)
            if matches:
                choices.selection_set(0)

        def activate(event=None):
            selection = choices.curselection()
            if selection:
                path = matches[selection[0]]
                dialog.destroy()
                self.open_file(path)

        def move(event):
            if matches:
                old = (choices.curselection() or (0,))[0]
                pos = (old + (1 if event.keysym == "Down" else -1)) % len(matches)
                choices.selection_clear(0, "end")
                choices.selection_set(pos)
                choices.see(pos)
            return "break"

        query.trace_add("write", search)
        search()
        for key in ("<Up>", "<Down>"):
            field.bind(key, move)
        choices.bind("<Double-1>", activate)
        dialog.bind("<Return>", activate)
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        for label, fn in ((_("Cancel"), dialog.destroy), (_("Open"), activate)):
            dialog_button_pack(ttk.Button(buttons, text=label, command=fn), self.ui_scale)
        _run_dialog(self.root, dialog, field)

    def _on_tab_menu(self, event):
        try:
            index = self.notebook.index(f"@{event.x},{event.y}")
        except tk.TclError:
            return
        self.notebook.select(index)
        self.notebook.focus_set()
        last = self.notebook.index("end") - 1
        self.tab_menu.entryconfigure(self._move_left_entry,
                                     state="normal" if index > 0 else "disabled")
        self.tab_menu.entryconfigure(self._move_left_entry + 1,
                                     state="normal" if index < last else "disabled")
        self.tab_menu.tk_popup(event.x_root, event.y_root)

    def close_current(self):
        if self.worksheet_pane.active():
            self.close_tab(self.fichas_tab)
            return
        tab = self.current_tab()
        if tab:
            self.close_tab(tab)

    def close_tab(self, tab, ask=True):
        if isinstance(tab, (HelpTab, FichasTab)):
            if isinstance(tab, FichasTab) and not tab.leave_answers():
                return False
            if tab is self.fichas_tab and self.worksheet_pane.split:
                self.worksheet_pane.forget(tab)
            else:
                self.notebook.forget(tab)
            tab.destroy()
            if tab is self.help_tab:
                self.help_tab = None
            else:
                self.fichas_tab = None
            self._update_welcome()
            return True
        if ask and not self._confirm_close(tab):
            return False
        if tab.is_python:
            self.remember_breakpoints(tab)
        self.notebook.forget(tab)
        self.tabs.pop(tab.path, None)
        if self.last_editor is tab:
            self.last_editor = None
        tab.discard_recovery()
        tab.destroy()
        self._update_welcome()
        return True

    def _confirm_close(self, tab):
        """Pergunta o que fazer às alterações por guardar; False se cancelar."""
        tab.refresh_now()
        if not tab.dirty:
            return True
        answer = dialogs.askyesnocancel(
            _("Save changes"),
            _("Save the changes to \"{name}\"?").format(name=os.path.basename(tab.path)),
            parent=self.root)
        return answer is not None and (not answer or self._save_tab(tab))

    def _save_tab(self, tab):
        try:
            tab.save()
            return True
        except OSError as exc:
            dialogs.showerror(_("Save"), _("\"{name}\" could not be saved:\n{error}").format(
                name=os.path.basename(tab.path), error=exc),
                                 parent=self.root)
            return False

    def save_current(self):
        tab = self.current_tab()
        if self.worksheet_pane.active():
            if self.fichas_tab.save_answers():
                self.set_status(_("Saved: {name}").format(name=ANSWERS_FILE))
            return
        if tab and self._save_tab(tab):
            if tab.kept_disk_version:
                self.set_status(_("{name} had changed outside tpy; that version is in "
                                  "\"Previous versions…\".").format(name=os.path.basename(tab.path)))
            else:
                self.set_status(_("Saved: {name}").format(name=os.path.basename(tab.path)))

    def save_settings(self):
        """Grava a configuração. Outra janela do tpy pode tê-la gravado
        entretanto: o que esta janela não mudou fica com o valor do disco (senão
        a última a fechar apagava as pastas ou os pontos de paragem da outra)."""
        missing = object()
        for key, value in load_config().items():
            if self.config.get(key, missing) == self._config_base.get(key, missing):
                self.config[key] = value
        save_config(self.config)
        self._config_base = copy_json(self.config)

    def save_all(self):
        for tab in list(self.tabs.values()):
            tab.refresh_now()
            if tab.dirty and not self._save_tab(tab):
                return False
        return True

    @contextlib.contextmanager
    def folder_released(self, path):
        """Fecha a consola enquanto se muda o nome de ``path`` ou se apaga: o Windows
        não deixa mexer na pasta de trabalho de um processo."""
        cwd = self.backend.cwd
        release = (CWD_IS_LOCKED and self.state != "busy" and self.job is None
                   and cwd and is_inside(cwd, path))
        if release:
            self.backend.kill()
        try:
            yield
        finally:
            if release and self.backend.proc is None:
                self.console.separator(_("Interpreter restarted"))
                self.start_shell(cwd=self.backend.cwd)

    def paths_renamed(self, old, new):
        saved = self.config.get("breakpoints", {})
        for path in list(saved):
            if path == old or path.startswith(old + os.sep):
                saved[new + path[len(old):]] = saved.pop(path)
        for path, tab in list(self.tabs.items()):
            if path == old or path.startswith(old + os.sep):
                updated = new + path[len(old):]
                del self.tabs[path]
                tab.path = updated
                if tab.has_recovery:
                    try:
                        write_recovery(updated, tab.content())
                        drop_recovery(path)
                    except OSError:
                        pass
                self.tabs[updated] = tab
                self.update_tab_title(tab)
                if updated.lower().endswith((".py", ".pyw")) != tab.is_python:
                    self._reopen_as_new_type(tab)
        move_history(old, new)
        self._move_folders(old, new)

    def _move_folders(self, old, new):
        """As pastas guardadas na configuração acompanham a mudança de nome."""
        course = self.config.get("course_folder")
        if isinstance(course, str):
            self.config["course_folder"] = moved_path(course, old, new)
        tests = self.config.get("worksheet_tests")
        if isinstance(tests, dict):
            self.config["worksheet_tests"] = {moved_path(path, old, new): stamps
                                              for path, stamps in tests.items()}
        if self.backend.cwd:
            self.backend.cwd = moved_path(self.backend.cwd, old, new)
        if is_inside(self.folder, old):
            self._set_work_folder(moved_path(self.folder, old, new), restart=False)
        self.save_settings()
        ficha = self.fichas_tab
        if ficha is not None and ficha.answers is not None:
            ficha.answers.path = moved_path(ficha.answers.path, old, new)
        if ficha is not None and course != self.config.get("course_folder"):
            ficha.redraw()

    def _reopen_as_new_type(self, tab):
        """prog.txt passou a prog.py (ou o contrário): as cores, a margem e o
        Executar dependem do tipo. Abrir outra vez, com o que estava por guardar."""
        place, selected = self.notebook.index(tab), self.notebook.select()
        del self.tabs[tab.path]
        new = self.open_file(tab.path)
        if new is None:
            self.tabs[tab.path] = tab
            return
        if tab.dirty:
            text = tab.content()
            with new._undo_group():
                new.text.delete("1.0", "end-1c")
                new.text.insert("1.0", expand_leading_tabs(text) if new.is_python else text)
            new.refresh_now()
        new._write_recovery()
        self.notebook.forget(tab)
        tab.destroy()
        self.notebook.insert(place, new)
        self.notebook.select(new if selected == str(tab) else selected)

    def paths_deleted(self, removed):
        for path, tab in list(self.tabs.items()):
            if path == removed or path.startswith(removed + os.sep):
                self.close_tab(tab, ask=False)
        saved = self.config.get("breakpoints", {})
        for path in list(saved):
            if path == removed or path.startswith(removed + os.sep):
                del saved[path]
        if is_inside(self.folder, removed):
            # A consola estava na pasta apagada: passa para a de cima.
            self._set_work_folder(nearest_folder(self.folder))

    def zoom_panel(self, widget):
        """O painel do zoom a que ``widget`` pertence."""
        path = str(widget)
        for panel, owner in (("explorer", self.file_tree), ("console", self.console),
                             ("variables", self.console.variables), ("text", self.fichas_tab),
                             ("text", self.help_tab)):
            if owner is not None and (path == str(owner) or path.startswith(str(owner) + ".")):
                return panel
        return "editor"

    def zoom(self, step, panel=None):
        """Aumenta ou diminui a letra de um painel, ou de todos. ``step`` 0: a normal."""
        for name in ZOOM_PANELS if panel is None else (panel,):
            if name == "variables":
                self.console.variables.zoom_drawing(step)
                if panel and self.console.variables.view != "table":
                    continue
            value = max(ZOOM_MIN, min(ZOOM_MAX, self.zooms[name] + step)) if step else 0
            if value != self.zooms[name]:
                self.zooms[name] = value
                self._size_fonts(name)
                self._panel_zoomed(name)
        return "break"

    def _size_fonts(self, panel):
        for font, normal in self.panel_fonts[panel]:
            font.configure(size=max(7, normal + self.zooms[panel]))

    def _vars_row_height(self):
        return self.vars_font.metrics("linespace") + int(6 * self.ui_scale)

    def _panel_zoomed(self, panel):
        """O que não acompanha sozinho o tamanho da letra."""
        if panel == "editor":
            for tab in self.tabs.values():
                tab.update_tabs()
        elif panel == "explorer":
            self.file_tree.font_changed()
        elif panel == "variables":
            ttk.Style(self.root).configure("Vars.Treeview", rowheight=self._vars_row_height())
        elif panel == "text":
            self._documents_zoomed()

    def _documents_zoomed(self):
        self.documents = [t for t in self.documents if t.winfo_exists()]
        for text in self.documents:
            document_layout(text, self)
        if self.fichas_tab is not None:
            # As fórmulas e os campos têm tamanhos fixos: desenhar outra vez.
            if self._fichas_zoom_id is not None:
                self.root.after_cancel(self._fichas_zoom_id)
            self._fichas_zoom_id = self.root.after(250, self._fichas_zoomed)

    def _fichas_zoomed(self):
        self._fichas_zoom_id = None
        if self.fichas_tab is not None:
            self.fichas_tab.rerender()

    # -- estado e mensagens ----------------------------------------------

    def set_status(self, text):
        self.status_left.configure(text=text)

    def set_dot(self, name):
        self.status_dot.configure(image=self.icons[name])

    def update_position(self):
        self.status_python.configure(
            text=f"Python {self.python_version}  ·  {self.env.label()}")
        tab = self.current_tab()
        if tab is None:
            self.status_right.configure(text="")
            return
        line, col = tab.text.index("insert").split(".")
        self.status_right.configure(text=_("Line {line}, column {col}").format(
            line=line, col=int(col) + 1))

    STOP_DELAY_MS = 150

    def _refresh_stop(self):
        """«Parar» só fica ativo com um programa a correr. A espera evita que o
        botão pisque com cada instrução escrita na consola."""
        if self._stop_id is not None:
            self.root.after_cancel(self._stop_id)
            self._stop_id = None
        if self.state != "busy":
            self.stop_button.state(["disabled"])
        else:
            self._stop_id = self.root.after(self.STOP_DELAY_MS, self._enable_stop)

    def _enable_stop(self):
        self._stop_id = None
        if self.state == "busy":
            self.stop_button.state(["!disabled"])

    def _set_state(self, state):
        self.state = state
        self._refresh_stop()
        if state == "busy":
            self.set_dot("dot_busy")
            self.set_status(_("Running…  To interrupt: \"Stop\" or Ctrl+C in the console"))
        elif state == "idle":
            self.set_dot("dot_idle")
            self.set_status(_("Ready"))
        else:
            self.set_dot("dot_busy")
            self.set_status(_("Starting Python…"))

    def _on_focus_in(self, event):
        """Ao voltar ao editor, mostrar ficheiros criados ou alterados fora."""
        if self._app_focused:
            return
        self._app_focused = True
        self.file_tree.refresh()
        tab = self.current_tab()
        if tab:
            tab.reload_if_changed()

    def _on_focus_out(self, event):
        def check():
            try:
                focused = self.root.focus_get()
            except (KeyError, tk.TclError):
                focused = True
            if focused is None:
                self._app_focused = False
        self.root.after(50, check)

    # -- processo auxiliar ----------------------------------------------

    def start_shell(self, cwd=None, run_path=None, step=False, count=False, first_line=False):
        self._end_stepping()
        cwd = nearest_folder(cwd or self.folder)
        self.env = select_environment(cwd)
        self.update_position()
        if run_path is not None:
            for tab in self.tabs.values():
                tab.set_counts(None)
            self.call_tree = new_call_tree()
            self.console.variables.show_call_tree(self.call_tree)
        self.console.variables.reset()
        self.waiting_input = False
        self.typeahead = []
        self.console.buffer = []
        self._set_state("starting" if run_path is None else "busy")
        self.exec_id += 1
        try:
            breakpoints = self.program_breakpoints(run_path) if step and not first_line else None
            # A árvore das chamadas: sempre no passo a passo; numa execução, só
            # com a vista «Chamadas» aberta (seguir as chamadas abranda).
            calls = self.console.variables.view == "calls"
            self.backend.start(cwd, run_path=run_path,
                               python=self.env.python, step=step, breakpoints=breakpoints,
                               count=count, calls=calls)
            if step:
                self._begin_stepping(run_path)
                if breakpoints:
                    self.step_mode = "continue"   # corre logo até ao primeiro
        except OSError as exc:
            self.console.write(_("Python could not be started: {error}").format(error=exc) + "\n",
                               "err")
            self._set_state("idle")

    def restart_shell(self, message=None):
        message = message or _("Interpreter restarted")
        if self.job is not None:
            self.set_status(_("Wait for the tests or the installation to finish."))
            return
        self.console.separator(message)
        self.start_shell(cwd=self.active_folder())

    def active_folder(self):
        tab = self.current_tab()
        return os.path.dirname(tab.path) if tab else self.folder

    def run_current(self, step=False, count=False, first_line=False):
        if self.job is not None:
            self.set_status(_("Wait for the tests or the installation to finish."))
            return
        tab = self.current_tab()
        if tab is None:
            dialogs.showinfo(_("Run"), _("First open the .py file you want to run."),
                                parent=self.root)
            return
        if not tab.is_python:
            dialogs.showinfo(_("Run"), _("\"{name}\" is not a Python program (.py).").format(
                name=os.path.basename(tab.path)), parent=self.root)
            return
        if not self.save_all():
            return
        for other in self.tabs.values():
            other.clear_error_mark()
        label = self.display_path(tab.path)
        title = _("Step by step") if step else _("Count") if count else _("Run")
        self.console.separator(title + "  " + label, kind="run")
        self.start_shell(cwd=os.path.dirname(tab.path), run_path=tab.path, step=step,
                         count=count, first_line=first_line)
        if not step:
            self.console.text.focus_set()

    def _on_call_tree(self, message):
        if message.get("console"):
            # Uma instrução da consola: a sua árvore (se chamou alguma função).
            if not message.get("calls"):
                return
            self.call_tree = new_call_tree(console=True)
        step = self.steps_dropped + len(self.steps) + 1 if self.step_program else 0
        add_calls(self.call_tree, message, step)
        self.console.variables.show_call_tree(self.call_tree)

    def count_current(self):
        """Contar: executar e mostrar, na margem, quantas vezes correu cada linha."""
        self.run_current(count=True)

    def _show_counts(self, files):
        busiest = None
        for path, info in files.items():
            tab = self.tabs.get(path)
            if tab is None:
                continue
            counts = dict.fromkeys(info.get("lines", []), 0)
            counts.update({line: n for line, n in info.get("counts", [])})
            tab.set_counts(counts)
            for line, n in counts.items():
                if busiest is None or n > busiest[0]:
                    busiest = (n, line, tab)
        if busiest is None or not busiest[0]:
            return
        n, line, tab = busiest
        where = str(line) if len(files) == 1 else f"{os.path.basename(tab.path)}:{line}"
        self.console.write(_n("Next to each line: how many times it ran. Line {line} ran "
                              "the most: {n} time.",
                              "Next to each line: how many times it ran. Line {line} ran "
                              "the most: {n} times.", n, line=where) + "\n", "hint")

    # -- passo a passo -----------------------------------------------------
    #
    # O processo auxiliar pára antes de cada linha (_Stepper) e envia "paused".
    # Cada paragem fica guardada: «Recuar» e «Avançar» mostram as anteriores
    # sem mexer no programa, que continua parado na última.

    MAX_STEPS = 2000

    def step_current(self):
        self.run_current(step=True)

    def _begin_stepping(self, path):
        self.step_program = os.path.abspath(path)
        self.steps = []
        self.steps_dropped = 0
        self.step_index = -1
        self.step_waiting = True
        self.step_mode = None
        self.step_files = {os.path.normcase(self.step_program)}
        self.step_edited = False
        self.step_bar.pack(side="top", fill="x", before=self.notebook)
        self._refresh_step_bar()
        self.console.show_variables()

    def _end_stepping(self):
        if self.step_program is None:
            return
        self.step_program = None
        self.steps = []
        self.step_index = -1
        self.step_waiting = False
        self.step_mode = None
        self.step_bar.pack_forget()
        for tab in self.tabs.values():
            tab.clear_step()
        self.console.variables.end_step()

    def _on_paused(self, message):
        if self.step_program is None:
            return
        message["via"] = self.step_mode
        self.step_files.update(os.path.normcase(frame["file"]) for frame in message["frames"])
        self.steps.append(message)
        if message.get("tree"):
            add_calls(self.call_tree, message["tree"], self.steps_dropped + len(self.steps))
        if len(self.steps) > self.MAX_STEPS:
            del self.steps[0]
            self.steps_dropped += 1
        self.step_index = len(self.steps) - 1
        self.step_waiting = False
        self._show_step()

    def _refresh_step_bar(self):
        total = self.steps_dropped + len(self.steps)
        frames = self.steps[self.step_index]["frames"] if self.steps else []
        self.step_bar.refresh(self.steps_dropped + self.step_index + 1, total,
                              self.step_index == len(self.steps) - 1, self.step_waiting,
                              in_function=bool(frames and frames[-1]["name"]))

    def _show_step(self):
        step = self.steps[self.step_index]
        previous = self.steps[self.step_index - 1] if self.step_index > 0 else None
        for tab in self.tabs.values():
            tab.clear_step()
        tab = self.tabs.get(step["file"]) or self.open_file(step["file"])
        if tab is not None:
            self.notebook.select(tab)
            done = None
            # Depois de um passo simples, a linha que acabou de correr fica
            # marcada (depois de «Continuar» ou «Até ao fim da função» correram muitas).
            if (previous is not None and step.get("via") in ("into", "over")
                    and previous["file"] == step["file"]):
                done = previous["line"]
            tab.show_step(step["line"], done)
        self.console.variables.show_step(step["frames"],
                                         previous["frames"] if previous else None,
                                         step.get("hidden", 0), step.get("memory"),
                                         previous.get("memory") if previous else None)
        self.console.variables.show_call_tree(
            self.call_tree, self.steps_dropped + self.step_index + 1,
            (step.get("tree") or {}).get("active", ()))
        self._refresh_step_bar()
        number = self.steps_dropped + self.step_index + 1
        total = self.steps_dropped + len(self.steps)
        if self.step_index == len(self.steps) - 1:
            text = _("Step {n}: the marked line runs next.").format(n=number)
            if number == 1 and not self.program_breakpoints(self.step_program):
                text += " " + _("Click a line number to add a breakpoint.")
        else:
            text = _("Reviewing step {n} of {total}: the program is still paused at "
                     "step {total}.").format(n=number, total=total)
        if step.get("returned"):
            name, value = step["returned"]
            text += "  " + _("{name}() returned {value}.").format(name=name, value=value)
        if self.step_edited:
            text += "  " + step_edited_text()
        self.set_status(text)

    def step_file_edited(self, tab):
        """O aluno mudou um ficheiro do programa parado: avisar uma vez."""
        if (self.step_program is not None and not self.step_edited
                and os.path.normcase(tab.path) in self.step_files):
            self.step_edited = True
            self.set_status(step_edited_text())

    def step_command(self, command):
        """Botões da barra: into, out, continue, back, forward."""
        if self.step_program is None or not self.steps:
            return
        if command == "back":
            if self.step_index > 0:
                self.step_index -= 1
                self._show_step()
            return
        if command == "forward":
            if self.step_index < len(self.steps) - 1:
                self.step_index += 1
                self._show_step()
            return
        if self.step_waiting or self.step_index != len(self.steps) - 1:
            return
        breakpoints = self.program_breakpoints(self.step_program)
        self.step_waiting = True
        self.step_mode = command
        self.backend.send(cmd="step", mode=command, breakpoints=breakpoints)
        self._refresh_step_bar()
        self.set_status(_("Running…  To interrupt: \"Stop\" or Ctrl+C in the console"))
        count = len(self.steps) + self.steps_dropped
        # Se a próxima paragem demorar (Continuar, input()), a marca sai do editor.
        self.root.after(300, lambda: self._step_running(count))

    def step_key(self, key):
        """Atalhos: Alt+R começa (ou continua), Alt+→ passo seguinte (ao rever
        passos antigos, avança), Alt+← recua e Alt+↑ vai até ao fim da função."""
        if self.step_program is None:
            if key == "continue":
                self.step_current()
                return "break"
            return None
        if key == "right":
            key = "into" if self.step_index == len(self.steps) - 1 else "forward"
        if key == "out":
            frames = self.steps[self.step_index]["frames"] if self.steps else []
            if not (frames and frames[-1]["name"]):
                return "break"
        self.step_command(key)
        return "break"

    # -- pontos de paragem ---------------------------------------------------
    #
    # Ficam na configuração ({ficheiro: [linhas]}), para voltarem quando o
    # ficheiro abrir. Nos separadores abertos são marcas do Text.

    MAX_BREAKPOINT_FILES = 100

    def saved_breakpoints(self, path):
        lines = self.config.get("breakpoints", {}).get(path, [])
        return [n for n in lines if isinstance(n, int)] if isinstance(lines, list) else []

    def remember_breakpoints(self, tab):
        saved = self.config.get("breakpoints")
        if not isinstance(saved, dict):
            saved = self.config["breakpoints"] = {}
        saved.pop(tab.path, None)
        lines = tab.breakpoint_lines()
        if lines:
            saved[tab.path] = lines
            while len(saved) > self.MAX_BREAKPOINT_FILES:
                del saved[next(iter(saved))]

    def all_breakpoints(self):
        """Os pontos de paragem de todos os ficheiros, abertos ou não."""
        breakpoints = {path: lines for path, lines in self.config.get("breakpoints", {}).items()
                       if path not in self.tabs and isinstance(lines, list)}
        for tab in self.tabs.values():
            if tab.is_python and tab.breakpoint_lines():
                breakpoints[tab.path] = tab.breakpoint_lines()
        return breakpoints

    def program_breakpoints(self, path):
        tracer = _Tracer(os.path.dirname(path))
        return {file: lines for file, lines in self.all_breakpoints().items()
                if lines and tracer.is_user_file(file) and os.path.isfile(file)}

    def has_breakpoints(self):
        return bool(self.all_breakpoints())

    def clear_breakpoints(self):
        for tab in self.tabs.values():
            if tab.is_python:
                tab.set_breakpoints([], remember=False)
        self.config["breakpoints"] = {}

    def _step_running(self, count):
        if self.step_waiting and count == len(self.steps) + self.steps_dropped:
            for tab in self.tabs.values():
                tab.clear_step()

    def frame_label(self, frame):
        if frame["name"]:
            name = frame["name"] + "()"
        elif os.path.normcase(frame["file"]) == os.path.normcase(self.step_program or ""):
            name = _("main program")
        else:
            name = os.path.basename(frame["file"])
        return name + "  ·  " + _("line {line}").format(line=frame["line"])

    def show_call(self, frame):
        """Clique numa chamada em curso: mostrar a linha onde ela está."""
        tab = self.tabs.get(frame["file"]) or self.open_file(frame["file"])
        if tab is not None:
            self.notebook.select(tab)
            tab.text.see(f"{frame['line']}.0")
            tab.text.mark_set("insert", f"{frame['line']}.0")
            tab.mark_current_line()

    def interrupt(self):
        if self.job is not None:
            self.job.kill()
            return
        if self.state == "busy":
            self.backend.send(cmd="interrupt")
            exec_id = self.exec_id
            self.root.after(INTERRUPT_GRACE_MS, lambda: self._force_stop(exec_id))
        elif self.state == "idle":
            self.console.cancel_input()

    def stop_running(self):
        """Shift+F5 em qualquer sítio: sem nada a correr, não faz nada."""
        if self.job is not None or self.state == "busy":
            self.interrupt()

    def _force_stop(self, exec_id):
        if self.state == "busy" and self.exec_id == exec_id:
            cwd = self.backend.cwd
            self.console.write("\n", "out")
            self.console.separator(_("The program did not respond and was terminated"))
            self.start_shell(cwd=cwd)

    def console_line(self, line):
        """Uma linha terminada com Enter na consola."""
        if self.state == "busy":
            # Várias linhas coladas são as respostas a vários input().
            lines = line.split("\n")
            if len(lines) > 1 and not lines[-1]:
                lines.pop()
            self.typeahead.extend(lines)
            if self.waiting_input:
                self.waiting_input = False
                self.backend.send(cmd="input", text=self.typeahead.pop(0))
            return
        if self.state != "idle":
            return
        console = self.console
        if not line.strip():
            line = ""  # só a indentação automática: termina o bloco
        console.buffer.append(line)
        src = "\n".join(console.buffer)
        if not src.strip():
            console.buffer = []
            console.prompt()
            return
        if needs_more(src):
            console.prompt(continuation=True)
            last = console.buffer[-1].split("\n")[-1]
            indent = last[:len(last) - len(last.lstrip(" "))]
            if last.rstrip().endswith(":"):
                indent += " " * INDENT_WIDTH
            console._set_input(indent)
            return
        console.buffer = []
        if not console.history or console.history[-1] != src.rstrip("\n"):
            console.history.append(src.rstrip("\n"))
        self.exec_id += 1
        self._set_state("busy")
        self.backend.send(cmd="exec", src=src,
                          calls=self.console.variables.view == "calls")

    # -- testes (pytest) e pacotes (pip) ----------------------------------

    def python_tools(self):
        """Diagnóstico no Python do ficheiro ativo, sem bloquear a interface."""
        if self.state != "idle" or self.job is not None:
            self.set_status(_("Wait for the program to finish before installing packages."))
            return
        folder = self.active_folder()
        python = select_environment(folder).python
        action = show_dialog(self.root, "Python", python,
                             detail=folder + "\n\n" + ", ".join(COURSE_PACKAGES),
                             buttons=((_("Cancel"), None, "Tool.TButton"),
                                      (_("Copy test command"), "copy", "Tool.TButton"),
                                      (_("Install package"), "install", "Tool.TButton"),
                                      (_("Check packages"), "check", "Run.TButton")))
        if action == "copy":
            import shlex
            command = ("& '" + python.replace("'", "''") + "'" if os.name == "nt"
                       else shlex.quote(python))
            self.root.clipboard_clear()
            self.root.clipboard_append(command + " -m pytest -q")
            self.set_status(_("Copied"))
        elif action == "install":
            self.install_package(folder=folder)
        elif action == "check":
            self._start_job(package_check_command(python), folder, _("Check packages"), "check")

    def test_target(self):
        tab = self.current_tab()
        ficha = self.fichas_tab
        active = self.worksheet_pane.active()
        if tab is not None and not active:
            return os.path.dirname(tab.path), tab.path if is_test_file(tab.path) else None
        if ficha and ficha.current and (active or self.worksheet_pane.split):
            course = self.course_folder()
            base = os.path.join(course, ficha.current) if course else None
            roots = worksheet_folders(ficha_files(ficha.ficha_folder(ficha.current)))
            if not base or any(not os.path.isdir(os.path.join(base, d)) for d in roots):
                self.set_status(_("Start the worksheet first."))
                return None
            choice = roots[0]
            if len(roots) > 1:
                choice = show_dialog(self.root, _("Tests"), _("Which tests do you want to run?"),
                                     buttons=[(_("Cancel"), None, "Tool.TButton")] +
                                     [(d or ficha.current, d, "Tool.TButton") for d in roots],
                                     default=1)
                if choice is None:
                    return None
            return os.path.normpath(os.path.join(base, choice)), None
        return self.file_tree.target_folder() or self.folder, None

    def run_tests(self, scope=None):
        """Testes com o pytest: o ficheiro de testes aberto ou os da pasta."""
        if self.job is not None or self.state != "idle":
            self.set_status(_("Wait for the program to finish before running the tests."))
            return
        scope = scope or self.test_target()
        if not scope:
            return
        folder, target = scope
        self.test_scope = scope
        if not self.save_all():
            return
        for other in self.tabs.values():
            other.clear_error_mark()
        label = self.display_path(target or folder)
        interpreter = select_environment(folder)
        if interpreter.kind == "base" and not launcher_has("pytest"):
            # Primeira vez: preparar o ambiente do tpy (com o pytest) e depois testar.
            self._prepare_environment(then=lambda: self.run_tests(scope), folder=folder)
            return
        report_dir = tempfile.mkdtemp(prefix="tpy-pytest-")
        try:
            env = pytest_report_env(report_dir)
        except OSError:
            env = None
        self._start_job(pytest_command(target, interpreter.python, report=env is not None),
                        folder, _("Tests") + "  " + label, "tests", env=env,
                        report_dir=report_dir)

    def install_package(self, name=None, on_success=None, folder=None):
        if self.job is not None or self.state != "idle":
            self.set_status(_("Wait for the program to finish before installing packages."))
            return
        folder = folder or self.active_folder()
        interpreter = select_environment(folder)
        if name is None:
            destination = (managed_venv_dir() if interpreter.kind == "base" else interpreter.python)
            name = ask_string(self.root, _("Install package"),
                              destination + "\n" + _("Package name (for example, numpy or matplotlib):"), "")
            if not name:
                return
        if not PACKAGE_RE.match(name):
            dialogs.showerror(_("Install package"),
                              _("\"{name}\" is not a valid package name.").format(name=name),
                                 parent=self.root)
            return
        if interpreter.kind == "base":
            # Nunca instalar no Python do sistema: primeiro o ambiente do tpy.
            self._prepare_environment(
                then=lambda: self.install_package(name, on_success, folder), packages=(), folder=folder)
            return
        self._start_job(pip_command(name, interpreter.python), folder,
                        _("Install") + "  " + name, "pip",
                        on_done=lambda code, output: self._package_installed(
                            name, code, on_success))

    def _package_installed(self, name, code, on_success):
        if code != 0:
            return
        if on_success is not None:
            on_success()
        elif self.state == "idle":
            # Um pacote acabado de instalar pode precisar de um interpretador novo.
            self.restart_shell(_("Interpreter restarted to use the installed package"))

    def _prepare_environment(self, then=None, packages=("pytest",), folder=None):
        """Cria o ambiente do tpy (python -m venv) e instala ``packages``.

        No fim reinicia o interpretador com o Python do ambiente e chama
        ``then`` quando estiver pronto.
        """
        folder = folder or self.folder
        venv = managed_venv_dir()
        try:
            os.makedirs(os.path.dirname(venv), exist_ok=True)
        except OSError as exc:
            self.console.write(_("{path} could not be created: {error}").format(
                path=venv, error=exc) + "\n", "err")
            return

        def after_venv(code, output):
            if code != 0:
                if "ensurepip" in output:
                    self.console.write(
                        _("This Python cannot create virtual environments. On Linux, install "
                          "support with: sudo apt install python3-venv") + "\n", "err")
                    self.console.prompt()
                return
            share_launcher_packages(venv)
            interpreter = select_environment(folder)
            if interpreter.kind == "base":
                self.set_status(_("Python is not working"))
                return
            if packages:
                self._start_job(pip_command(list(packages), interpreter.python),
                                folder, _("Install") + "  " + " ".join(packages), "pip",
                                on_done=lambda c, o: finish(c == 0))
            else:
                finish()

        def finish(installed=True):
            self.restart_shell(_("Interpreter restarted with the tpy environment"))
            if not installed:
                self.console.separator(_("Check packages again with F7."), kind="info")
            elif then is not None:
                self._when_idle(then)

        self._start_job(venv_create_command(venv), folder,
                        _("Setting up the Python environment  (first time only)"), "venv",
                        on_done=after_venv)

    def _when_idle(self, callback):
        """Chama ``callback`` quando o interpretador estiver pronto (já, ou
        no próximo >>>)."""
        if self.state == "idle" and self.job is None:
            self.root.after(50, callback)
        else:
            self._idle_callbacks.append(callback)

    def _start_job(self, args, cwd, banner, kind, on_done=None, env=None, report_dir=None):
        self.console.separator(banner, kind="run")
        self.job_report_dir = report_dir
        try:
            self.job = Job(args, cwd, env)
        except OSError as exc:
            if report_dir:
                shutil.rmtree(report_dir, ignore_errors=True)
            self.console.write(_("Could not start: {error}").format(error=exc) + "\n", "err")
            self.console.prompt()
            return
        self.job_kind = kind
        self.job_output = []
        self.job_on_done = on_done
        self.state = "busy"
        self._refresh_stop()
        self.set_dot("dot_busy")
        self.set_status({
            "check": _("Check packages"),
            "tests": _("Running the tests…  To interrupt: \"Stop\""),
            "pip": _("Installing…  To interrupt: \"Stop\""),
            "venv": _("Setting up the environment…  To interrupt: \"Stop\""),
        }.get(kind, _("Ready")))

    def _poll_job(self):
        job = self.job
        while job is not None:
            try:
                kind, data = job.events.get_nowait()
            except queue.Empty:
                return
            if kind == "out":
                self.job_output.append(data)
                self.console.write(data, "out", link_base=job.cwd)
            else:
                self._job_finished(job, data)
                return

    def _job_finished(self, job, code):
        self.job = None
        output = "".join(self.job_output)
        self.job_output = []
        kind, on_done = self.job_kind, self.job_on_done
        if kind == "tests":
            results = []
            if self.job_report_dir and not job.killed:
                results = read_pytest_report(os.path.join(self.job_report_dir, "report.json"))
            if code != 0 and PYTEST_MISSING in output and not job.killed:
                banner = ("info", _("pytest is not installed"))
            else:
                banner = summarize_pytest(output, code, job.killed,
                                          collection=any(r.get("collection") for r in results))
            if self.job_report_dir:
                folder, target = self.test_scope
                self.console.write("\n" + _("Tests") + "  " + self.display_path(target or folder)
                                   + "\n", "info")
                self._show_test_results(results)
                shutil.rmtree(self.job_report_dir, ignore_errors=True)
                self.job_report_dir = None
        elif kind == "check":
            banner = ("info", _("Check packages again with F7.")) if code or job.killed else (
                "ok", ", ".join(COURSE_PACKAGES) + "  ✓")
        elif kind == "venv":
            if job.killed:
                banner = ("fail", _("Environment setup interrupted"))
            elif code == 0:
                banner = ("ok", _("Python environment ready at {path}").format(
                    path=managed_venv_dir()))
            else:
                banner = ("fail", _("The environment could not be set up: see the message above"))
        elif job.killed:
            banner = ("fail", _("Installation interrupted"))
        elif code == 0:
            banner = ("ok", _("Installation complete"))
        else:
            banner = ("fail", _("The installation failed: see the message above"))
        self.console.separator(banner[1], kind=banner[0])
        self._set_state("idle")
        self.typeahead = []
        self.console.prompt()
        self.file_tree.refresh()
        for tab in self.tabs.values():
            tab.reload_if_changed()
        if on_done is not None:
            on_done(code, output)
        if kind == "tests" and PYTEST_MISSING in output and not job.killed:
            self._offer_pytest()

    MAX_LISTED_PASSES = 25

    def _show_test_results(self, results):
        """Lista dos testes depois da saída do pytest: ✔ ou ✘ por teste, com
        ligações para a linha que falhou e o obtido/esperado."""
        if not results:
            return
        write = self.console.write
        files = {r["id"].split("::")[0] for r in results}
        passed = [r for r in results if r.get("outcome") == "passed"]
        compact = len(passed) > self.MAX_LISTED_PASSES
        self.console._ensure_newline()
        write("\n" + _("Test results") + "\n", "info")
        if compact:
            write("  \u2714 " + _n("{n} passed", "{n} passed", len(passed)) + "\n", "test_pass")
        labels = (_("Obtained:"), _("Expected:"))
        width = max(len(label) for label in labels)
        for result in results:
            outcome = result.get("outcome")
            name = result["id"]
            if len(files) == 1 and "::" in name:
                name = name.split("::", 1)[1]
            if outcome == "passed":
                if not compact:
                    write(f"  \u2714 {name}\n", "test_pass")
                continue
            if outcome == "skipped":
                reason = re.sub(r"^Skipped:\s*", "", result.get("message") or "")
                note = (_("(skipped: {reason})").format(reason=reason) if reason
                        else _("(skipped)"))
                write(f"  - {name}  {note}\n", "info")
                continue
            place, crash = result.get("place"), result.get("crash")
            write("  \u2718 ", "test_fail")
            write(name, "test_fail", link=self._result_link(place))
            for where in (place, crash):
                if where and where[0]:
                    shown = os.path.basename(where[0])
                    if where[1]:
                        shown += f":{where[1]}"
                    write("  ", "info")
                    write(shown, "info", link=self._result_link(where))
            write("\n", "out")
            for line in describe_failure(result.get("message") or ""):
                if line.startswith(_("Tip:")):
                    write(line + "\n", "hint")
                    continue
                for label in labels:
                    if line.startswith(label):
                        line = label.ljust(width) + line[len(label):]
                write(f"      {line}\n", "out")

    @staticmethod
    def _result_link(where):
        if where and where[0] and where[1]:
            return (where[0], where[1])
        return None

    def _offer_pytest(self, ask=None):
        ask = ask or (lambda: ask_choice(
            self.root, _("Tests"),
            _("pytest is not installed. Install it now?"),
            detail=_("pytest is the testing tool used in the course. It is installed with "
                     "pip, in the editor’s Python, and then the tests run."),
            yes=_("Install pytest"), no=_("Not now")))
        if ask():
            scope = getattr(self, "test_scope", (self.active_folder(), None))
            self.install_package("pytest", folder=scope[0], on_success=lambda: self.root.after(
                100, lambda: self.run_tests(scope)))

    def console_completions(self, base, show):
        """Na consola: pedir os nomes ao processo auxiliar, que tem os objetos."""
        if self.state != "idle":
            # Um programa está a correr: só palavras-chave e funções do Python.
            show([] if base else dir(builtins) + keyword.kwlist)
            return
        self._completion_id += 1
        self._completion_show = (self._completion_id, show)
        self.backend.send(cmd="complete", base=base, id=self._completion_id)

    def _poll(self):
        deadline = time.monotonic() + 0.03
        if deadline > self._next_gc:
            self._next_gc = deadline + GC_INTERVAL_S
            gc.collect()
        self._poll_job()
        try:
            while time.monotonic() < deadline:
                try:
                    gen, message = self.backend.events.get_nowait()
                except queue.Empty:
                    break
                if gen == self.backend.gen:
                    self._handle_event(message)
        finally:
            self._poll_id = self.root.after(15, self._poll)

    def _handle_event(self, message):
        ev = message.get("ev")
        if ev == "out":
            self.console.write(message["s"], "out")
        elif ev == "err":
            self.console.write(message["s"], "err")
        elif ev == "raw":
            self.console.write(message["s"], "out")
        elif ev == "hello":
            self.python_version = message.get("version", self.python_version)
            self.update_position()
        elif ev == "exception":
            tip = explain_exception(message)
            if tip:
                self.console.write(_("Tip:") + " " + tip + "\n", "hint")
        elif ev == "hint":
            if message.get("key") == "figures":
                n = message.get("n", 1)
                tip = _n("The program created {n} plot but never showed it: add plt.show() "
                         "at the end to see it.",
                         "The program created {n} plots but never showed them: add plt.show() "
                         "at the end to see them.", n)
                self.console.write(_("Tip:") + " " + tip + "\n", "hint")
        elif ev == "paused":
            self._on_paused(message)
        elif ev == "counts":
            self._show_counts(message.get("files", {}))
        elif ev == "calltree":
            self._on_call_tree(message)
        elif ev == "finished":
            self._end_stepping()
            duration = format_duration(message.get("seconds", 0))
            status = message.get("status")
            if status == "ok":
                banner = ("ok", _("Program finished in {time}").format(time=duration))
            elif status == "stopped":
                banner = ("info", _("Program stopped after {time}").format(time=duration))
            else:
                banner = ("fail", _("Program finished with an error after {time}").format(
                    time=duration))
            self.console.separator(banner[1], kind=banner[0])
        elif ev == "variables":
            self.console.variables.show_memory(message.get("rows", []), message.get("memory"))
        elif ev == "completions":
            request, show = self._completion_show or (None, None)
            if show is not None and message.get("id") == request:
                self._completion_show = None
                show(message.get("items", []))
        elif ev == "need_input":
            if self.typeahead:
                self.backend.send(cmd="input", text=self.typeahead.pop(0))
            else:
                self.waiting_input = True
                self.set_dot("dot_input")
                self.set_status(_("The program is waiting for input: type in the console "
                                  "and press Enter"))
                self.console.text.focus_set()
                self.console._move_to_input()
        elif ev == "ready":
            self.quick_deaths = 0
            self.waiting_input = False
            self.typeahead = []
            was_running = self.state == "busy"
            self._set_state("idle")
            self.console.prompt()
            callbacks, self._idle_callbacks = self._idle_callbacks, []
            for callback in callbacks:
                self.root.after(50, callback)
            if was_running:
                self.file_tree.refresh()
                for tab in self.tabs.values():
                    tab.reload_if_changed()
        elif ev == "died":
            self._on_helper_died(message.get("code"))

    def _on_helper_died(self, code):
        quick = time.monotonic() - self.backend.started_at < 2
        self.quick_deaths = self.quick_deaths + 1 if quick else 0
        self.backend.kill()  # fecha os pipes do processo que terminou
        if self.quick_deaths >= 3:
            self.console.write(
                "\n" + _("Python stopped repeatedly while starting. Use \"Restart\" to "
                          "try again.") + "\n", "err")
            self._set_state("idle")
            self.state = "dead"
            self.set_dot("dot_dead")
            self.set_status(_("Python is not working"))
            return
        if code not in (0, None):
            label = _("Python stopped unexpectedly (code {code}); interpreter "
                      "restarted").format(code=code)
        else:
            label = _("Interpreter restarted")
        self.console.write("\n", "out")
        self.console.separator(label)
        self.start_shell(cwd=self.backend.cwd)

    # -- sair --------------------------------------------------------------

    def request_quit(self, ask=None):
        """Ctrl+Q ou fechar a janela: confirmar a saída e depois os ficheiros
        por guardar (quit pergunta por cada um e pode ser cancelado)."""
        ask = ask or (lambda: dialogs.askyesno(
            _("Quit"), _("Quit tpy?") + "\n\n" + _("The variables in the console are lost."),
            parent=self.root, yes=_("Quit"), no=_("Cancel")))
        if ask():
            self.quit()

    def quit(self):
        if self.fichas_tab is not None and not self.fichas_tab.leave_answers():
            self.restart_requested = False
            return
        # Guardar a lista de separadores antes de os fechar (para os reabrir).
        open_files = [self.notebook.nametowidget(name).path for name in self.notebook.tabs()
                      if isinstance(self.notebook.nametowidget(name), EditorTab)]
        current = self.current_tab()
        active = current.path if current else None
        # Primeiro as perguntas todas: se cancelar numa, nenhum separador fecha.
        for tab in list(self.tabs.values()):
            self.notebook.select(tab)
            if not self._confirm_close(tab):
                self.restart_requested = False
                return
        for tab in list(self.tabs.values()):
            self.close_tab(tab, ask=False)
        self.config.update(open_files=open_files, active_file=active)
        self.config.update(folder=self.folder, folders=self.folders,
                           font_size=12 + self.zooms["editor"],
                           zoom={k: v for k, v in self.zooms.items() if k != "editor"},
                           geometry=self.root.geometry())
        if self.explorer_width:
            self.config["chosen_explorer_width"] = self.explorer_width
        self.config["side_width"] = int(self.side_width)
        self.save_settings()
        self.shutdown()

    def shutdown(self):
        """Termina o processo auxiliar e os temporizadores e fecha a janela."""
        # Cancelar todos os temporizadores pendentes (evita erros "invalid
        # command name" do Tcl depois de a janela ser destruída).
        # Só "after cancel": os comandos Python associados são apagados pelo
        # próprio tkinter quando cada widget é destruído.
        for after_id in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            self.root.tk.call("after", "cancel", after_id)
        if self.job is not None:
            self.job.kill()
        self.backend.kill()
        self.root.destroy()
        gc.collect()  # na thread principal, antes de voltar a ligar o recolector
        if self._gc_was_enabled:
            gc.enable()


def enable_windows_dpi_awareness():
    if os.name != "nt":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def avoid_slow_input_method():
    """Em Linux, o Tk regista no IBus cada widget que aparece e apaga o registo
    quando ele é destruído. Cada pedido pode demorar 30 ms e uma ficha tem mais
    de cem. Sem o IBus, os acentos são compostos pela própria biblioteca X11."""
    if os.environ.get("XMODIFIERS") == "@im=ibus":
        os.environ["XMODIFIERS"] = "@im=none"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    folder = argv[0] if argv and os.path.isdir(argv[0]) else None
    enable_windows_dpi_awareness()
    avoid_slow_input_method()           # antes de criar a janela
    config = load_config()
    if config.get("language") not in LANGUAGES and not os.environ.get("TPY_LANG"):
        # A primeira pergunta de todas: as seguintes já vêm na língua do aluno.
        language = choose_first_language(config.get("theme"))
        if language is None:
            return
        save_config(dict(config, language=language))
    while True:
        root = tk.Tk(className=APP_NAME)
        app = App(root, folder=folder)
        root.mainloop()
        if not app.restart_requested:
            break
        folder = None  # recarregar: pasta e separadores vêm da configuração
