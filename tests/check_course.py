"""Verifica um ZIP com o curso numa instalação temporária, com Tk."""

import argparse
import os
from pathlib import Path
from statistics import median
import time
import unittest
from unittest.mock import patch

from support import GuiTestCase, HAVE_DISPLAY, tpy


def fields(text):
    for child in text.winfo_children():
        if isinstance(child, (tpy.tk.Entry, tpy.tk.Text)):
            yield child
        elif isinstance(child, tpy.tk.Frame):
            for cell in child.winfo_children():
                if isinstance(cell, tpy.tk.Entry):
                    yield cell


class CourseTest(GuiTestCase):
    def test_course(self):
        root = Path(self.folder)
        source, course = root / "Fichas", root / "Introdução à Programação"
        course.mkdir()
        tpy._unzip_fichas(args.zip.read_bytes(), str(source))
        sheets = tpy.list_fichas(str(source))
        self.assertTrue(sheets, "O ZIP não contém fichas")
        if args.expected is not None:
            self.assertEqual(len(sheets), args.expected)
        self.app.set_course_folder(str(course))
        self.app.config["worksheet_side"] = args.side
        if args.side:
            self.root.geometry("1260x740")
            self.root.update()
        durations = []
        answers = files = 0
        with patch.dict(os.environ, TPY_FICHAS=str(source)), \
                patch.object(tpy, "data_dir", return_value=self.folder):
            self.app.show_fichas()
            page = self.app.fichas_tab
            for rel, title in sheets:
                self.app.show_fichas()
                before = time.perf_counter()
                page.show_ficha(rel)
                self.root.update()
                durations.append(time.perf_counter() - before)
                self.assertEqual(page.current, rel)
                if args.side:
                    self.assertTrue(self.app.worksheet_pane.split, rel)
                    self.assertTrue(page.winfo_ismapped(), rel)
                page.start()
                self.wait(lambda: self.app.state == "idle")
                self.assertTrue((course / rel).is_dir(), rel)
                for name in tpy.ficha_files(str(source / rel)):
                    self.assertEqual((source / rel / name).read_bytes(),
                                     (course / rel / name).read_bytes(), name)
                    files += 1
                values = []
                for i, widget in enumerate(fields(page.text)):
                    values.append(f"Previsão {i}")
                    widget.insert("end", values[-1])
                self.root.update()
                page.show_list()
                self.assertIsNone(page.current)
                page.show_ficha(rel)
                saved = [w.get() if isinstance(w, tpy.tk.Entry) else w.get("1.0", "end-1c")
                         for w in fields(page.text)]
                self.assertEqual(saved, values, title)
                answers += len(saved)
        print(f"{len(sheets)} fichas, {files} ficheiros, {answers} respostas. "
              f"Abertura mediana {median(durations)*1000:.0f} ms, "
              f"máxima {max(durations)*1000:.0f} ms.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--expected", type=int, help="Número de fichas esperado")
    parser.add_argument("--side", action="store_true", help="Abrir a ficha ao lado do editor")
    args = parser.parse_args()
    if not HAVE_DISPLAY:
        parser.error("É necessário um ecrã para o Tk. Em Linux pode usar xvfb-run -a.")
    unittest.main(argv=[__file__])
