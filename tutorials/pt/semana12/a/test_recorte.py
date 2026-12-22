# 4. Testes de recortar, em recorte.py.
import numpy as np
from recorte import recortar

A = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype=np.uint8)


def test_uma_linha():
  b = recortar(A, 0, 0, 1, 3)
  np.testing.assert_array_equal(b, [[1, 2, 3]])


def test_duas_linhas():
  b = recortar(A, 1, 0, 2, 3)
  np.testing.assert_array_equal(b, [[4, 5, 6], [7, 8, 9]])


def test_tipo():
  assert recortar(A, 0, 0, 3, 3).dtype == A.dtype
