# 3. Testes de primeiro, em fila.py.
from fila import primeiro


def test_sem_ficheiros():
  assert primeiro([[], [[]]]) is None


def test_um_ficheiro():
  assert primeiro([[], [["a"]]]) == "a"
