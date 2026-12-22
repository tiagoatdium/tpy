# 8. Testes da pesquisa.
from pesquisa import pesquisar


def test_duas_palavras():
  assert pesquisar({"sol": {1, 2}, "mar": {2, 3}}, "mar sol") == [2]


def test_maiusculas_e_ordem():
  assert pesquisar({"sol": {16, 9}}, "SOL") == [9, 16]


def test_palavra_repetida():
  assert pesquisar({"sol": {1, 2}}, "sol sol") == [1, 2]


def test_palavra_ausente():
  assert pesquisar({"sol": {1, 2}}, "sol vento") == []
  assert pesquisar({"sol": {1, 2}}, "vento sol") == []
