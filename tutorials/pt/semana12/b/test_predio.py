# 3. Testes de clarear, em predio.py.
import numpy as np
from predio import clarear


def test_rua_escura():
  a = np.array([[0, 30, 90], [12, 60, 145]], dtype=np.uint8)
  b = clarear(a, 40)
  np.testing.assert_array_equal(b, [[40, 70, 130], [52, 100, 185]])
  assert b.dtype == np.uint8


def test_nunca_passa_de_255():
  a = np.array([[10, 200, 255]], dtype=np.uint8)
  assert clarear(a, 100).max() <= 255


def test_original_intacto():
  a = np.array([[10, 20]], dtype=np.uint8)
  clarear(a, 5)
  np.testing.assert_array_equal(a, [[10, 20]])
