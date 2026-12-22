from .i18n import _
from .ui import EDITOR_MIN_WIDTH, EXPLORER_MIN_WIDTH, ttk


class WorksheetPane(ttk.Panedwindow):
    """O mesmo formulário pode estar no separador ou ao lado do editor.

    A ficha é filha deste painel, antepassado comum aos dois gestores de
    geometria. Mudá-la de sítio não recria campos, imagens nem temporizadores.
    """

    def __init__(self, master, app):
        super().__init__(master, orient="horizontal")
        self.app = app
        self.bind("<Configure>", self.arrange)
        self.bind("<ButtonRelease-1>", self._remember_width)

    @property
    def split(self):
        return len(self.panes()) == 2

    def active(self):
        page = self.app.fichas_tab
        if page is None:
            return False
        if not self.split:
            return self.app.notebook.select() == str(page)
        focus = self.focus_get()
        return focus is page or str(focus).startswith(str(page) + ".")

    def toggle(self):
        self.app.config["worksheet_side"] = not self.split
        self.app.show_fichas()
        if self.app.config["worksheet_side"] and not self.split:
            self.app.set_status(_("Widen the window to see worksheets beside the editor."))

    def _limits(self):
        # Deixar espaço para o programa, mesmo com as variáveis à direita.
        scale = self.app.ui_scale
        minimum = int(280 * scale)
        left = EDITOR_MIN_WIDTH
        if len(self.app.work_pane.panes()) > 1:
            left += EXPLORER_MIN_WIDTH
        return minimum, self.winfo_width() - int(left * scale) - 12

    def _remember_width(self, event):
        if self.split:
            minimum, maximum = self._limits()
            width = self.winfo_width() - self.sashpos(0)
            self.app.config["worksheet_width"] = max(minimum, min(width, maximum))
            self.arrange()

    def arrange(self, event=None):
        app = self.app
        page = app.fichas_tab
        if page is None:
            return
        nb = app.notebook
        minimum, maximum = self._limits()
        side = app.config.get("worksheet_side", False) and maximum >= minimum
        if side and not self.split:
            if str(page) in nb.tabs():
                # O ttk escolheria o vizinho da ficha, que pode ser outro programa.
                if nb.select() == str(page) and app.last_editor is not None:
                    nb.select(app.last_editor)
                nb.forget(page)
            self.add(page, weight=0)
            page.lift()
            page.arrange_buttons()
            app._update_welcome()
        elif not side and str(page) not in nb.tabs():
            selected = self.active()
            if self.split:
                self.forget(page)
            nb.add(page, text=" " + _("Worksheets") + " ",
                   image=app.icons["tab_book"], compound="left")
            if selected:
                nb.select(page)
            page.arrange_buttons()
            app._update_welcome()
        if side:
            width = app.config.get("worksheet_width")
            if not isinstance(width, int):
                width = round(self.winfo_width() * 0.45)
            self.sashpos(0, self.winfo_width() - max(minimum, min(width, maximum)))
