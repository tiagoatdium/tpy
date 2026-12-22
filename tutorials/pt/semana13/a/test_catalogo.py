# 3. Testes de catalogo.py, também para o exercício 6.
from catalogo import ler_titulos, palavras


def test_dois_titulos(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Sol e mar\nLua\n", encoding="utf-8")
  assert ler_titulos(p) == ["Sol e mar", "Lua"]


def test_minusculas_e_espacos():
  assert palavras("  Um  DOIS um ") == ["um", "dois", "um"]
  assert palavras("   ") == []
