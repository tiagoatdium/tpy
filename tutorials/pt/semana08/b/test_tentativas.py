# 4. Os mesmos testes servem para as três tentativas.
from pesquisa import linear
from tentativas import binaria_a, binaria_b, binaria_c

binaria = binaria_a


def test_no_meio():
  assert binaria([1, 3, 5, 7, 9], 5) == 2


def test_primeiro():
  assert binaria([1, 3, 5, 7, 9], 1) == 0


def test_ausente():
  assert binaria([1, 3, 5, 7, 9], 0) == -1
