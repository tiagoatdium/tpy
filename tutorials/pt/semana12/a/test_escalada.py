# 7. Testes de hora_cheia, em escalada.py.
import numpy as np
from escalada import hora_cheia


def test_dois_dias():
  assert hora_cheia(np.array([[9, 5], [3, 4]])) == 0


def test_uma_hora_muito_cheia():
  assert hora_cheia(np.array([[1, 2, 3], [4, 5, 6], [7, 8, 90]])) == 2
