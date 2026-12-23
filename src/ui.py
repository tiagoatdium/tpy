import os
import re
import sys
import time

from .constants import APP_NAME
from .i18n import LANGUAGES, _, detect_language, set_language
from .icons import ICON_DATA
from .language import completion_token, filter_completions
from .storage import default_folder


# ======================================================================
# Interface gráfica
# ======================================================================

try:
    import tkinter as tk
    from tkinter import filedialog, ttk
    import tkinter.font as tkfont
except ImportError as _tk_error:
    if __name__ == "__main__":
        set_language(detect_language())
        message = _("This Python installation does not include Tkinter.\nReinstall "
                    "Python from python.org and keep the \"tcl/tk and IDLE\" option "
                    "selected.")
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, APP_NAME, 0x10)
        else:
            print(message, file=sys.stderr)
        raise SystemExit(1)
    raise


# Paletas da interface. THEME e COLORS são atualizados no lugar por
# set_palette(), para que todo o código leia sempre o tema atual.
THEME_LIGHT = {
    "window": "#eef1f5", "panel": "#ffffff", "panel_alt": "#f7f8fa",
    "border": "#dde2e8", "text": "#1f2328", "muted": "#6b7280",
    "accent": "#2563eb", "accent_soft": "#dbeafe", "hover": "#eef1f5",
    "pressed": "#e2e7ee", "run": "#16a34a", "run_hover": "#15803d",
    "run_pressed": "#166534", "thumb": "#cfd5dd", "thumb_hover": "#b3bcc8",
    "kbd": "#eef1f5", "code_bg": "#f6f8fa", "tooltip": "#ffffe8",
}

COLORS_LIGHT = {
    "bg": "#ffffff", "fg": "#1f2328", "gutter_bg": "#ffffff",
    "gutter_fg": "#a0a7b1", "gutter_current": "#1f2328",
    "gutter_line": "#edf0f3", "select": "#cfe3ff",
    "current_line": "#f4f7fb",
    "hl_comment": "#7c8591", "hl_string": "#1a7f37",
    "hl_keyword": "#8250df", "hl_builtin": "#0a58ca",
    "hl_definition": "#b35900",
    "console_bg": "#fbfcfd",
    "out": "#1f2328", "err": "#b91c1c", "stdin": "#1e40af",
    "prompt": "#94a3b8", "info": "#5f6368", "found": "#fff3a3",
    "error_line": "#fde2e1",
    "banner_run_bg": "#e8f5ec", "banner_run_fg": "#166534",
    "banner_info_bg": "#eef1f5", "banner_info_fg": "#4b5563",
    "banner_ok_bg": "#e8f5ec", "banner_ok_fg": "#166534",
    "banner_fail_bg": "#fdecec", "banner_fail_fg": "#991b1b",
    "hint_bg": "#fff8e1", "hint_fg": "#6b4e00",
    "syntax_error": "#dc2626", "bracket": "#d9e8ff", "bracket_bad": "#fcd4d4",
    "test_pass": "#15803d", "test_fail": "#b91c1c",
    "step_next": "#fff0b3", "step_done": "#e3f3e6", "step_arrow": "#d97706",
    "breakpoint": "#dc2626", "breakpoint_fg": "#ffffff",
}

THEME_DARK = {
    "window": "#16181d", "panel": "#1e2127", "panel_alt": "#1a1c21",
    "border": "#2c313a", "text": "#d7dae0", "muted": "#8b93a1",
    "accent": "#6ea2ff", "accent_soft": "#26344d", "hover": "#272b33",
    "pressed": "#30353f", "run": "#15803d", "run_hover": "#16a34a",
    "run_pressed": "#166534", "thumb": "#3a404b", "thumb_hover": "#4a515e",
    "kbd": "#2a2f38", "code_bg": "#252931", "tooltip": "#2a2f38",
}

