# 7. Testes do índice.
from indice import indexar


def test_duas_linhas():
  assert indexar(["Mar", "sol mar"]) == {"mar": {1, 2}, "sol": {2}}


def test_sem_titulos():
  assert indexar([]) == {}
