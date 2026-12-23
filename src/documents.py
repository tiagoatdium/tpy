from .constants import APP_NAME, VERSION
from .help_text import HELP
from .i18n import _, current_language, shortcut
from .shortcuts import table_keys
from .ui import CONTROL_MASK, COLORS, THEME, tk, ttk


def diagnostic_info(app):
    import platform
    return "\n".join([
        f"{APP_NAME} {VERSION}",
        f"Python {app.python_version} ({platform.architecture()[0]})",
        _("Executable: {path}").format(path=app.env.python),
        _("Environment: {env}").format(
            env=app.env.label() + (f" ({app.env.path})" if app.env.path else "")),
        _("System: {system}").format(system=platform.platform()),
        _("Folder: {folder}").format(folder=app.folder),
    ])


def document_text(master, app):
    """Texto só de leitura, com os estilos da ajuda e das fichas."""
    T = THEME
    scale = app.ui_scale
    text = tk.Text(
        master, wrap="word", relief="flat", borderwidth=0, highlightthickness=0,
        background=T["panel"], foreground=T["text"], cursor="arrow",
        padx=int(36 * scale), pady=int(20 * scale), font=app.help_fonts["body"])
    scroll = ttk.Scrollbar(master, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)

    t = text
    # Só de leitura, mas o texto pode ser selecionado e copiado (Ctrl+C).
    t.bind("<Button-1>", lambda e: t.focus_set(), add=True)
    smooth_wheel(t, scale)
    fonts = app.help_fonts
    for name in ("h1", "h2", "h3", "b", "i", "code", "icode", "file", "kbd", "task_box",
                 "table_head"):
        t.tag_configure(name, font=fonts[{"b": "bold", "i": "italic", "code": "mono",
                                          "icode": "mono", "file": "mono", "kbd": "mono",
                                          "task_box": "body",
                                          "table_head": "mono_bold"}.get(name, name)])
    t.tag_configure("link", underline=True)
    t.tag_configure("code_tools", justify="right", spacing1=0, spacing3=0)
    t.tag_configure("math_block", justify="center")
    document_layout(t, app)
    t.bind("<Configure>", lambda e: document_measure(t, app), add=True)
    app.documents.append(t)
    document_colors(t)
    return t


# Legibilidade (WCAG 1.4.8 e 1.4.12; Bringhurst, «The Elements of Typographic
# Style»): linhas de 45 a 75 carateres, entrelinha de cerca de 1,5 vezes a letra,
# mais espaço entre parágrafos do que entre linhas e títulos mais perto do texto
# que introduzem do que do anterior. Os espaços são medidos em «em» (o tamanho
# da letra), para acompanharem o zoom.
READING_CHARS = 72
READING_SAMPLE = "Lê o enunciado com atenção e escreve a função pedida, testando-a."


def document_em(t, font):
    """Tamanho da letra ``font`` em píxeis."""
    size = font.actual("size")
    return -size if size < 0 else t.winfo_fpixels(f"{size}p")


