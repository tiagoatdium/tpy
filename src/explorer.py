import os
import shutil

from .i18n import _
from .storage import is_inside, same_file
from .ui import (
    HIDDEN_NAMES, THEME, ask_string, autohide, dialogs, load_icon, menu_label, themed_menu, tk,
    tkfont, ttk, valid_name,
)


# -- explorador de ficheiros ----------------------------------------------

class FileTree(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.roots = []              # pastas abertas no explorador, pela ordem
        size = max(16, int(16 * app.ui_scale))
        self.icon_size = size
        self.icons = {"folder": load_icon(self, "folder", size),
                      "python": load_icon(self, "pyfile", size),
                      "file": load_icon(self, "file", size)}
        # No Windows (Tk 8.6) a altura das linhas é fixa (20 px) e corta o
        # texto quando o ecrã tem escala > 100 %: calculá-la a partir da fonte.
        style = ttk.Style(self)
        # O estilo base é também o da janela para escolher uma pasta, que não tem zoom.
        style.configure("Files.Treeview", rowheight=self._row_height(
            tkfont.nametofont("TkDefaultFont")))
        self.item_font = app.explorer_font
        style.configure("Explorer.Files.Treeview", font=self.item_font,
                        rowheight=self._row_height(self.item_font))
        try:
            # Pode vir com unidades (Tk 9), por exemplo "20p".
            self.indent = int(self.winfo_fpixels(
                str(style.lookup("Files.Treeview", "indent") or 0)))
        except (ValueError, tk.TclError):
            self.indent = 0
        self.indent = max(self.indent, int(20 * app.ui_scale))
        self._fit_id = None

        ttk.Label(self, text=_("EXPLORER"), style="Pane.TLabel",
                  anchor="w").pack(fill="x")
        self.folder_icon = load_icon(self, "open", size)
        body = ttk.Frame(self, style="Panel.TFrame")
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, show="tree", selectmode="browse",
                                 style="Explorer.Files.Treeview")
        vscroll = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.hscroll = ttk.Scrollbar(body, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=autohide(vscroll),
                            xscrollcommand=autohide(self.hscroll))
        self.tree.grid(row=0, column=0, sticky="nsew")
        vscroll.grid(row=0, column=1, sticky="ns")
        self.hscroll.grid(row=1, column=0, sticky="ew")
        self.hscroll.grid_remove()
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.tree.tag_configure("root", font=app.explorer_bold)
        # Sem pastas abertas: uma indicação e o botão «Abrir pasta».
        self.empty = ttk.Frame(body, style="Panel.TFrame", padding=(14, 12))
        ttk.Label(self.empty, text=_("No folder open."), style="Hint.TLabel",
                  anchor="w").pack(fill="x")
        open_button = ttk.Button(self.empty, text=" " + _("Open folder"),
                                 image=app.icons["open"], compound="left",
                                 style="Link.TButton",
                                 command=lambda: app.choose_folder(anchor=open_button))
        open_button.pack(anchor="w", pady=(8, 0))
        self.tree.bind("<<TreeviewOpen>>", self._on_open)
        self.tree.bind("<<TreeviewClose>>", lambda e: self.schedule_fit())
        self.tree.bind("<Configure>", lambda e: self.schedule_fit())
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Motion>", self._on_motion)
        self.tree.bind("<Leave>", lambda e: self._hide_tip())
        self.tree.bind("<ButtonPress>", lambda e: self._hide_tip(), add=True)
        self._tip = None
        self._tip_iid = None
        self._tip_id = None
        self.tree.bind("<Double-Button-1>", self._on_activate)
        self.tree.bind("<Return>", self._on_activate)
        self.tree.bind("<Button-3>", self._on_menu)
        self.tree.bind("<Button-2>", self._on_menu)  # macOS
        self.menu = themed_menu(self)
        icons = app.icons
        self.menu.add_command(label=menu_label(_("New file…")), command=app.new_file,
                              image=icons["new"], compound="left")
        self.menu.add_command(label=menu_label(_("New folder…")), command=self.new_folder,
                              image=icons["folder"], compound="left")
        self.menu.add_separator()
        self.menu.add_command(label=menu_label(_("Rename…")), command=self.rename,
                              image=icons["rename"], compound="left")
        self.menu_rename = self.menu.index("end")
        self.menu.add_command(label=menu_label(_("Delete…")), command=self.delete,
                              image=icons["clear"], compound="left")
        self.menu_delete = self.menu.index("end")
        self.menu.add_separator()
        self.menu.add_command(label=menu_label(_("Open folder…")),
                              command=lambda: app.choose_folder(anchor="pointer"),
                              image=icons["open"], compound="left")
        self.menu.add_command(label=menu_label(_("Close folder")), command=self.close_root,
                              image=icons["close"], compound="left")
        self.menu_close = self.menu.index("end")
        self.menu.add_command(label=menu_label(_("Refresh")), command=self.refresh,
                              image=icons["restart"], compound="left")

    def set_roots(self, paths):
        """Mostra estas pastas; as que já estavam abertas mantêm as subpastas abertas."""
        added = [p for p in paths if p not in self.roots]
        self.roots = list(paths)
        open_dirs = self._open_iids() | set(added)
        self.refresh(open_dirs=open_dirs)

    def root_of(self, path):
        """A pasta aberta onde fica ``path`` (ou None)."""
        for root in self.roots:
            if is_inside(path, root):
                return root
        return None

    def close_root(self):
        path = self.selected_path()
        root = self.root_of(path) if path else None
        if root:
            self.app.close_folder(root)

    def _entries(self, folder):
        try:
            names = os.listdir(folder)
        except OSError:
            return []
        result = []
        for name in names:
            if name.startswith(".") or name in HIDDEN_NAMES:
                continue
            full = os.path.join(folder, name)
            result.append((not os.path.isdir(full), name.lower(), name, full))
        result.sort()
        return [(name, full, not is_file) for is_file, _, name, full in result]

    def _fill(self, parent_iid, folder):
        self.tree.delete(*self.tree.get_children(parent_iid))
        for name, full, is_dir in self._entries(folder):
            if is_dir:
                icon = self.icons["folder"]
            elif name.endswith((".py", ".pyw")):
                icon = self.icons["python"]
            else:
                icon = self.icons["file"]
            self.tree.insert(parent_iid, "end", iid=full, text=" " + name,
                             image=icon, values=("dir" if is_dir else "file",))
            if is_dir:
                # Filho provisório: mostra o triângulo até a pasta ser aberta.
                self.tree.insert(full, "end", text="")

    def _on_open(self, event=None):
        iid = self.tree.focus()
        if iid and os.path.isdir(iid):
            self._fill(iid, iid)
        self.schedule_fit()

    def _row_height(self, font):
        return max(font.metrics("linespace"), self.icon_size) + max(4, int(6 * self.app.ui_scale))

    def font_changed(self):
        ttk.Style(self).configure("Explorer.Files.Treeview",
                                  rowheight=self._row_height(self.item_font))
        self._hide_tip()
        self.schedule_fit()

    def schedule_fit(self):
        if self._fit_id is None:
            self._fit_id = self.after_idle(self._fit_width)

    def _fit_width(self):
        """Coluna tão larga como o nome visível mais comprido (sem cortes)."""
        self._fit_id = None
        widest = 0

        def walk(parent, depth):
            nonlocal widest
            for iid in self.tree.get_children(parent):
                text = self.tree.item(iid, "text")
                if not text:
                    continue
                width = ((depth + 1) * self.indent + self.icon_size
                         + self.item_font.measure(text) + 16)
                widest = max(widest, width)
                if self.tree.item(iid, "open"):
                    walk(iid, depth + 1)

        walk("", 0)
        self._widest = widest
        visible = self.tree.winfo_width()
        self.tree.column("#0", minwidth=widest, width=max(widest, visible),
                         stretch=True)

    def _item_width(self, iid):
        depth = 0
        parent = self.tree.parent(iid)
        while parent:
            depth += 1
            parent = self.tree.parent(parent)
        return ((depth + 1) * self.indent + self.icon_size
                + self.item_font.measure(self.tree.item(iid, "text")) + 16)

    def _on_motion(self, event):
        iid = self.tree.identify_row(event.y)
        if iid == self._tip_iid:
            return
        self._hide_tip()
        if not iid or not self.tree.item(iid, "text"):
            return
        # Só para nomes que não cabem na parte visível.
        offset = self.tree.xview()[0] * self.tree.column("#0", "width")
        if self._item_width(iid) - offset <= self.tree.winfo_width():
            return
        self._tip_iid = iid
        self._tip_id = self.after(400, lambda: self._show_tip(iid, event))

    def _show_tip(self, iid, event):
        self._tip_id = None
        bbox = self.tree.bbox(iid)
        if not bbox:
            return
        tip = tk.Toplevel(self)
        tip.wm_overrideredirect(True)
        ttk.Label(tip, text=self.tree.item(iid, "text").strip(), padding=(6, 2),
                  background=THEME["tooltip"], relief="solid", borderwidth=1).pack()
        x = self.tree.winfo_rootx() + event.x + 12
        y = self.tree.winfo_rooty() + bbox[1] + bbox[3] + 2
        tip.wm_geometry(f"+{x}+{y}")
        self._tip = tip

    def _hide_tip(self):
        if self._tip_id is not None:
            self.after_cancel(self._tip_id)
            self._tip_id = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None
        self._tip_iid = None

    def _on_select(self, event=None):
        path = self.selected_path()
        if path:
            root = self.root_of(path)
            if path in self.roots or root is None:
                shown = path
            else:
                shown = os.path.join(os.path.basename(root), os.path.relpath(path, root))
            self.app.set_status(shown)

    def _open_iids(self, parent=""):
        result = set()
        for iid in self.tree.get_children(parent):
            if self.tree.item(iid, "open"):
                result.add(iid)
                result |= self._open_iids(iid)
        return result

    def refresh(self, open_dirs=None):
        if open_dirs is None:
            open_dirs = self._open_iids()
        selection = self.tree.selection()
        self.tree.delete(*self.tree.get_children(""))
        for root in self.roots:
            if not os.path.isdir(root):
                continue
            self.tree.insert("", "end", iid=root, text=" " + (os.path.basename(root) or root),
                             image=self.folder_icon, values=("dir",), tags=("root",))
            self.tree.insert(root, "end", text="")
        if self.tree.get_children(""):
            self.empty.place_forget()
        else:
            self.empty.place(x=0, y=0, relwidth=1, relheight=1)

        def reopen(parent):
            for iid in self.tree.get_children(parent):
                if iid in open_dirs and os.path.isdir(iid):
                    self._fill(iid, iid)
                    self.tree.item(iid, open=True)
                    reopen(iid)

        reopen("")
        self.schedule_fit()
        for iid in selection:
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.see(iid)

    def selected_path(self):
        selection = self.tree.selection()
        return selection[0] if selection else None

    def target_folder(self):
        path = self.selected_path()
        if path is None:
            if self.root_of(self.app.folder):
                return self.app.folder
            return self.roots[0] if self.roots else None
        return path if os.path.isdir(path) else os.path.dirname(path)

    def reveal(self, path):
        """Abre as pastas até ``path`` e seleciona-o."""
        root = self.root_of(path)
        if root is None:
            return
        parents = []
        current = os.path.dirname(path)
        while current and is_inside(current, root) and current != root:
            parents.append(current)
            current = os.path.dirname(current)
        if path != root:
            parents.append(root)
        for folder in reversed(parents):
            if self.tree.exists(folder):
                self._fill(folder, folder)
                self.tree.item(folder, open=True)
        self.schedule_fit()
        if self.tree.exists(path):
            self.tree.selection_set(path)
            self.tree.see(path)

    def open_folder(self, folder, selected=None):
        """Mostra o conteúdo de ``folder`` e seleciona um dos ficheiros."""
        self.reveal(folder)
        if not self.tree.exists(folder):
            return
        self._fill(folder, folder)
        self.tree.item(folder, open=True)
        children = self.tree.get_children(folder)
        if children:
            self.tree.see(children[-1])            # o máximo de ficheiros à vista
        if selected and self.tree.exists(selected):
            self.tree.selection_set(selected)
            self.tree.focus(selected)
        self.tree.see(folder)
        self.schedule_fit()

    def _on_activate(self, event=None):
        path = self.selected_path()
        if path and os.path.isfile(path):
            self.app.open_file(path)
            return "break"

    def _on_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
        else:
            self.tree.selection_remove(*self.tree.selection())
        # As pastas abertas não se mudam de nome nem se eliminam daqui.
        state = "normal" if iid and iid not in self.roots else "disabled"
        self.menu.entryconfigure(self.menu_rename, state=state)
        self.menu.entryconfigure(self.menu_delete, state=state)
        root = self.root_of(iid) if iid else None
        name = (os.path.basename(root) or root) if root else ""
        self.menu.entryconfigure(
            self.menu_close, state="normal" if root else "disabled",
            label=menu_label(_("Close folder \"{name}\"").format(name=name) if root
                             else _("Close folder")))
        self.menu.tk_popup(event.x_root, event.y_root)

    def new_folder(self):
        folder = self.target_folder()
        name = ask_string(self.app.root, _("New folder"), _("Name of the new folder:"),
                          _("folder"))
        if not name:
            return
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"), _("\"{name}\" is not a valid name.").format(name=name),
                                 parent=self.app.root)
            return
        path = os.path.join(folder, name)
        try:
            os.mkdir(path)
        except OSError as exc:
            dialogs.showerror(_("New folder"), str(exc), parent=self.app.root)
            return
        self.refresh()
        self.reveal(path)

    def rename(self):
        path = self.selected_path()
        if not path:
            return
        old = os.path.basename(path)
        name = ask_string(self.app.root, _("Rename"), _("New name:"), old)
        if not name or name == old:
            return
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"), _("\"{name}\" is not a valid name.").format(name=name),
                                 parent=self.app.root)
            return
        new = os.path.join(os.path.dirname(path), name)
        # No Windows, "Prog.py" → "prog.py" é o mesmo ficheiro: pode mudar.
        if os.path.exists(new) and not same_file(path, new):
            dialogs.showerror(_("Rename"), _("\"{name}\" already exists.").format(name=name),
                                 parent=self.app.root)
            return
        with self.app.folder_released(path):
            try:
                os.rename(path, new)
            except OSError as exc:
                dialogs.showerror(_("Rename"), str(exc), parent=self.app.root)
                return
            self.app.paths_renamed(path, new)
        self.refresh()
        self.reveal(new)

    def delete(self):
        path = self.selected_path()
        if not path:
            return
        name = os.path.basename(path)
        is_dir = os.path.isdir(path)
        question = (_("Delete the folder \"{name}\" and everything in it?") if is_dir
                    else _("Delete \"{name}\"?")).format(name=name)
        if not dialogs.askyesno(
                _("Delete"), question + "\n\n" + _("This cannot be undone."),
                icon="warning", parent=self.app.root, yes=_("Delete"), no=_("Cancel"),
                danger=True):
            return
        with self.app.folder_released(path):
            try:
                if is_dir:
                    shutil.rmtree(path)
                else:
                    os.remove(path)
            except OSError as exc:
                dialogs.showerror(_("Delete"), str(exc), parent=self.app.root)
                return
            self.app.paths_deleted(path)
        self.refresh()
