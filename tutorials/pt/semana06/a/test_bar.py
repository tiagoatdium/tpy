# 4. Testes do bar.
from bar import conta, disponiveis

precos = {"sumo": 2, "bolo": 1, "sopa": 3}


def test_produto_repetido():
  assert conta(["sumo", "bolo", "bolo"], precos) == 4


def test_pedido_vazio():
  assert conta([], precos) == 0


def test_nada_esgotado():
  assert disponiveis(precos, []) == precos