def document_layout(t, app):
    """Espaçamentos, margens e largura da coluna de ``t`` (document_text)."""
    body = app.help_fonts["body"]
    em = document_em(t, body)

    def e(x):
        return max(0, round(x * em))

    # Entrelinha 1,5 nas linhas que dão a volta (spacing2); entre parágrafos,
    # perto de mais uma linha.
    t.configure(spacing1=0, spacing2=max(0, e(1.5) - body.metrics("linespace")),
                spacing3=0)
    paragraph = e(0.9)
    gap = app.gap_font.metrics("linespace")
    t.tag_configure("h1", spacing1=0, spacing3=e(0.6))
    t.tag_configure("h2", spacing1=e(1.6), spacing3=e(0.5))
    t.tag_configure("h3", spacing1=e(1.1), spacing3=e(0.35))
    t.tag_configure("p", spacing3=paragraph)
    t.tag_configure("meta", font=app.help_fonts["small"], spacing3=e(0.25))
    # Listas: o marcador e uma tabulação; o texto (e as linhas seguintes do
    # mesmo item) começam sempre na mesma coluna.
    for level, tag in enumerate(("li", "li1", "li2")):
        left, text = e(0.4 + 1.6 * level), e(2.0 + 1.6 * level)
        t.tag_configure(tag, lmargin1=left, lmargin2=text, tabs=(text,))
    t.tag_configure("li", spacing3=e(0.35))
    t.tag_configure("li_end", spacing3=paragraph)
    t.tag_configure("code", lmargin1=0, lmargin2=0, rmargin=0, spacing1=e(0.12),
                    spacing2=e(0.12), spacing3=e(0.12))
    # Espaço depois de um bloco (código, nota): uma linha de letra minúscula.
    t.tag_configure("code_gap", font=app.gap_font, spacing1=0, spacing2=0,
                    spacing3=max(0, paragraph - gap))
    # Uma descrição que não cabe continua na coluna das descrições.
    t.tag_configure("keys", lmargin1=e(0.4), lmargin2=e(14), spacing3=e(0.35), tabs=(e(14),))
    t.tag_configure("about", font=app.help_fonts["mono"], lmargin1=e(0.4),
                    lmargin2=e(0.4), spacing3=e(0.1))
    t.tag_configure("note", lmargin1=e(0.8), lmargin2=e(0.8), rmargin=e(0.8),
                    spacing1=e(0.35), spacing3=e(0.35))
    t.tag_configure("table", lmargin1=0, lmargin2=0, spacing1=e(0.2), spacing3=paragraph)
    t.tag_configure("math_block", spacing1=e(0.3), spacing3=paragraph)
    t.tag_configure("answer", lmargin1=0, lmargin2=0, spacing1=e(0.1), spacing3=paragraph)
    t.tag_configure("image", lmargin1=0, spacing1=e(0.2), spacing3=paragraph)
    t.tag_configure("entry", lmargin1=e(0.4), lmargin2=e(2.0), tabs=(e(2.0),),
                    spacing1=e(0.1), spacing3=e(0.45))
    document_measure(t, app)


def document_column(t, app):
    """Largura da coluna de texto: READING_CHARS carateres da letra do texto."""
    body = app.help_fonts["body"]
    return round(READING_CHARS * body.measure(READING_SAMPLE) / len(READING_SAMPLE))


