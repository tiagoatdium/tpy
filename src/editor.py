import bisect
import math
import os
import re

from .backend import RECOVERY_DELAY_MS
from .i18n import _, _n
from .shortcuts import bind_shortcut
from .language import (
    HIGHLIGHT_GROUPS, HIGHLIGHT_MAX_CHARS, INDENT_WIDTH, check_syntax, editor_completions,
    expand_leading_tabs, explain_exception, format_count, highlight_spans,
    mask_strings_and_comments, matching_bracket,
)
from .storage import atomic_write, decode_source, drop_recovery, save_version, write_recovery
from .ui import (
    CONTROL_MASK, COLORS, Completer, THEME, ask_string, autohide, bind_caps_lock, menu_label, themed_menu, tk,
    ttk,
)


# -- editor ----------------------------------------------------------------

class EditorTab(ttk.Frame):
    INDENT = " " * INDENT_WIDTH

    def __init__(self, master, app, path):
        super().__init__(master)
        self.app = app
        self.path = path
        self.saved_text = ""
        self.crlf = False
        self.converted_from = None
        self.kept_disk_version = False
        self.mtime = None
        self.dirty = False
        self._refresh_id = None
        self.is_python = path.lower().endswith((".py", ".pyw"))

        body = ttk.Frame(self, style="Panel.TFrame")
        body.pack(fill="both", expand=True)
        self.text = tk.Text(
            body, wrap="none", undo=True, autoseparators=True, maxundo=-1,
            font=app.font, bg=COLORS["bg"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], insertwidth=2,
            selectbackground=COLORS["select"], selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"], relief="flat",
            borderwidth=0, padx=8, pady=6, highlightthickness=0,
            spacing1=1, spacing3=1)
        self.gutter = tk.Canvas(body, width=40, bg=COLORS["gutter_bg"],
                                highlightthickness=0, borderwidth=0)
        vscroll = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        hscroll = ttk.Scrollbar(body, orient="horizontal", command=self.text.xview)
        self._vscroll = vscroll
        self.text.configure(yscrollcommand=self._on_yscroll,
                            xscrollcommand=autohide(hscroll, steady=True))
        self.gutter.grid(row=0, column=0, sticky="ns")
        self.text.grid(row=0, column=1, sticky="nsew")
        vscroll.grid(row=0, column=2, sticky="ns")
        hscroll.grid(row=1, column=1, sticky="ew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        self.apply_colors()
        self.text.tag_lower("current_line")
        self.text.tag_raise("step_done")
        self.text.tag_raise("step_next")
        self.text.tag_raise("sel")
        self.step_line = None         # passo a passo: a próxima linha a executar
        self.counts = None            # Contar: {linha: vezes}, até à próxima alteração
        self._breakpoint_count = 0
        if self.is_python:
            self.gutter.configure(cursor="hand2")
            self.gutter.bind("<Button-1>", self._on_gutter_click)
            self.gutter.bind("<Button-3>", self._on_gutter_menu)
            self.gutter.bind("<Button-2>", self._on_gutter_menu)
            self.gutter_menu = themed_menu(self)
        self._masked = ""
        self._syntax_id = None
        self._recovery_id = None
        self.has_recovery = False
        self.syntax_error = None      # (linha, mensagem para a barra de estado)

        self._build_find_bar()
        self._bind_keys()
        if self.is_python and app.autocomplete:
            self.completer = Completer(
                app, self.text,
                lambda base, show: show(editor_completions(self.content(), base)))
        self.update_tabs()
        self.load()
        if self.is_python:
            self.set_breakpoints(app.saved_breakpoints(path))

    def apply_colors(self):
        self.text.configure(
            bg=COLORS["bg"], fg=COLORS["fg"], insertbackground=COLORS["fg"],
            selectbackground=COLORS["select"], selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"])
        self.gutter.configure(bg=COLORS["gutter_bg"])
        for _group, tag in HIGHLIGHT_GROUPS:
            self.text.tag_configure(tag, foreground=COLORS[tag])
        self.text.tag_configure("current_line", background=COLORS["current_line"])
        self.text.tag_configure("found", background=COLORS["found"])
        self.text.tag_configure("error_line", background=COLORS["error_line"])
        self.text.tag_configure("bracket", background=COLORS["bracket"])
        self.text.tag_configure("bracket_bad", background=COLORS["bracket_bad"])
        self.text.tag_configure("step_next", background=COLORS["step_next"])
        self.text.tag_configure("step_done", background=COLORS["step_done"])
        try:
            self.text.tag_configure("syntax_error", underline=True,
                                    underlinefg=COLORS["syntax_error"])
        except tk.TclError:   # Tk antigo, sem underlinefg
            self.text.tag_configure("syntax_error", underline=True,
                                    foreground=COLORS["syntax_error"])

    # -- ficheiro --------------------------------------------------------

    def load(self):
        with open(self.path, "rb") as f:
            data = f.read()
        text, encoding = decode_source(data)
        self.crlf = "\r\n" in text
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        shown = expand_leading_tabs(text) if self.is_python else text
        self.tabs_converted = shown != text
        # Ao recarregar do disco, as marcas iriam todas para a linha 1.
        breakpoints = self.breakpoint_lines()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", shown)
        if breakpoints:
            self.set_breakpoints(breakpoints, remember=False)
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.text.mark_set("insert", "1.0")
        self.saved_text = text        # com tabulações convertidas, fica "por guardar"
        self.mtime = self._disk_mtime()
        self._keep_version(text)
        self.converted_from = encoding if encoding != "utf-8" else None
        self.refresh_now()
        self.schedule_syntax_check(delay=50)

    def _disk_mtime(self):
        try:
            return os.path.getmtime(self.path)
        except OSError:
            return None

    def content(self):
        return self.text.get("1.0", "end-1c")

    def save(self):
        text = self.content()
        data = text.replace("\n", "\r\n") if self.crlf else text
        self.kept_disk_version = self._keep_disk_version()
        atomic_write(self.path, data.encode("utf-8"))
        self.saved_text = text
        self.converted_from = None
        self.mtime = self._disk_mtime()
        self._keep_version(text)
        self.refresh_now()
        if self.is_python:
            self.app.remember_breakpoints(self)

    def _keep_disk_version(self):
        """Se o ficheiro mudou no disco desde que foi aberto (e não foi
        recarregado por haver alterações aqui), guarda essa versão no histórico
        antes de a substituir. Devolve True se a guardou."""
        disk = self._disk_mtime()
        if not self.app.keep_history or None in (disk, self.mtime) or disk == self.mtime:
            return False
        try:
            with open(self.path, "rb") as f:
                text = decode_source(f.read())[0]
            save_version(self.path, text.replace("\r\n", "\n").replace("\r", "\n"))
            return True
        except OSError:
            return False

    def _keep_version(self, text):
        """Cópia no histórico local (só se mudou); um erro aqui nunca impede guardar."""
        if not self.app.keep_history:
            return
        try:
            save_version(self.path, text)
        except OSError:
            pass

    def reload_if_changed(self):
        """Recarrega se o ficheiro mudou no disco e não há alterações."""
        mtime = self._disk_mtime()
        if mtime is None or mtime == self.mtime or self.dirty:
            return
        insert = self.text.index("insert")
        top = self.text.yview()[0]
        try:
            self.load()
        except OSError:
            return
        self.text.mark_set("insert", insert)
        self.text.yview_moveto(top)

    # -- aparência -------------------------------------------------------

    def update_tabs(self):
        width = self.app.font.measure(" " * INDENT_WIDTH)
        self.text.configure(tabs=(width,))
        self.schedule_refresh()

    def _on_yscroll(self, first, last):
        self._vscroll.set(first, last)
        self.draw_gutter()

    def destroy(self):
        self.cancel_refresh()
        if self._recovery_id is not None:
            self.after_cancel(self._recovery_id)
            self._recovery_id = None
        super().destroy()

    def _write_recovery(self):
        self._recovery_id = None
        text = self.content()
        if text == self.saved_text:
            self.discard_recovery()
            return
        try:
            write_recovery(self.path, text)
            self.has_recovery = True
        except OSError:
            pass

    def discard_recovery(self):
        drop_recovery(self.path)
        self.has_recovery = False

    def cancel_refresh(self):
        if self._refresh_id is not None:
            try:
                self.after_cancel(self._refresh_id)
            except tk.TclError:
                pass  # já cancelado (App.shutdown cancela todos)
            self._refresh_id = None

    def schedule_refresh(self, delay=120):
        if self._refresh_id is not None:
            self.after_cancel(self._refresh_id)
        self._refresh_id = self.after(delay, self.refresh_now)

    def refresh_now(self):
        self._refresh_id = None
        text = self.content()
        # Um programa noutra codificação fica por guardar: o Python só lê UTF-8,
        # por isso Executar tem de o gravar primeiro.
        dirty = text != self.saved_text or bool(self.is_python and self.converted_from)
        if dirty != self.dirty:
            self.dirty = dirty
            self.app.update_tab_title(self)
            if dirty:
                self.app.step_file_edited(self)
        if dirty and self._recovery_id is None:
            self._recovery_id = self.after(RECOVERY_DELAY_MS, self._write_recovery)
        elif not dirty and self.has_recovery:
            self.discard_recovery()
        if self.is_python:
            self._highlight(text)
            self._masked = mask_strings_and_comments(text)
        self.mark_current_line()
        self.match_brackets()

    def schedule_syntax_check(self, delay=800):
        if not self.is_python:
            return
        if self._syntax_id is not None:
            self.after_cancel(self._syntax_id)
        self._syntax_id = self.after(delay, self.check_syntax)

    def check_syntax(self):
        """Sublinha o erro de sintaxe (sem executar) e explica-o na barra de estado."""
        self._syntax_id = None
        self.text.tag_remove("syntax_error", "1.0", "end")
        result = check_syntax(self.content(), self.path)
        previous = self.syntax_error
        if result is None:
            self.syntax_error = None
            if previous and self.app.current_tab() is self:
                self.app.set_status(_("Ready"))
        else:
            line, start, end, exc = result
            last_col = int(self.text.index(f"{line}.end").split(".")[1])
            start = min(start, max(0, last_col - 1))
            end = max(start + 1, min(end, last_col))
            self.text.tag_add("syntax_error", f"{line}.{start}", f"{line}.{end}")
            tip = explain_exception({"type": type(exc).__name__, "message": exc.msg or ""})
            message = _("Line {line}: {message}").format(line=line, message=tip or exc.msg)
            self.syntax_error = (line, message)
            if self.app.current_tab() is self:
                self.app.set_status(message)
        if previous != self.syntax_error:
            self.draw_gutter()

    def match_brackets(self):
        """Realça o parêntese junto ao cursor e o seu par (a vermelho se não tiver)."""
        self.text.tag_remove("bracket", "1.0", "end")
        self.text.tag_remove("bracket_bad", "1.0", "end")
        if not self.is_python or not self._masked:
            return
        offset = len(self.text.get("1.0", "insert"))
        if offset > len(self._masked):
            return
        found = matching_bracket(self._masked, offset)
        if found is None:
            return
        mine, other = found
        if other is None:
            self.text.tag_add("bracket_bad", f"1.0+{mine}c", f"1.0+{mine + 1}c")
        else:
            for pos in (mine, other):
                self.text.tag_add("bracket", f"1.0+{pos}c", f"1.0+{pos + 1}c")

    def mark_current_line(self):
        self.text.tag_remove("current_line", "1.0", "end")
        if not self.text.tag_ranges("sel"):
            self.text.tag_add("current_line", "insert linestart", "insert lineend+1c")
        self.draw_gutter()

    def _highlight(self, text):
        for _group, tag in HIGHLIGHT_GROUPS:
            self.text.tag_remove(tag, "1.0", "end")
        if len(text) > HIGHLIGHT_MAX_CHARS:
            return
        starts = [0]
        for match in re.finditer("\n", text):
            starts.append(match.end())

        def index(offset):
            line = bisect.bisect_right(starts, offset) - 1
            return f"{line + 1}.{offset - starts[line]}"

        by_tag = {}
        for tag, start, end in highlight_spans(text):
            by_tag.setdefault(tag, []).extend((index(start), index(end)))
        for tag, indexes in by_tag.items():
            self.text.tag_add(tag, *indexes)

    def set_counts(self, counts):
        """Contar: {linha: vezes} na margem, à esquerda dos números (None tira)."""
        if counts != self.counts:
            self.counts = counts
            self.draw_gutter()

    def draw_gutter(self):
        canvas = self.gutter
        canvas.delete("all")
        last_line = int(self.text.index("end-1c").split(".")[0])
        counts = getattr(self, "counts", None) or {}
        most = max(counts.values(), default=0)
        # Contar: uma coluna com as vezes, e uma barra (escala logarítmica:
        # 1, 10 e 100 vêem-se todas).
        count_w = self.app.font.measure(format_count(most)) + 14 if counts else 0
        width = count_w + self.app.font.measure("0" * max(3, len(str(last_line)))) + 22
        if int(canvas.cget("width")) != width:
            canvas.configure(width=width)
        canvas.create_line(width - 1, 0, width - 1, canvas.winfo_height(),
                           fill=COLORS["gutter_line"])
        current_line = self.text.index("insert").split(".")[0]
        breakpoints = set(self.breakpoint_lines())
        index = self.text.index("@0,0")
        while True:
            info = self.text.dlineinfo(index)
            if info is None:
                break
            line = index.split(".")[0]
            current = line == current_line
            if int(line) in counts:
                n = counts[int(line)]
                if n:
                    bar = (count_w - 8) * math.log(n + 1) / math.log(most + 1)
                    canvas.create_rectangle(2, info[1] + 1, 2 + max(3, bar),
                                            info[1] + info[3] - 1,
                                            fill=THEME["accent_soft"], outline="")
                canvas.create_text(count_w - 6, info[1] + 1, anchor="ne",
                                   text=format_count(n), font=self.app.font,
                                   fill=THEME["accent"] if n else COLORS["gutter_fg"],
                                   tags=("count",))
            error = getattr(self, "syntax_error", None)
            if error and str(error[0]) == line:
                r = max(3, self.app.font.metrics("linespace") // 6)
                y = info[1] + info[3] // 2
                canvas.create_oval(count_w + 4, y - r, count_w + 4 + 2 * r, y + r,
                                   fill=COLORS["syntax_error"], outline="")
            number_color = COLORS["gutter_current" if current else "gutter_fg"]
            if int(line) in breakpoints:
                # Ponto de paragem: o número fica numa etiqueta vermelha.
                font = self.app.bold_font
                x1 = width - 5
                x0 = x1 - font.measure(line) - 10
                y0, y1 = info[1] + 1, info[1] + info[3] - 1
                r = min(6, (y1 - y0) // 2)
                canvas.create_polygon(
                    x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
                    x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
                    smooth=True, fill=COLORS["breakpoint"], outline="")
                number_color = COLORS["breakpoint_fg"]
                current = True
            if self.step_line is not None and int(line) == self.step_line:
                h = max(8, self.app.font.metrics("linespace") * 0.55)
                y = info[1] + info[3] / 2
                canvas.create_polygon(count_w + 3, y - h / 2, count_w + 3 + h * 0.8, y,
                                      count_w + 3, y + h / 2,
                                      fill=COLORS["step_arrow"], outline="")
            canvas.create_text(width - 10, info[1] + 1, anchor="ne", text=line,
                               font=self.app.bold_font if current else self.app.font,
                               fill=number_color)
            following = self.text.index(f"{index}+1line linestart")
            if following == self.text.index(f"{index} linestart"):
                break
            index = following

    def goto_line(self, line, mark_error=False):
        self.text.tag_remove("error_line", "1.0", "end")
        self.text.mark_set("insert", f"{line}.0")
        self.text.see("insert")
        if mark_error:
            self.text.tag_add("error_line", f"{line}.0", f"{line}.0+1line")
        self.text.focus_set()

    def clear_error_mark(self):
        self.text.tag_remove("error_line", "1.0", "end")

    # -- passo a passo ---------------------------------------------------

    def show_step(self, line, done=None):
        """Marca a próxima linha a executar e, mais clara, a que acabou de correr."""
        self.text.tag_remove("step_next", "1.0", "end")
        self.text.tag_remove("step_done", "1.0", "end")
        if done is not None and done != line:
            self.text.tag_add("step_done", f"{done}.0", f"{done}.0+1line")
        self.text.tag_add("step_next", f"{line}.0", f"{line}.0+1line")
        self.step_line = line
        self.text.see(f"{line}.0")
        self.draw_gutter()

    def clear_step(self):
        if self.step_line is None and not self.text.tag_ranges("step_done"):
            return
        self.text.tag_remove("step_next", "1.0", "end")
        self.text.tag_remove("step_done", "1.0", "end")
        self.step_line = None
        self.draw_gutter()

    def _breakpoint_marks(self):
        return [m for m in self.text.mark_names() if str(m).startswith("tpy_bp")]

    def breakpoint_lines(self):
        """Linhas com ponto de paragem. São marcas do Text: acompanham a linha
        quando se escrevem ou apagam linhas acima."""
        return sorted({int(self.text.index(m).split(".")[0]) for m in self._breakpoint_marks()})

    def toggle_breakpoint(self, line):
        marks = [m for m in self._breakpoint_marks()
                 if int(self.text.index(m).split(".")[0]) == line]
        for mark in marks:
            self.text.mark_unset(mark)
        if not marks:
            self._breakpoint_count += 1
            self.text.mark_set(f"tpy_bp{self._breakpoint_count}", f"{line}.0")
        self.draw_gutter()
        self.app.remember_breakpoints(self)

    def set_breakpoints(self, lines, remember=True):
        for mark in self._breakpoint_marks():
            self.text.mark_unset(mark)
        last = int(self.text.index("end-1c").split(".")[0])
        for line in sorted(set(lines)):
            if 1 <= line <= last:
                self._breakpoint_count += 1
                self.text.mark_set(f"tpy_bp{self._breakpoint_count}", f"{line}.0")
        self.draw_gutter()
        if remember:
            self.app.remember_breakpoints(self)

    def _on_gutter_menu(self, event):
        """Botão direito na margem: pôr/tirar nesta linha, tirar todos."""
        self.fill_gutter_menu(int(self.text.index(f"@0,{event.y}").split(".")[0]))
        self.gutter_menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def fill_gutter_menu(self, line):
        here = line in self.breakpoint_lines()
        menu = self.gutter_menu
        menu.delete(0, "end")
        label = (_("Remove the breakpoint on line {line}") if here
                 else _("Add a breakpoint on line {line}")).format(line=line)
        menu.add_command(label=menu_label(label), command=lambda: self.toggle_breakpoint(line))
        menu.add_separator()
        menu.add_command(label=menu_label(_("Remove the breakpoints in this file")),
                         command=lambda: self.set_breakpoints([]),
                         state="normal" if self.breakpoint_lines() else "disabled")
        menu.add_command(label=menu_label(_("Remove all breakpoints (all files)")),
                         command=self.app.clear_breakpoints,
                         state="normal" if self.app.has_breakpoints() else "disabled")

    def _on_gutter_click(self, event):
        index = self.text.index(f"@0,{event.y}")
        info = self.text.dlineinfo(index)
        if info is not None and info[1] <= event.y < info[1] + info[3]:
            self.toggle_breakpoint(int(index.split(".")[0]))

    # -- teclas ----------------------------------------------------------

    def _bind_keys(self):
        t = self.text
        t.bind("<<Modified>>", self._on_modified)
        t.bind("<Tab>", self._on_tab)
        t.bind("<Shift-Tab>", self._on_shift_tab)
        t.bind("<ISO_Left_Tab>", self._on_shift_tab)
        t.bind("<Return>", self._on_return)
        t.bind("<KP_Enter>", self._on_return)
        t.bind("<BackSpace>", self._on_backspace)
        bind_shortcut(t, "comment", self._toggle_comment)
        bind_shortcut(t, "select_all", self._select_all)
        bind_shortcut(t, "redo", self._redo)
        t.bind("<Control-Z>", self._redo)
        bind_shortcut(t, "find", self.show_find)
        # Ctrl+H e Ctrl+D apagam caracteres nos bindings do Tk: tratar aqui.
        bind_shortcut(t, "replace", self.show_replace)
        bind_shortcut(t, "duplicate", self._duplicate)
        bind_shortcut(t, "goto", lambda e: self.go_to_line() or "break")
        t.bind("<<Paste>>", self._paste)
        bind_caps_lock(t)
        # Com Caps Lock, Ctrl+Z também chega como «Z» (que com Shift é refazer).
        t.bind("<Control-Lock-Z>", lambda e: t.event_generate("<<Undo>>") or "break")
        t.bind("<Configure>", lambda e: self.draw_gutter())
        t.bind("<KeyRelease>", self._on_cursor_moved)
        t.bind("<ButtonRelease-1>", self._on_cursor_moved)
        self.gutter.bind("<MouseWheel>", lambda e: e.state & CONTROL_MASK or t.event_generate(
            "<MouseWheel>", delta=e.delta))

    def _on_cursor_moved(self, event=None):
        self.mark_current_line()
        self.match_brackets()
        self.app.update_position()

    def _on_modified(self, event=None):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            self.clear_error_mark()
            self.set_counts(None)        # as linhas mudaram de sítio
            self.schedule_refresh()
            self.schedule_syntax_check()

    def _selected_lines(self):
        try:
            first = int(self.text.index("sel.first").split(".")[0])
            last_index = self.text.index("sel.last")
        except tk.TclError:
            return None
        last = int(last_index.split(".")[0])
        if last_index.endswith(".0") and last > first:
            last -= 1
        return first, last

    def _on_tab(self, event):
        lines = self._selected_lines()
        if lines and lines[0] != lines[1]:
            self._indent_lines(*lines, +1)
            return "break"
        self.text.edit_separator()
        try:
            self.text.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        col = int(self.text.index("insert").split(".")[1])
        self.text.insert("insert", " " * (INDENT_WIDTH - col % INDENT_WIDTH))
        self.text.edit_separator()
        return "break"

    def _on_shift_tab(self, event):
        lines = self._selected_lines()
        if lines is None:
            line = int(self.text.index("insert").split(".")[0])
            lines = (line, line)
        self._indent_lines(*lines, -1)
        return "break"

    def _indent_lines(self, first, last, direction):
        self.text.edit_separator()
        for line in range(first, last + 1):
            if direction > 0:
                if self.text.get(f"{line}.0", f"{line}.end").strip():
                    self.text.insert(f"{line}.0", self.INDENT)
            else:
                start = self.text.get(f"{line}.0", f"{line}.{INDENT_WIDTH}")
                spaces = len(start) - len(start.lstrip(" "))
                if spaces:
                    self.text.delete(f"{line}.0", f"{line}.{spaces}")
        self.text.edit_separator()
        self.text.tag_add("sel", f"{first}.0", f"{last}.end")

    def _on_return(self, event):
        t = self.text
        t.edit_separator()
        try:
            t.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        before = t.get("insert linestart", "insert")
        indent = before[:len(before) - len(before.lstrip(" \t"))]
        stripped = before.strip()
        if stripped.endswith(":") and not stripped.startswith("#"):
            indent += self.INDENT
        elif re.match(r"(return|pass|break|continue|raise)\b", stripped):
            # Um bloco colado pode ter quatro espaços. Voltar ao nível
            # exterior real, sem deixar o cursor a meio de dois níveis.
            for line in reversed(t.get("1.0", "insert linestart").splitlines()):
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                outer = line[:len(line) - len(line.lstrip())]
                if len(outer) < len(indent) and line.split("#", 1)[0].rstrip().endswith(":"):
                    indent = outer
                    break
            else:
                indent = indent[:-INDENT_WIDTH]
        # Retirar espaços à direita do cursor (como os outros editores).
        after = t.get("insert", "insert lineend")
        spaces = len(after) - len(after.lstrip(" "))
        if spaces:
            t.delete("insert", f"insert+{spaces}c")
        t.insert("insert", "\n" + indent)
        t.see("insert")
        t.edit_separator()
        return "break"

    def _on_backspace(self, event):
        t = self.text
        if t.tag_ranges("sel"):
            return None
        before = t.get("insert linestart", "insert")
        if before and not before.strip(" "):
            remove = len(before) % INDENT_WIDTH or INDENT_WIDTH
            t.delete(f"insert-{remove}c", "insert")
            return "break"
        return None

    def _toggle_comment(self, event=None):
        lines = self._selected_lines()
        if lines is None:
            line = int(self.text.index("insert").split(".")[0])
            lines = (line, line)
        first, last = lines
        contents = [self.text.get(f"{n}.0", f"{n}.end") for n in range(first, last + 1)]
        filled = [c for c in contents if c.strip()]
        if not filled:
            return "break"
        uncomment = all(c.lstrip().startswith("#") for c in filled)
        column = min(len(c) - len(c.lstrip()) for c in filled)
        self.text.edit_separator()
        for n, c in zip(range(first, last + 1), contents):
            if not c.strip():
                continue
            if uncomment:
                pos = c.index("#")
                width = 2 if c[pos + 1:pos + 2] == " " else 1
                self.text.delete(f"{n}.{pos}", f"{n}.{pos + width}")
            else:
                self.text.insert(f"{n}.{column}", "# ")
        self.text.edit_separator()
        return "break"

    def _select_all(self, event=None):
        self.text.tag_add("sel", "1.0", "end-1c")
        self.text.mark_set("insert", "end-1c")
        return "break"

    def _redo(self, event=None):
        try:
            self.text.edit_redo()
        except tk.TclError:
            pass
        return "break"

    # -- procurar --------------------------------------------------------

    def _build_find_bar(self):
        self.find_bar = ttk.Frame(self, padding=(6, 3))
        find_row = ttk.Frame(self.find_bar)
        find_row.pack(fill="x")
        width = max(len(_("Find:")), len(_("Replace with:"))) + 1
        ttk.Label(find_row, text=_("Find:"), width=width).pack(side="left")
        self.find_var = tk.StringVar()
        entry = ttk.Entry(find_row, textvariable=self.find_var, width=30)
        entry.pack(side="left", padx=4)
        ttk.Button(find_row, text=_("Next"), command=self.find_next).pack(side="left")
        ttk.Button(find_row, text=_("Close"), command=self.hide_find).pack(side="left", padx=4)
        self.find_info = ttk.Label(find_row, text="")
        self.find_info.pack(side="left", padx=6)
        entry.bind("<Return>", lambda e: self.find_next())
        entry.bind("<Escape>", lambda e: self.hide_find())
        self.find_var.trace_add("write", lambda *a: self._mark_matches())
        self.find_entry = entry
        # Segunda linha (Ctrl+H): substituir
        self.replace_row = ttk.Frame(self.find_bar)
        ttk.Label(self.replace_row, text=_("Replace with:"), width=width).pack(side="left")
        self.replace_var = tk.StringVar()
        self.replace_entry = ttk.Entry(self.replace_row, textvariable=self.replace_var, width=30)
        self.replace_entry.pack(side="left", padx=4)
        ttk.Button(self.replace_row, text=_("Replace"), command=self.replace_one).pack(side="left")
        ttk.Button(self.replace_row, text=_("Replace all"), command=self.replace_all).pack(
            side="left", padx=4)
        self.replace_entry.bind("<Return>", lambda e: self.replace_one())
        self.replace_entry.bind("<Escape>", lambda e: self.hide_find())

    def show_replace(self, event=None):
        self.replace_row.pack(fill="x", pady=(3, 0))
        return self.show_find(keep_replace=True)

    def show_find(self, event=None, keep_replace=False):
        if not keep_replace:
            self.replace_row.pack_forget()
        self.find_bar.pack(side="bottom", fill="x")
        try:
            selected = self.text.get("sel.first", "sel.last")
            if selected and "\n" not in selected:
                self.find_var.set(selected)
        except tk.TclError:
            pass
        self.find_entry.focus_set()
        self.find_entry.select_range(0, "end")
        return "break"

    def _undo_group(self):
        """Contexto: as alterações lá dentro desfazem-se com um só Ctrl+Z.

        Com autoseparators, o Tk cria um ponto de desfazer sempre que se
        alterna entre apagar e inserir; aqui fica desligado temporariamente.
        """
        import contextlib
        text = self.text

        @contextlib.contextmanager
        def group():
            text.edit_separator()
            text.configure(autoseparators=False)
            try:
                yield
            finally:
                text.configure(autoseparators=True)
                text.edit_separator()
        return group()

    def replace_one(self):
        """Substitui a ocorrência selecionada e passa à seguinte."""
        needle = self.find_var.get()
        if not needle:
            return
        try:
            selected = self.text.get("sel.first", "sel.last")
        except tk.TclError:
            selected = ""
        if selected.lower() == needle.lower():
            with self._undo_group():
                start = self.text.index("sel.first")
                self.text.delete("sel.first", "sel.last")
                self.text.insert(start, self.replace_var.get())
                self.text.mark_set("insert", f"{start}+{len(self.replace_var.get())}c")
        self.find_next()

    def replace_all(self):
        needle = self.find_var.get()
        if not needle:
            return
        replacement = self.replace_var.get()
        count = 0
        with self._undo_group():
            start = "1.0"
            while True:
                pos = self.text.search(needle, start, "end", nocase=True)
                if not pos:
                    break
                self.text.delete(pos, f"{pos}+{len(needle)}c")
                self.text.insert(pos, replacement)
                start = f"{pos}+{len(replacement)}c"
                count += 1
        self._mark_matches()
        self.app.set_status(_n("{n} replacement", "{n} replacements", count))

    def go_to_line(self):
        last = int(self.text.index("end-1c").split(".")[0])
        answer = ask_string(self.app.root, _("Go to line"),
                            _("Line number (1–{count}):").format(count=last), "")
        if answer and answer.strip().isdigit():
            self.goto_line(max(1, min(last, int(answer))))

    def _duplicate(self, event=None):
        """Ctrl+D: duplica a seleção ou a linha atual."""
        t = self.text
        with self._undo_group():
            try:
                first, last = t.index("sel.first"), t.index("sel.last")
                selected = t.get(first, last)
                t.insert(last, selected)
                t.tag_remove("sel", "1.0", "end")
                t.tag_add("sel", last, f"{last}+{len(selected)}c")
            except tk.TclError:
                line = t.get("insert linestart", "insert lineend")
                column = t.index("insert").split(".")[1]
                t.insert("insert lineend", "\n" + line)
                t.mark_set("insert", f"insert+1line linestart+{column}c")
        t.see("insert")
        return "break"

    def _paste(self, event=None):
        """Colar com as tabulações da indentação trocadas por espaços."""
        try:
            pasted = self.text.clipboard_get()
        except tk.TclError:
            return None
        if not self.is_python or "\t" not in pasted:
            return None
        left, right = self.text.tag_ranges("sel") or ("insert", "insert")
        converted = expand_leading_tabs(pasted, prefix=self.text.get("1.0", left),
                                        suffix=self.text.get(right, "end-1c"))
        if converted == pasted:
            return None          # colar normal do Tk
        with self._undo_group():
            try:
                self.text.delete("sel.first", "sel.last")
            except tk.TclError:
                pass
            self.text.insert("insert", converted)
        self.text.see("insert")
        return "break"

    def hide_find(self):
        self.find_bar.pack_forget()
        self.text.tag_remove("found", "1.0", "end")
        self.text.focus_set()

    def _mark_matches(self):
        self.text.tag_remove("found", "1.0", "end")
        needle = self.find_var.get()
        count = 0
        if needle:
            start = "1.0"
            while True:
                pos = self.text.search(needle, start, "end", nocase=True)
                if not pos:
                    break
                end = f"{pos}+{len(needle)}c"
                self.text.tag_add("found", pos, end)
                start = end
                count += 1
        self.find_info.configure(
            text="" if not needle else _n("{n} match", "{n} matches", count))
        return count

    def find_next(self):
        needle = self.find_var.get()
        if not needle:
            return
        self._mark_matches()
        pos = self.text.search(needle, "insert+1c", "end", nocase=True)
        if not pos:
            pos = self.text.search(needle, "1.0", "end", nocase=True)
        if pos:
            end = f"{pos}+{len(needle)}c"
            self.text.tag_remove("sel", "1.0", "end")
            self.text.tag_add("sel", pos, end)
            self.text.mark_set("insert", pos)
            self.text.see(pos)
