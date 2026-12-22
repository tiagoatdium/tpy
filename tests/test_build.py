"""Verificar tanto o pacote de desenvolvimento como a distribuição."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from support import ROOT, SOURCE


class DistributionTests(unittest.TestCase):
    def test_up_to_date(self):
        subprocess.run([sys.executable, "tools/build.py", "--check"], cwd=ROOT, check=True)

    def test_source_modules(self):
        # O auxiliar deve arrancar a partir das fontes, mesmo noutra pasta.
        subprocess.run([sys.executable, "-c", """
from src.app import App
from src.backend import Backend
import tempfile
with tempfile.TemporaryDirectory() as folder:
    backend = Backend()
    try:
        backend.start(folder)
        assert backend.events.get(timeout=10)[1]['ev'] == 'hello'
    finally:
        backend.kill()
"""], cwd=ROOT, check=True, timeout=30)

    def test_standalone(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "tpy.pyw"
            script.write_bytes(Path(SOURCE).read_bytes())
            program = Path(folder) / "olá mundo.py"
            program.write_text('print(6 * 7)', encoding="utf-8")
            # -I ignora PYTHONPATH. Não há src/ na pasta de distribuição.
            subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", """
import os, runpy
module = runpy.run_path("tpy.pyw")
backend = module["Backend"]()
try:
    backend.start(os.getcwd(), run_path=os.path.abspath("olá mundo.py"))
    output = []
    while True:
        _, event = backend.events.get(timeout=10)
        if event["ev"] == "out":
            output.append(event["s"])
        if event["ev"] == "ready":
            break
    assert "".join(output).strip() == "42", output
finally:
    backend.kill()
"""], cwd=folder, timeout=30, check=True)
