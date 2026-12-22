"""Contar: quantas vezes correu cada linha (processo auxiliar e margem do editor)."""

import os
import unittest

from support import GuiTestCase, HelperTestCase, tpy, write


class CountHelperTests(HelperTestCase):
    def counts(self, events, name):
        files = next(m for m in events if m["ev"] == "counts")["files"]
        info = files[os.path.join(self.folder, name)]
        return dict(info["counts"]), set(info["lines"])

    def test_loops_and_lines_that_never_ran(self):
        write(self.folder, "ajuda.py", """\
            def dobro(x):
                return 2 * x
            """)
        path = write(self.folder, "prog.py", """\
            from ajuda import dobro

            def nunca():
                return 0

            total = 0
            for i in range(3):
                for j in range(4):
                    total += dobro(j)
            if total < 0:
                print("negativo")
            print(total)
            """)
        events = self.start(run_path=path, count=True)
        self.assertEqual(self.driver.text(events), "36\n")
        counts, lines = self.counts(events, "prog.py")
        self.assertEqual(counts[7], 4)                  # o for corre mais uma vez
        self.assertEqual(counts[8], 3 * 5)
        self.assertEqual(counts[9], 12)
        self.assertNotIn(4, counts)                     # nunca() não foi chamada
        self.assertNotIn(11, counts)
        self.assertTrue({4, 11} <= lines)               # mas podiam ter corrido
        self.assertNotIn(2, lines)                      # uma linha em branco
        # Os ficheiros do aluno importados também contam.
        self.assertEqual(self.counts(events, "ajuda.py")[0][2], 12)
        # A ordem: as contagens chegam depois do fim do programa.
        kinds = [m["ev"] for m in events]
        self.assertLess(kinds.index("finished"), kinds.index("counts"))

    def test_an_error_still_counts_and_a_normal_run_does_not(self):
        path = write(self.folder, "prog.py", """\
            for i in range(5):
                x = 10 // (3 - i)
            """)
        events = self.start(run_path=path, count=True)
        counts, lines = self.counts(events, "prog.py")
        self.assertEqual(counts, {1: 4, 2: 4})          # parou no erro, com i = 3
        self.driver.close()
        events = self.start(run_path=path)
        self.assertNotIn("counts", [m["ev"] for m in events])

    def test_format_count(self):
        tpy.set_language("en")
        try:
            self.assertEqual([tpy.format_count(n) for n in (0, 9999, 12345, 2500000)],
                             ["0", "9999", "12k", "2.5M"])
        finally:
            tpy.set_language("pt")
        self.assertEqual(tpy.format_count(2500000), "2,5M")


class CountGuiTests(GuiTestCase):
    def test_count_shows_in_the_margin_until_the_file_changes(self):
        app = self.app
        path = self.write("c.py", "total = 0\nfor i in range(10):\n    total += i\n"
                                  "if total < 0:\n    print('nunca')\nprint(total)\n")
        tab = app.open_file(path)
        app.count_current()
        self.wait(lambda: tab.counts and app.state == "idle")
        self.assertEqual(tab.counts, {1: 1, 2: 11, 3: 10, 4: 1, 5: 0, 6: 1})
        self.root.update()
        texts = [tab.gutter.itemcget(i, "text") for i in tab.gutter.find_withtag("count")]
        self.assertEqual(texts, ["1", "11", "10", "1", "0", "1"])
        self.assertIn("A linha 2 foi a que mais correu: 11 vezes", self.console_text())
        self.assertIn("Contar  ", self.console_text())
        # Ao escrever, as linhas mudam de sítio: as contagens saem.
        tab.text.insert("1.0", "# olá\n")
        self.root.update()
        self.assertIsNone(tab.counts)
        self.assertEqual(tab.gutter.find_withtag("count"), ())
        # Executar (sem contar) também as tira.
        app.count_current()
        self.wait(lambda: tab.counts and app.state == "idle")
        app.run_current()
        self.wait(lambda: app.state == "idle" and tab.counts is None)


if __name__ == "__main__":
    unittest.main()
