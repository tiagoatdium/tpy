# 3. Testes de colunas, em sono.py.
from sono import PESSOAS, colunas


def test_ninguem_se_perde():
  sono, falhas = colunas(PESSOAS)
  assert len(sono) == len(PESSOAS)
  assert len(falhas) == len(PESSOAS)


def test_totais():
  sono, falhas = colunas([(8, 3), (4, 15), (6, 8)])
  assert sum(sono) == 18
  assert sum(falhas) == 26


def test_nao_altera():
  pessoas = [(8, 3), (4, 15)]
  colunas(pessoas)
  assert pessoas == [(8, 3), (4, 15)]
