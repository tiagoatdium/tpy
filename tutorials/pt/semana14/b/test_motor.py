# 3. Uma bateria de testes do motor de pesquisa, também para o exercício 4.
from catalogo import construir, ler_titulos
from main import pesquisar_lote
from texto import palavras

TITULOS = ["Sol e mar", "", "Mar de inverno", "Lua, sol e mar"]


def test_palavras():
  assert palavras("SOL, mar e SOL!") == ["sol", "mar", "e", "sol"]


def test_ler_titulos(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Sol\n\n Lua \n", encoding="utf-8")
  assert ler_titulos(p) == ["Sol", "", "Lua"]


def test_uma_palavra():
  assert construir(TITULOS).pesquisar("sol") == [1, 4]


def test_todas_as_palavras():
  indice = construir(TITULOS)
  assert indice.pesquisar("mar sol") == [1, 4]
  assert indice.pesquisar("mar rio") == []


def test_lote():
  indice = construir(TITULOS)
  assert pesquisar_lote(indice, ["lua", "rio", "mar"]) == [[4], [], [1, 3, 4]]
