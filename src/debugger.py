from .i18n import _
from .shortcuts import with_keys
from .ui import THEME, Tooltip, tk, ttk


# -- passo a passo e chamadas ---------------------------------------------

def step_edited_text():
    return _("The code changed: the program keeps running the previous version; "
             "the changes count the next time it runs.")


class StepBar(ttk.Frame):
    """Botões do passo a passo, por cima do editor (só enquanto dura).

    Sem espaço numa linha (janela estreita, escala grande), «Recuar», «Avançar»
    e o número do passo passam para uma segunda linha.
    """

    MAIN = ("into", "out", "continue")

    def __init__(self, master, app):
        super().__init__(master, style="Toolbar.TFrame")
        self.app = app
        box = ttk.Frame(self, style="Toolbar.TFrame", padding=(6, 3))
        box.pack(fill="x")
        tk.Frame(self, background=THEME["border"], height=1).pack(fill="x")
        # Os botões são filhos de ``box`` e arrumam-se numa das duas linhas.
        self.lines = [ttk.Frame(box, style="Toolbar.TFrame") for _ in range(2)]
        self.separator = tk.Frame(box, background=THEME["border"], width=1)
        self.buttons = {}
        for key, text, tip in (
                ("into", _("Next step"),
                 with_keys(_("Run the marked line. If it calls a function you wrote, the next "
                             "step is inside that function."), "next")),
                ("out", _("To the end of the function"),
                 with_keys(_("Run the rest of this function in one go and stop at the line "
                             "that called it"), "out")),
                ("continue", _("Continue"),
                 with_keys(_("Run until the next breakpoint or the end. Click a line number "
                             "to add a breakpoint."), "step")),
                ("back", "◀ " + _("Back"),
                 with_keys(_("Show the previous step again (the program does not go back)"),
                           "back")),
                ("forward", _("Forward") + " ▶",
                 with_keys(_("Show the next step you already saw"), "next"))):
            button = ttk.Button(box, text=text, style="Small.TButton",
                                command=lambda k=key: app.step_command(k))
            Tooltip(button, tip)
            self.buttons[key] = button
        self.label = ttk.Label(box, text="", style="Hint.TLabel")
        self.two_lines = None
        self.one_line_width = 0
        self._arrange(False)
        self.bind("<Configure>", self._fit, add=True)

    def _arrange(self, two_lines):
        if two_lines == self.two_lines:
            return
        self.two_lines = two_lines
        for widget in (self.lines + [self.separator, self.label]
                       + list(self.buttons.values())):
            widget.pack_forget()
        first, second = self.lines
        rest = second if two_lines else first
        first.pack(fill="x")
        if two_lines:
            second.pack(fill="x", pady=(2, 0))
        for key in self.MAIN:
            self.buttons[key].pack(in_=first, side="left", padx=1)
        if not two_lines:
            self.separator.pack(in_=first, side="left", fill="y", padx=8, pady=2)
        self.buttons["back"].pack(in_=rest, side="left", padx=1)
        self.buttons["forward"].pack(in_=rest, side="left", padx=1)
        self.label.pack(in_=rest, side="right", padx=6)

    def _fit(self, event=None):
        if not self.two_lines:
            self.one_line_width = self.lines[0].winfo_reqwidth() + 12
        self._arrange(self.one_line_width > self.winfo_width() > 1)

    def refresh(self, number, total, live, waiting, in_function=False):
        for key, button in self.buttons.items():
            if key == "back":
                enabled = number > 1 and total > 0
            elif key == "forward":
                enabled = not live
            else:
                enabled = live and not waiting and total > 0 and (
                    key != "out" or in_function)
            button.state(["!disabled"] if enabled else ["disabled"])
        if total == 0:
            text = ""
        elif live:
            text = _("Step {n}").format(n=number)
        else:
            text = _("Step {n} of {total}").format(n=number, total=total)
        self.label.configure(text=text)
        self.update_idletasks()
        self._fit()


def new_call_tree(console=False):
    """A árvore das chamadas que o editor vai juntando (ver _CallTree): os nós
    por número, cada um com ``s`` (o passo em que apareceu; 0 fora do passo a
    passo) e, depois de terminar, ``ret`` (None: erro) e ``e`` (o passo)."""
    return {"nodes": {}, "more": 0, "console": console}


def add_calls(tree, update, step=0):
    for node in update.get("calls", []):
        node["s"] = step
        tree["nodes"][node["id"]] = node
    for number, value in update.get("returns", []):
        node = tree["nodes"].get(number)
        if node is not None:
            node["ret"] = value
            node["e"] = step
    tree["more"] = update.get("more", tree["more"])
