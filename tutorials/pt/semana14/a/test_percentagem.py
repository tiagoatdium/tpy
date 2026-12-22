# 5. Testes da percentagem do colega.
from catalogo import construir
from percentagem import percentagem


def test_metade_e_um_quarto():
  titulos = ["Sol e mar", "Lua", "Sol, sol e sol", "Rio"]
  indice = construir(titulos)
  assert percentagem(indice, titulos, "sol") == 50
  assert percentagem(indice, titulos, "LUA") == 25
  assert percentagem(indice, titulos, "neve") == 0


def test_uma_casa_decimal():
  titulos = ["Sol", "Lua", "Mar"]
  assert percentagem(construir(titulos), titulos, "mar") == 33.3
