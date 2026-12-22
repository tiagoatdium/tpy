"""Ajuda progressiva, consola e expressões de tabelas nas fichas."""

import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch

from support import GuiTestCase, HAVE_DISPLAY, tpy

EXERCISE = """# Segundos

Expressão ____ Resultado ____

<details><summary>Consultar dica</summary>

Um minuto tem `60` segundos.

<details><summary>Ver solução</summary>

```python
>>> 3 * 60 + 20
```

</details>

</details>

| Expressão | Previsão |
| --- | --- |
| `20 - 8 / 2` | |

Qual é o resultado?

___
"""


class DetailsTest(unittest.TestCase):
    def test_answers_unchanged(self):
        before, _, after = EXERCISE.partition("<details>")
        plain = before + after.rsplit("</details>", 1)[1]
        self.assertEqual(tpy.answer_fields(plain), tpy.answer_fields(EXERCISE))
        block = tpy.parse_markdown(EXERCISE)[2]
        self.assertEqual(block[:2], ("details", "Consultar dica"))
        self.assertEqual(block[2][1][:2], ("details", "Ver solução"))
        code = "```html\n<details><summary>x</summary>\nabc\n</details>\n```"
        self.assertEqual(tpy.parse_markdown(code)[0][0], "code")
        malformed = "<details><summary>x</summary>\n\n___\n\n</details>"
        self.assertEqual(len(tpy.answer_fields(malformed)), 1)