def document_measure(t, app):
    """Centra a coluna de texto: as margens laterais crescem com a janela."""
    width = t.winfo_width()
    least = int((14 if width < 540 * app.ui_scale else 36) * app.ui_scale)
    if width <= 1:
        return
    side = max(least, (width - document_column(t, app)) // 2)
    if int(t.cget("padx")) != side:
        t.configure(padx=side)


def document_colors(t):
    T = THEME
    t.configure(background=T["panel"], foreground=T["text"])
    t.tag_configure("code", background=T["code_bg"])
    t.tag_configure("try", foreground=T["accent"])
    t.tag_configure("try_hint", foreground=T["muted"])
    t.tag_configure("muted", foreground=T["muted"])
    t.tag_configure("kbd", background=T["kbd"])
    t.tag_configure("icode", background=T["code_bg"])
    t.tag_configure("file", foreground=T["accent"], background=T["accent_soft"])
    t.tag_configure("file_link", foreground=T["accent"])
    t.tag_configure("link", foreground=T["accent"])
    # O Tk estende o fundo do primeiro pedaço de uma linha até à margem esquerda:
    # nas linhas recuadas, a margem tem a cor do papel (e, nas notas, a da nota).
    for tag in ("li", "li1", "li2", "entry", "keys", "about"):
        t.tag_configure(tag, lmargincolor=T["panel"])
    t.tag_configure("note", background=T["accent_soft"], lmargincolor=T["accent_soft"],
                    rmargincolor=T["accent_soft"])
    t.tag_configure("done", foreground=COLORS["test_pass"])
    t.tag_configure("warn", foreground=COLORS["err"])
    t.tag_configure("task_box", foreground=T["accent"])
    t.tag_configure("task_done", foreground=COLORS["test_pass"])


def smooth_wheel(text, scale, widget=None):
    """A roda do rato desloca ``text`` por píxeis (por omissão, por linhas).

    Uma tabela, uma fórmula ou uma caixa de resposta ocupa uma só «linha» do
    texto, às vezes muito alta: por linhas, a roda saltava-a de uma vez.
    ``widget`` (um campo embutido) passa a deslocar o texto também."""
    step = int(40 * scale)

    def wheel(event):
        if event.state & CONTROL_MASK:
            return None                           # zoom, na janela
        num = getattr(event, "num", None)
        if num == 4:
            notches = -1
        elif num == 5:
            notches = 1
        elif abs(event.delta) >= 120:
            notches = -event.delta / 120          # Windows (e Tk 9 no Linux)
        else:
            notches = -event.delta / 3            # macOS: deltas pequenos
        text.yview_scroll(int(round(notches * step)) or (1 if notches > 0 else -1), "pixels")
        return "break"

    for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        (widget or text).bind(sequence, wheel)


def try_in_console(app, code):
    """Copia um exemplo para a consola (o aluno carrega em Enter)."""
    if app.state != "idle":
        app.set_status(_("Wait for the program to finish before trying this."))
        return
    app.console._set_input(code)
    app.console.text.focus_set()
    app.set_status(_("Example copied to the console: press Enter."))


def hand_cursor(t, tag):
    t.tag_bind(tag, "<Enter>", lambda e: t.configure(cursor="hand2"))
    t.tag_bind(tag, "<Leave>", lambda e: t.configure(cursor="arrow"))


class HelpTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, style="Panel.TFrame")
        self.app = app
        self.text = document_text(self, app)
        self._build()
        self.text.configure(state="disabled")

    def _build(self):
        t = self.text
        for n, (kind, content) in enumerate(HELP.get(current_language(), HELP["en"])):
            if kind == "h1":
                t.insert("end", shortcut(content) + "\n", "h1")
            elif kind == "h2":
                t.insert("end", shortcut(content) + "\n", "h2")
            elif kind == "p":
                t.insert("end", shortcut(content) + "\n", "p")
            elif kind == "li":
                t.insert("end", "•\t" + shortcut(content) + "\n", "li")
            elif kind == "code":
                for line in content.split("\n"):
                    t.insert("end", "  " + line + "  \n", "code")
                t.insert("end", "\n", "code_gap")
            elif kind == "try":
                tag = f"try{n}"
                t.insert("end", "  " + content + "  ", ("code", "try", tag))
                t.insert("end", "   " + _("try it in the console") + "\n", ("try_hint",))
                t.tag_bind(tag, "<Button-1>", lambda e, c=content: try_in_console(self.app, c))
                hand_cursor(t, tag)
            elif kind == "keys":
                for key, what in content:
                    t.insert("end", " ", "keys")
                    t.insert("end", " " + table_keys(key) + " ", ("keys", "kbd"))
                    t.insert("end", "\t" + what + "\n", "keys")
            elif kind == "about":
                t.insert("end", diagnostic_info(self.app) + "\n", "about")
                button = ttk.Button(t, text=_("Copy information"), style="Link.TButton",
                                    command=self._copy_info)
                t.insert("end", "\n")
                t.window_create("end", window=button, padx=int(18 * self.app.ui_scale))
                about = ttk.Button(t, text=_("About") + " " + APP_NAME, style="Link.TButton",
                                   command=self.app.show_about)
                t.window_create("end", window=about)
                t.insert("end", "\n")

    def _copy_info(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(diagnostic_info(self.app))
        self.app.set_status(_("Information copied. Paste it into your message when you ask for help."))