COLORS_DARK = {
    "bg": "#1e2127", "fg": "#d7dae0", "gutter_bg": "#1e2127",
    "gutter_fg": "#5c6370", "gutter_current": "#d7dae0",
    "gutter_line": "#2a2e35", "select": "#2f4a73",
    "current_line": "#252931",
    "hl_comment": "#7f8896", "hl_string": "#98c379",
    "hl_keyword": "#c678dd", "hl_builtin": "#61afef",
    "hl_definition": "#e5a65b",
    "console_bg": "#1a1d22",
    "out": "#d7dae0", "err": "#f07178", "stdin": "#82aaff",
    "prompt": "#5c6370", "info": "#9aa3b0", "found": "#5a4d16",
    "error_line": "#4b2427",
    "banner_run_bg": "#183324", "banner_run_fg": "#8fd6a6",
    "banner_info_bg": "#262a31", "banner_info_fg": "#aab2bf",
    "banner_ok_bg": "#183324", "banner_ok_fg": "#8fd6a6",
    "banner_fail_bg": "#3a1d21", "banner_fail_fg": "#f4a7a7",
    "hint_bg": "#332b17", "hint_fg": "#f0d58c",
    "syntax_error": "#f87171", "bracket": "#2f4566", "bracket_bad": "#5c2328",
    "test_pass": "#8fd6a6", "test_fail": "#f07178",
    "step_next": "#4a4119", "step_done": "#1f3527", "step_arrow": "#fbbf24",
    "breakpoint": "#d9454a", "breakpoint_fg": "#ffffff",
}

THEME = dict(THEME_LIGHT)
COLORS = dict(COLORS_LIGHT)
_PALETTE = {"mode": "light"}


def set_palette(mode):
    """Escolhe o tema (claro ou escuro); aplicado ao construir a janela."""
    mode = "dark" if mode == "dark" else "light"
    _PALETTE["mode"] = mode
    THEME.clear()
    THEME.update(THEME_DARK if mode == "dark" else THEME_LIGHT)
    COLORS.clear()
    COLORS.update(COLORS_DARK if mode == "dark" else COLORS_LIGHT)


TEXT_EXTENSIONS = {".py", ".pyw", ".txt", ".csv", ".json", ".md", ".dat",
                   ".tsv", ".ini", ".cfg", ".toml", ".xml", ".html", ".log",
                   ".yaml", ".yml"}
HIDDEN_NAMES = {"__pycache__", ".git", ".venv", "venv", ".idea", ".vscode",
                ".mypy_cache", ".pytest_cache", "desktop.ini", "Thumbs.db"}
MAX_OPEN_BYTES = 2_000_000
GC_INTERVAL_S = 2.0
# Enquanto o aluno não arrastar a divisória, o explorador acompanha a largura da janela:
# parte da largura e máximo em px a 100 %. Um mínimo maior do que o de baixo tirava à ficha
# o espaço ao lado do código, num portátil com o ecrã a 150 %.
EXPLORER_SHARE = (0.2, 420)
CONTROL_MASK = 0x0004         # em event.state
EXPLORER_MIN_WIDTH = 160     # px a 100 %; o editor fica sempre com pelo menos
EDITOR_MIN_WIDTH = 320       # esta largura
SIDE_WIDTH = 360             # px a 100 %: as variáveis ao lado, de início
COURSE_FOLDER = "Python"


def monospace_family(root):
    available = set(tkfont.families(root))
    for family in ("Consolas", "Cascadia Mono", "Menlo", "SF Mono",
                   "DejaVu Sans Mono", "Liberation Mono", "Courier New"):
        if family in available:
            return family
    return "TkFixedFont"


def load_icon(master, name, px):
    """Ícone PNG embutido (variante escura no tema escuro), no tamanho
    disponível mais próximo de ``px``."""
    if _PALETTE["mode"] == "dark" and name + "@dark" in ICON_DATA:
        name += "@dark"
    sizes = ICON_DATA.get(name)
    if not sizes:
        return tk.PhotoImage(master=master, width=px, height=px)
    size = min((s for s in sizes if s >= px), default=max(sizes))
    return tk.PhotoImage(master=master, data=sizes[size], format="png")