class WorksheetHelpTest(GuiTestCase):
    def setUp(self):
        super().setUp()
        source = Path(self.folder) / "origem"
        sheet = source / "semana01" / "a"
        sheet.mkdir(parents=True)
        (sheet / "ficha.md").write_text(EXERCISE, encoding="utf-8")
        (sheet / "main.py").write_text("print(1)\n")
        course = Path(self.folder) / "curso"
        course.mkdir()
        self.app.config["fichas_source"] = str(source)
        self.app.set_course_folder(str(course))
        self.app.show_fichas()
        self.page = self.app.fichas_tab
        self.page.show_ficha("semana01/a")
        self.root.update()

    def test_back_reuses_list_until_refresh(self):
        page = self.page
        t = page.text
        other = Path(page.root_dir) / "semana01" / "b"
        other.mkdir()
        (other / "ficha.md").write_text("# Outra ficha\n", encoding="utf-8")
        page._answers_boxes[0].insert("1.0", "200")
        self.root.update()
        with patch.object(tpy, "list_fichas", wraps=tpy.list_fichas) as scan, \
                patch.object(page, "_started", wraps=page._started) as started:
            page.back_button.invoke()
            scan.assert_not_called()
            started.assert_called_once_with(self.app.course_folder(), "semana01/a")
        self.assertTrue(t.tag_ranges("done"))
        page.refresh_button.invoke()
        self.assertIn("Outra ficha", t.get("1.0", "end"))
        self.root.update()
        x, y, w, h = t.bbox(t.tag_ranges("go0")[0])
        for event in ("<Motion>", "<Button-1>", "<ButtonRelease-1>"):
            t.event_generate(event, x=x + 1, y=y + h // 2)
        self.assertEqual(page.current, "semana01/a")
        self.assertEqual(page._answers_boxes[0].get("1.0", "end-1c"), "200")

    def test_back_releases_fields_and_bindings(self):
        t = self.page.text
        commands = len(t._tclCommands)
        for visit in range(3):
            entry = next(c for c in t.winfo_children() if isinstance(c, tpy.tk.Entry))
            self.page.back_button.invoke()
            self.assertFalse(entry._var.trace_info())
            self.assertEqual(set(t.children.values()), set(t.winfo_children()))
            self.assertEqual(len(t._tclCommands), commands)
            self.page.show_ficha("semana01/a")

    def test_start_repeatedly(self):
        for _ in range(2):
            self.page.start_button.invoke()
            self.wait(lambda: self.app.state == "idle")
            self.assertTrue(self.console_text().endswith("\n>>> "))
            self.assertNotIn(">>> \n>>> ", self.console_text())
        self.app.console._set_input("2 + 3")
        self.page.start()
        self.assertTrue(self.console_text().endswith("\n>>> 2 + 3"))
        self.app.console._on_return(None)
        self.wait(lambda: self.app.state == "idle")
        self.assertTrue(self.console_text().endswith("5\n>>> "))

    def test_hint_then_solution(self):
        t = self.page.text
        hint, solution = [c for c in t.winfo_children()
                          if isinstance(c, tpy.ttk.Button) and c.cget("text").startswith("+ ")]
        box = self.page._answers_boxes[0]
        box.insert("1.0", "um rascunho")

        def visible():
            return t.tk.call(t._w, "get", "-displaychars", "1.0", "end")

        self.assertNotIn("Um minuto", visible())
        self.assertNotIn("3 * 60", visible())
        self.assertFalse(solution.winfo_ismapped())
        hint.invoke()
        self.root.update()
        self.assertIn("Um minuto", visible())
        self.assertTrue(solution.winfo_ismapped())
        self.assertNotIn("3 * 60", visible())
        solution.invoke()
        self.root.update()
        self.assertIn("3 * 60", visible())
        self.assertEqual(self.app.console._input_text(), "")
        hint.invoke()
        self.root.update()
        self.assertNotIn("3 * 60", visible())
        self.assertNotIn("Um minuto", visible())
        self.assertFalse(solution.winfo_ismapped())
        self.assertEqual(box.get("1.0", "end-1c"), "um rascunho")
        self.page.show_ficha("semana01/a")
        self.assertNotIn("Um minuto", visible())

    def test_table_expression_click_and_selection(self):
        grid = self.page._tables[0][0]
        self.page.text.see(grid)
        self.root.update()
        cell = grid.grid_slaves(row=1, column=0)[0]
        x, y, _, h = cell.bbox("1.2")
        y += h // 2
        for seq in ("<Motion>", "<Button-1>", "<ButtonRelease-1>"):
            cell.event_generate(seq, x=x + 1, y=y)
        self.root.update()
        self.assertEqual(self.app.console._input_text(), "20 - 8 / 2")
        self.assertEqual(self.app.state, "idle")
        self.app.console._set_input("rascunho")
        cell.event_generate("<Button-1>", x=x, y=y)
        end = cell.bbox("1.8")[0]
        cell.event_generate("<B1-Motion>", x=end, y=y)
        cell.event_generate("<ButtonRelease-1>", x=end, y=y)
        self.root.update()
        self.assertTrue(cell.tag_ranges("sel"))
        self.assertEqual(self.app.console._input_text(), "rascunho")


@unittest.skipUnless(HAVE_DISPLAY and sys.platform.startswith("linux"), "precisa do fontconfig")
class FontLookupTest(unittest.TestCase):
    """Cada campo começa com a letra por omissão do Tk. Se mais nada a usar, o Tk
    procura-a outra vez entre todas as letras instaladas, em cada campo."""

    PROGRAM = textwrap.dedent("""
        import os, sys, tkinter as tk
        from pathlib import Path
        from support import tpy
        folder, rows = Path(sys.argv[1]), int(sys.argv[2])
        sheet = folder / "fichas" / "s"
        sheet.mkdir(parents=True)
        (sheet / "ficha.md").write_text("# F\\n\\n| `a` | b |\\n| --- | --- |\\n"
                                        + "| `1` | |\\n" * rows + "\\n___\\n\\n" * rows)
        os.environ["TPY_CONFIG"] = str(folder / "config.json")
        os.environ["TPY_FICHAS"] = str(folder / "fichas")
        tpy.data_dir = lambda: str(folder)
        root = tk.Tk()
        app = tpy.App(root, folder=str(folder))
        app.show_fichas()
        app.fichas_tab.show_ficha("s")
        root.update()
        assert len(app.fichas_tab._answers_boxes) == rows
        app.shutdown()
    """)

    def lookups(self, rows):
        """Procuras de letras para abrir uma ficha com ``rows`` linhas e caixas."""
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, "-c", self.PROGRAM, folder, str(rows)], capture_output=True,
                timeout=60, cwd=os.path.dirname(os.path.abspath(__file__)),
                env={**os.environ, "FC_DEBUG": "1", "PYTHONPATH": os.path.dirname(
                    os.path.abspath(__file__))})
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace")[-2000:])
        return result.stdout.count(b"Sort Pattern")

    def test_fields_do_not_search_fonts_again(self):
        few, many = self.lookups(1), self.lookups(20)
        if not few:
            self.skipTest("o Tk não usa o fontconfig")
        self.assertEqual(many, few)
