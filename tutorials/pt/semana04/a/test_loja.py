# 8. Testes do maior lucro.
from loja import melhor_lucro


def test_sem_despesas():
  assert melhor_lucro(0) == 100


def test_com_despesas():
  assert melhor_lucro(30) == 70


def test_sem_lucro():
  assert melhor_lucro(100) == 0
