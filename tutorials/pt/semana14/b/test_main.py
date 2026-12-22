# 1. Testes de main.py, também para o exercício 6.
from catalogo import construir
from main import pesquisar_lote


def test_ordem_das_consultas():
  indice = construir(["Sol e mar", "Lua", "Mar e sol"])
  assert pesquisar_lote(indice, ["lua", "rio", "sol"]) == [[2], [], [1, 3]]


def test_mesmas_palavras_por_outra_ordem():
  indice = construir(["Sol e mar", "Lua", "Mar e sol"])
  assert pesquisar_lote(indice, ["sol mar", "MAR, sol"]) == [[1, 3], [1, 3]]


def test_lote_vazio():
  assert pesquisar_lote(construir(["Sol"]), []) == []