def grey_icon(image, color):
    """Cópia de ``image`` numa só cor, para um botão desativado. Só copia a cor do
    centro: os píxeis quase transparentes das margens ficavam opacos."""
    copy = tk.PhotoImage(master=image.tk, width=image.width(), height=image.height())
    center = image.get(image.width() // 2, image.height() // 2)
    for x in range(image.width()):
        for y in range(image.height()):
            if not image.transparency_get(x, y) and all(
                    abs(a - b) <= 20 for a, b in zip(image.get(x, y), center)):
                copy.put(color, (x, y))
    return copy


def set_title_bar_dark(root, dark):
    """Barra de título escura no Windows 10/11 (sem efeito noutros sistemas)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (e versão antiga)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
    except Exception:
        pass


def bind_caps_lock(widget):
    """Repete os atalhos Ctrl+letra de ``widget`` para quando o Caps Lock está
    ligado: o Tk recebe então Ctrl+«S», que não é o mesmo que Ctrl+«s»."""
    for sequence in widget.bind():
        match = re.fullmatch(r"<Control-(?:Key-)?([a-z])>", sequence)
        if match:
            widget.tk.call("bind", widget, f"<Control-Lock-{match[1].upper()}>",
                           widget.bind(sequence))


class Completer:
    """Lista de sugestões para completar nomes (Ctrl+Espaço ou Ctrl+J).

    ``provider(base, show)`` obtém os nomes possíveis e chama ``show(items)``,
    já ou mais tarde (na consola a resposta vem do processo auxiliar).
    Com uma só sugestão, o nome é completado logo.
    """

    MAX_ROWS = 10

    def __init__(self, app, text, provider, enabled=lambda: True):
        self.app = app
        self.text = text
        self.provider = provider
        self.enabled = enabled
        self.popup = None
        self.listbox = None
        self.items = []
        self.request = 0
        self.tag = f"Completion{id(self)}"
        for sequence in ("<Control-space>", "<Control-j>", "<Control-J>"):
            text.bind(sequence, self.trigger)
        text.bind_class(self.tag, "<Up>", lambda e: self._move(-1))
        text.bind_class(self.tag, "<Down>", lambda e: self._move(+1))
        text.bind_class(self.tag, "<Prior>", lambda e: self._move(-self.MAX_ROWS))
        text.bind_class(self.tag, "<Next>", lambda e: self._move(+self.MAX_ROWS))
        for key in ("<Return>", "<KP_Enter>", "<Tab>"):
            text.bind_class(self.tag, key, lambda e: self._accept())
        text.bind_class(self.tag, "<Escape>", lambda e: self.close() or "break")
        text.bind_class(self.tag, "<KeyRelease>", self._refilter)
        text.bind_class(self.tag, "<Button-1>", lambda e: self.close())
        text.bind_class(self.tag, "<FocusOut>",
                        lambda e: text.after(150, self._close_if_unfocused))

    # -- pedir sugestões ------------------------------------------------------

    def _token(self):
        return completion_token(self.text.get("insert linestart", "insert"))

    def trigger(self, event=None):
        self.close()
        token = self._token()
        if not self.enabled() or token is None:
            return "break"
        base, prefix = token
        self.request += 1
        request, position = self.request, self.text.index("insert")

        def show(items):
            # A resposta pode chegar tarde: só se o cursor não se mexeu.
            if request == self.request and self.text.index("insert") == position:
                self._show(items, prefix)

        self.provider(base, show)
        return "break"

    def _show(self, items, prefix):
        # O que já está escrito não é sugestão (no editor, "pri" é um nome do ficheiro).
        matches = [m for m in filter_completions(items, prefix) if m != prefix]
        if not matches:
            self.app.set_status(_("No suggestions"))
            return
        if len(matches) == 1:
            self._insert(prefix, matches[0])
            return
        self.items = items
        self._open(matches)

    def _insert(self, prefix, word):
        if prefix:
            self.text.delete(f"insert-{len(prefix)}c", "insert")
        self.text.insert("insert", word)
        self.text.see("insert")

    # -- a lista ----------------------------------------------------------------

    def _open(self, matches):
        T = THEME
        self.text.see("insert")
        self.text.update_idletasks()
        bbox = self.text.bbox("insert") or (0, 0, 0, 0)
        popup = tk.Toplevel(self.text)
        popup.wm_overrideredirect(True)
        listbox = tk.Listbox(
            popup, font=self.text.cget("font"), activestyle="none", exportselection=False,
            background=T["panel"], foreground=T["text"], highlightthickness=1,
            highlightbackground=T["border"], highlightcolor=T["border"], relief="flat",
            borderwidth=0, selectbackground=T["accent_soft"], selectforeground=T["text"],
            height=min(self.MAX_ROWS, len(matches)),
            width=max(12, min(40, max(len(m) for m in matches) + 2)))
        listbox.pack()
        listbox.bind("<ButtonRelease-1>", lambda e: self._accept())
        self.popup, self.listbox = popup, listbox
        self._fill(matches)
        popup.update_idletasks()
        x = self.text.winfo_rootx() + bbox[0]
        y = self.text.winfo_rooty() + bbox[1] + bbox[3] + 2
        if y + popup.winfo_reqheight() > self.text.winfo_screenheight():
            y = self.text.winfo_rooty() + bbox[1] - popup.winfo_reqheight() - 2
        popup.wm_geometry(f"+{x}+{y}")
        self.text.bindtags((self.tag,) + self.text.bindtags())

    def _fill(self, matches):
        self.listbox.delete(0, "end")
        for word in matches:
            self.listbox.insert("end", " " + word)
        self.listbox.configure(height=min(self.MAX_ROWS, len(matches)))
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(0)
        self.listbox.see(0)

    def _move(self, step):
        size = self.listbox.size()
        current = (self.listbox.curselection() or (0,))[0]
        new = max(0, min(size - 1, current + step))
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(new)
        self.listbox.see(new)
        return "break"

    def _accept(self):
        if self.listbox is None:
            return None
        selection = self.listbox.curselection()
        word = self.listbox.get(selection[0] if selection else 0).strip()
        token = self._token()
        self.close()
        if token is not None:
            self._insert(token[1], word)
        return "break"

    def _refilter(self, event):
        if event.keysym in ("Up", "Down", "Prior", "Next", "Return", "KP_Enter",
                            "Tab", "Escape"):
            return None
        token = self._token()
        matches = filter_completions(self.items, token[1]) if token else []
        if not matches or (token and token[1] in matches and len(matches) == 1):
            self.close()
        else:
            self._fill(matches)
        return None

    def _close_if_unfocused(self):
        if self.popup is not None and self.app.root.focus_get() is not self.text:
            self.close()

    def close(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = self.listbox = None
            tags = tuple(t for t in self.text.bindtags() if t != self.tag)
            self.text.bindtags(tags)


class Tooltip:
    """Dica que aparece ao deixar o rato sobre um widget."""

    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text           # texto ou função que devolve o texto
        self.delay = delay
        self._after = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add=True)
        widget.bind("<Leave>", self._hide, add=True)
        widget.bind("<ButtonPress>", self._hide, add=True)

    def _schedule(self, event=None):
        self._hide()
        self._after = self.widget.after(self.delay, self._show)

    def _show(self):
        self._after = None
        text = self.text() if callable(self.text) else self.text
        if not text:
            return
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tk.Label(tip, text=text, background=THEME["tooltip"], foreground=THEME["text"],
                 relief="solid", borderwidth=1, padx=6, pady=2).pack()
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        tip.wm_geometry(f"+{x}+{y}")
        self._tip = tip

    def _hide(self, event=None):
        if self._after is not None:
            self.widget.after_cancel(self._after)
            self._after = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None


class GuardedText(tk.Text):
    """Text com um filtro antes de cada insert/delete/replace."""

    def __init__(self, master, guard, **kw):
        super().__init__(master, **kw)
        self._guard = guard
        self._orig = self._w + "_orig"
        self.tk.call("rename", self._w, self._orig)
        self.tk.createcommand(self._w, self._dispatch)

    def _dispatch(self, op, *args):
        if op in ("insert", "delete", "replace") and not self._guard(op, args):
            return ""
        try:
            return self.tk.call((self._orig, op) + args)
        except tk.TclError:
            # Os bindings do Tk fazem verificações que falham de propósito
            # dentro de "catch" (por exemplo, "compare sel.first" sem seleção).
            # Um erro que saísse deste comando Python terminaria o mainloop;
            # como no IDLE (WidgetRedirector), devolve-se uma resposta vazia.
            return ""

    def raw(self, op, *args):
        """Operação sem filtro (escritas do próprio editor)."""
        return self.tk.call((self._orig, op) + args)

    def destroy(self):
        super().destroy()
        try:
            self.tk.deletecommand(self._w)
        except tk.TclError:
            pass


DIALOG_MIN_WIDTH = 560   # largura mínima dos diálogos, a 96 dpi
DIALOG_WRAP = 480        # largura do texto dos diálogos, a 96 dpi


def dialog_scale(widget):
    return max(1.0, widget.winfo_fpixels("1i") / 96)


def _dialog_window(parent, title):
    """Janela de diálogo com o tema: corpo (body) e barra de botões (footer)."""
    T = THEME
    scale = dialog_scale(parent)
    dialog = tk.Toplevel(parent, background=T["panel"], highlightthickness=1,
                         highlightbackground=T["border"], highlightcolor=T["border"])
    dialog.withdraw()
    dialog.title(title)
    dialog.transient(parent)
    dialog.resizable(False, False)
    # A barra dos botões primeiro (em baixo): se a janela não couber no ecrã,
    # encolhe o corpo e os botões continuam visíveis.
    footer = tk.Frame(dialog, background=T["panel_alt"])
    footer.pack(side="bottom", fill="x")
    tk.Frame(dialog, height=1, background=T["border"]).pack(side="bottom", fill="x")
    buttons = tk.Frame(footer, background=T["panel_alt"])
    buttons.pack(side="right", padx=int(18 * scale), pady=int(14 * scale))
    body = tk.Frame(dialog, background=T["panel"])
    body.pack(fill="both", expand=True, padx=int(32 * scale),
              pady=(int(30 * scale), int(28 * scale)))
    return dialog, body, buttons


def dialog_button_pack(button, scale):
    """Coloca um botão na barra do diálogo, maior do que os da barra de ferramentas."""
    button.pack(side="left", padx=(int(10 * scale), 0), ipadx=int(6 * scale),
                ipady=int(2 * scale))


def choose_first_language(theme=None):
    """A primeira janela de todas, antes do editor: a língua. None se a fecharem."""
    set_palette(theme)
    T = THEME
    root = tk.Tk(className=APP_NAME)
    root.withdraw()
    root.title(APP_NAME)
    root.resizable(False, False)
    root.configure(background=T["panel"])
    scale = dialog_scale(root)
    result = {"code": None}
    base = tkfont.nametofont("TkDefaultFont", root=root)
    size = max(10, base.actual("size"))
    fonts = root._fonts = [base.copy() for _k in range(3)]
    for font, points, weight in zip(fonts, (size + 5, size + 2, size), ("bold", "bold", "normal")):
        font.configure(size=points, weight=weight)
    body = tk.Frame(root, background=T["panel"])
    body.pack(padx=int(48 * scale), pady=int(32 * scale))
    image = root._icon = load_icon(root, "app", 64)
    tk.Label(body, image=image, background=T["panel"]).pack()
    tk.Label(body, text="Language · Língua · Idioma\nLangue · Sprache", font=fonts[0],
             background=T["panel"], foreground=T["text"]).pack(pady=(int(14 * scale), int(18 * scale)))

    def choose(code):
        result["code"] = code
        root.destroy()

    buttons = root.language_buttons = {}
    likely = detect_language()
    for code in sorted(LANGUAGES, key=lambda c: c != likely):
        button = buttons[code] = tk.Button(
            body, text=LANGUAGES[code].split(" (")[0], font=fonts[1], width=22, relief="flat",
            cursor="hand2", background=T["accent_soft"], foreground=T["accent"],
            activebackground=T["hover"], activeforeground=T["accent"], borderwidth=0,
            highlightthickness=2, highlightbackground=T["panel"], highlightcolor=T["accent"],
            command=lambda c=code: choose(c))
        button.bind("<Return>", lambda e, c=code: choose(c))
        button.pack(fill="x", ipady=int(7 * scale), pady=int(4 * scale))
    tk.Label(body, text="The course worksheets are only in Portuguese for now.", font=fonts[2],
             background=T["panel"], foreground=T["muted"]).pack(pady=(int(14 * scale), 0))
    order = [buttons[c] for c in sorted(LANGUAGES, key=lambda c: c != likely)]
    for k, button in enumerate(order):
        button.bind("<Down>", lambda e, k=k: order[(k + 1) % len(order)].focus_set())
        button.bind("<Up>", lambda e, k=k: order[k - 1].focus_set())
    root.bind("<Escape>", lambda e: root.destroy())
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    y = (root.winfo_screenheight() - root.winfo_reqheight()) // 3
    root.geometry(f"+{max(0, x)}+{max(0, y)}")
    root.deiconify()
    root.lift()
    order[0].focus_force()
    root.mainloop()
    return result["code"]


def _run_dialog(parent, dialog, focus):
    dialog.update_idletasks()
    # Tamanho fixo, nunca abaixo do mínimo: um diálogo à medida do texto
    # fica apertado quando a mensagem é curta.
    scale = dialog_scale(parent)
    width = max(dialog.winfo_reqwidth(), int(DIALOG_MIN_WIDTH * scale))
    height = dialog.winfo_reqheight()
    # Sempre dentro do ecrã, com espaço para a barra de tarefas e a barra do título.
    screen_w, screen_h = dialog.winfo_screenwidth(), dialog.winfo_screenheight()
    margin = int(60 * scale)
    width = min(width, screen_w - 20)
    height = min(height, screen_h - 2 * margin)
    x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - height) // 3
    x = max(0, min(x, screen_w - width))
    y = max(margin // 2, min(y, screen_h - height - margin))
    dialog.geometry(f"{width}x{height}+{x}+{y}")
    dialog.deiconify()
    dialog.lift()
    # focus_force: o diálogo recebe o teclado (Enter/Escape) mesmo que a janela
    # principal tenha perdido o foco entretanto.
    focus.focus_force()
    try:
        dialog.grab_set()
    except tk.TclError:
        pass
    parent.wait_window(dialog)


def show_dialog(parent, title, message, detail="", icon=None,
                buttons=None, default=-1, cancel=None):
    """Diálogo com o tema do editor.

    ``buttons``: (texto, valor devolvido, estilo), da esquerda para a direita.
    ``default`` é o botão do Enter; Escape e fechar a janela devolvem ``cancel``.
    """
    T = THEME
    if buttons is None:
        buttons = ((_("OK"), True, "Run.TButton"),)
    dialog, body, footer = _dialog_window(parent, title)
    result = {"value": cancel}
    scale = dialog_scale(parent)
    wrap = int(DIALOG_WRAP * scale)
    if icon:
        image = load_icon(dialog, f"dlg_{icon}", int(32 * scale))
        dialog._icon = image
        tk.Label(body, image=image, background=T["panel"]).grid(
            row=0, column=0, rowspan=2, sticky="n", padx=(0, int(18 * scale)))
    bold = tkfont.nametofont("TkDefaultFont").copy()
    bold.configure(weight="bold", size=bold.actual("size") + 2)
    dialog._bold = bold
    tk.Label(body, text=message, font=bold, justify="left", wraplength=wrap,
             background=T["panel"], foreground=T["text"]).grid(row=0, column=1, sticky="w")
    if detail:
        tk.Label(body, text=detail, justify="left", wraplength=wrap,
                 background=T["panel"], foreground=T["muted"]).grid(
                     row=1, column=1, sticky="w", pady=(int(8 * scale), 0))

    def choose(value):
        result["value"] = value
        dialog.destroy()

    widgets = []
    for text, value, style in buttons:
        b = ttk.Button(footer, text=text, style=style, command=lambda v=value: choose(v))
        dialog_button_pack(b, scale)
        b.bind("<Return>", lambda e, v=value: choose(v))
        widgets.append(b)
    focus = widgets[default]
    dialog.bind("<Escape>", lambda e: choose(cancel))
    dialog.protocol("WM_DELETE_WINDOW", lambda: choose(cancel))
    _run_dialog(parent, dialog, focus)
    return result["value"]


def ask_choice(parent, title, message, detail="", yes=None, no=None):
    """Pergunta com dois botões; True se escolher ``yes``."""
    yes = yes or _("Yes")
    no = no or _("No")
    return bool(show_dialog(parent, title, message, detail, icon="question",
                            buttons=((no, False, "Tool.TButton"), (yes, True, "Run.TButton")),
                            default=1, cancel=False))


class _Dialogs:
    """Substitui tkinter.messagebox, com o tema e a língua do editor.

    A primeira parte da mensagem (até uma linha em branco) aparece a negrito;
    o resto aparece por baixo, como detalhe.
    """

    @staticmethod
    def _parent(parent):
        return parent or tk._default_root

    @staticmethod
    def _split(message):
        head, _, detail = message.partition("\n\n")
        return head, detail

    def showinfo(self, title, message, parent=None, **kw):
        head, detail = self._split(message)
        show_dialog(self._parent(parent), title, head, detail, icon="info")

    def showerror(self, title, message, parent=None, **kw):
        head, detail = self._split(message)
        show_dialog(self._parent(parent), title, head, detail, icon="error")

    def askyesno(self, title, message, parent=None, yes=None, no=None,
                 danger=False, icon="question", **kw):
        head, detail = self._split(message)
        yes = yes or _("Yes")
        no = no or _("No")
        # Numa ação perigosa (eliminar), o Enter escolhe a opção segura.
        buttons = ((no, False, "Tool.TButton"),
                   (yes, True, "Danger.TButton" if danger else "Run.TButton"))
        return bool(show_dialog(self._parent(parent), title, head, detail, icon=icon,
                                buttons=buttons, default=0 if danger else 1, cancel=False))

    def askyesnocancel(self, title, message, parent=None, yes=None,
                       no=None, cancel=None, **kw):
        head, detail = self._split(message)
        yes = yes or _("Save")
        no = no or _("Don't save")
        cancel = cancel or _("Cancel")
        buttons = ((cancel, None, "Tool.TButton"), (no, False, "Tool.TButton"),
                   (yes, True, "Run.TButton"))
        return show_dialog(self._parent(parent), title, head, detail, icon="question",
                           buttons=buttons, default=2, cancel=None)


dialogs = _Dialogs()


def ask_string(parent, title, prompt, initial=""):
    """Pede um texto (por exemplo, um nome de ficheiro); devolve-o ou None."""
    T = THEME
    dialog, body, footer = _dialog_window(parent, title)
    result = {"value": None}
    scale = dialog_scale(parent)
    bold = tkfont.nametofont("TkDefaultFont").copy()
    bold.configure(weight="bold", size=bold.actual("size") + 2)
    dialog._bold = bold
    tk.Label(body, text=prompt, font=bold, justify="left", wraplength=int(DIALOG_WRAP * scale),
             background=T["panel"], foreground=T["text"]).pack(anchor="w")
    var = tk.StringVar(value=initial)
    entry = ttk.Entry(body, textvariable=var, width=50)
    entry.pack(fill="x", pady=(int(12 * scale), 0), ipady=int(3 * scale))

    def accept(event=None):
        result["value"] = var.get().strip()
        dialog.destroy()

    def cancel(event=None):
        dialog.destroy()

    dialog_button_pack(ttk.Button(footer, text=_("Cancel"), style="Tool.TButton",
                                  command=cancel), scale)
    dialog_button_pack(ttk.Button(footer, text=_("OK"), style="Run.TButton",
                                  command=accept), scale)
    dialog.bind("<Return>", accept)
    dialog.bind("<Escape>", cancel)
    dialog.protocol("WM_DELETE_WINDOW", cancel)
    stem = os.path.splitext(initial)[0]
    entry.selection_range(0, len(stem) if stem else "end")
    entry.icursor(len(stem) if stem else "end")
    _run_dialog(parent, dialog, entry)
    return result["value"] or None


class FolderDialog:
    """Escolher uma pasta, com «Nova pasta…» (no Linux; noutros sistemas usa-se a
    janela do próprio sistema, que já tem esse botão)."""

    def __init__(self, parent, title, initialdir=None):
        T = THEME
        self.parent = parent
        self.result = None
        self.dialog, body, footer = _dialog_window(parent, title)
        self.dialog.resizable(True, True)
        scale = self.scale = dialog_scale(parent)
        size = max(16, int(16 * scale))
        self.icon = load_icon(self.dialog, "folder", size)
        self.dialog._icons = [self.icon]
        # O título também no corpo: a barra da janela passa facilmente despercebida.
        bold = tkfont.nametofont("TkDefaultFont").copy()
        bold.configure(weight="bold", size=bold.actual("size") + 2)
        self.dialog._bold = bold
        tk.Label(body, text=title, font=bold, anchor="w", background=T["panel"],
                 foreground=T["text"]).pack(fill="x", pady=(0, int(10 * scale)))

        places = tk.Frame(body, background=T["panel"])
        places.pack(fill="x")
        home = os.path.expanduser("~")
        documents = default_folder()
        for label, path in ((_("Home folder"), home), (_("Documents"), documents)):
            if label == _("Documents") and documents == home:
                continue
            ttk.Button(places, text=label, style="Small.TButton",
                       command=lambda p=path: self.go(p)).pack(side="left", padx=(0, 6))
        ttk.Button(places, text="↑ " + _("Up"), style="Small.TButton",
                   command=self.up).pack(side="left", padx=(0, 6))
        ttk.Button(places, text=" " + _("New folder…"), style="Small.TButton",
                   image=self.icon, compound="left",
                   command=self.new_folder).pack(side="right")

        self.path_var = tk.StringVar()
        entry = ttk.Entry(body, textvariable=self.path_var)
        entry.pack(fill="x", pady=(int(10 * scale), int(6 * scale)), ipady=int(2 * scale))
        entry.bind("<Return>", lambda e: (self.go(self.path_var.get()), "break")[1])

        frame = tk.Frame(body, background=T["border"], padx=1, pady=1)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, show="tree", selectmode="browse", height=10,
                                 style="Files.Treeview")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=autohide(scroll))
        # autohide() esconde a barra com grid_remove: a lista tem de usar grid.
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree.column("#0", width=int(520 * scale))
        self.tree.bind("<Double-Button-1>", self._enter)
        self.tree.bind("<Return>", self._enter)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._update_choice())

        self.choice = tk.Label(body, anchor="w", justify="left", background=T["panel"],
                               foreground=T["muted"], wraplength=int(540 * scale))
        self.choice.pack(fill="x", pady=(int(8 * scale), 0))

        dialog_button_pack(ttk.Button(footer, text=_("Cancel"), style="Tool.TButton",
                                      command=self.dialog.destroy), scale)
        self.ok = ttk.Button(footer, text=_("Choose"), style="Run.TButton", command=self.accept)
        dialog_button_pack(self.ok, scale)
        self.dialog.bind("<Escape>", lambda e: self.dialog.destroy())
        self.dialog.protocol("WM_DELETE_WINDOW", self.dialog.destroy)
        self.current = default_folder()
        self.go(initialdir if initialdir and os.path.isdir(initialdir) else self.current)

    def go(self, path):
        path = os.path.abspath(os.path.expanduser(path.strip() if path else ""))
        if not os.path.isdir(path):
            self.path_var.set(self.current)
            return
        self.current = path
        self.path_var.set(path)
        self.tree.delete(*self.tree.get_children())
        try:
            names = sorted((n for n in os.listdir(path) if not n.startswith(".")
                            and os.path.isdir(os.path.join(path, n))), key=str.lower)
        except OSError:
            names = []
        for name in names:
            self.tree.insert("", "end", iid=os.path.join(path, name), text=" " + name,
                             image=self.icon)
        self._update_choice()

    def up(self):
        self.go(os.path.dirname(self.current))

    def _enter(self, event=None):
        selection = self.tree.selection()
        if selection:
            self.go(selection[0])
        return "break"

    def selected(self):
        """A pasta escolhida: a selecionada na lista ou, sem seleção, a atual."""
        selection = self.tree.selection()
        return selection[0] if selection else self.current

    def _update_choice(self):
        self.choice.configure(text=_("Chosen folder: {path}").format(path=self.selected()))

    def new_folder(self, name=None):
        if name is None:
            name = ask_string(self.dialog, _("New folder"), _("Name of the new folder:"),
                              _("folder"))
        if not name:
            return None
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"),
                              _("\"{name}\" is not a valid name.").format(name=name),
                              parent=self.dialog)
            return None
        path = os.path.join(self.current, name)
        try:
            os.mkdir(path)
        except OSError as exc:
            dialogs.showerror(_("New folder"), str(exc), parent=self.dialog)
            return None
        self.go(self.current)
        self.tree.selection_set(path)
        self.tree.see(path)
        return path

    def accept(self):
        self.result = self.selected()
        self.dialog.destroy()

    def run(self):
        _run_dialog(self.parent, self.dialog, self.tree)
        return self.result


def ask_directory(parent, title, initialdir=None):
    """Escolher uma pasta: a janela do sistema no Windows e no macOS (já tem
    «Nova pasta»); no Linux, a do tpy (a do Tk não deixa criar pastas)."""
    if parent.tk.call("tk", "windowingsystem") != "x11":
        return filedialog.askdirectory(parent=parent, initialdir=initialdir, title=title) or None
    return FolderDialog(parent, title, initialdir).run()


# -- menus com o tema -------------------------------------------------------

def menu_label(text):
    """Texto de um item de menu, com espaço à volta."""
    return f"  {text}    "


def themed_menu(master):
    """Menu com as cores do tema."""
    T = THEME
    menu = tk.Menu(master, tearoff=False)
    menu.configure(background=T["panel"], foreground=T["text"],
                   activebackground=T["accent_soft"], activeforeground=T["text"],
                   disabledforeground=T["muted"], selectcolor=T["accent"],
                   relief="solid", borderwidth=1, activeborderwidth=0,
                   font=tkfont.nametofont("TkMenuFont"))
    return menu


def autohide(scrollbar, steady=False):
    """yscrollcommand/xscrollcommand que esconde a barra quando tudo cabe.

    Só para widgets sem quebra de linha (o tamanho do conteúdo não muda
    quando a barra aparece). A barra tem de estar colocada com grid.

    ``steady``: para a barra horizontal de um Text, cuja largura só conta as linhas à
    vista. Se a última for a mais comprida, a barra tapa-a e deixa de fazer falta. Sem
    esperar, aparecia e desaparecia sem parar.
    """
    shown = [0.0]

    def set_view(first, last):
        scrollbar.set(first, last)
        if float(first) > 0.0 or float(last) < 1.0:
            if not scrollbar.winfo_manager():
                shown[0] = time.monotonic()
                scrollbar.grid()
        elif not steady or time.monotonic() - shown[0] > 0.5:
            scrollbar.grid_remove()
    return set_view


def valid_name(name):
    return (name and name not in (".", "..")
            and not any(c in name for c in '/\\:*?"<>|'))
