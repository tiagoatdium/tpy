# 2. Testes de inverter e aplicar_limiar, em filtros.py.
import numpy as np
from filtros import aplicar_limiar, inverter


def test_extremos():
  a = np.array([[0, 255]], dtype=np.uint8)
  np.testing.assert_array_equal(inverter(a), [[255, 0]])


def test_preto_e_branco():
  a = np.array([[2, 200]], dtype=np.uint8)
  b = aplicar_limiar(a, 128)
  np.testing.assert_array_equal(b, [[0, 255]])
  assert b.dtype == a.dtype
