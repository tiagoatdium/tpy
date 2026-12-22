# 5 e 6. Testes dos ficheiros.
from ficheiros import ler, resumir


def test_vazio(tmp_path):
  p = tmp_path / "vazio.txt"
  p.write_text("", encoding="utf-8")
  assert ler(p) == []


def test_acentos(tmp_path):
  p = tmp_path / "livros.txt"
  p.write_text("Índices\n\nPython\n", encoding="utf-8")
  assert ler(p) == ["Índices", "", "Python"]


def test_grava_total(tmp_path):
  p = tmp_path / "a.txt"
  p.write_text("a\nb\n", encoding="utf-8")
  saida = tmp_path / "b.txt"
  assert resumir(p, saida)
  assert saida.read_text(encoding="utf-8") == "2"


def test_origem_ausente(tmp_path):
  assert not resumir(tmp_path / "ausente.txt", tmp_path / "b.txt")
