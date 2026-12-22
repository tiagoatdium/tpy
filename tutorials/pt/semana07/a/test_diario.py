# Reserva B. Testes do diário.
from diario import acrescentar


def test_diario_novo(tmp_path):
  p = tmp_path / "diario.txt"
  acrescentar(p, "seg")
  assert p.read_text(encoding="utf-8") == "seg\n"


def test_duas_linhas(tmp_path):
  p = tmp_path / "diario.txt"
  acrescentar(p, "seg")
  acrescentar(p, "ter")
  assert p.read_text(encoding="utf-8") == "seg\nter\n"
