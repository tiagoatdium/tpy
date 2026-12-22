# 5. Testes de Indice, em indice.py.
from indice import Indice


def test_palavras():
  indice = Indice()
  indice.adicionar(1, "Sol sol")
  indice.adicionar(2, "Lua e sol")
  assert indice.linhas("SOL") == {1, 2}
  assert indice.linhas("lua") == {2}


def test_dados():
  indice = Indice()
  assert indice.dados == {}
  indice.adicionar(4, "Sol")
  assert indice.dados == {"sol": {4}}


def test_resultado_independente():
  indice = Indice()
  indice.adicionar(7, "Rio")
  indice.linhas("rio").clear()
  assert indice.linhas("rio") == {7}
