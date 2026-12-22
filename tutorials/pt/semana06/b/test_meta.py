# 4. Testes da chegada.
from meta import chegada


def test_dorsal_repetido():
  assert chegada([2, 5, 5, 7]) == [2, 5, 7]


def test_um_so_dorsal():
  assert chegada([9, 9, 9]) == [9]


def test_ninguem_chegou():
  assert chegada([]) == []
