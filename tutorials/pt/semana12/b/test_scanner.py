# 5. Testes de nivelar, em scanner.py.
import numpy as np
import pytest
from scanner import nivelar


def test_tres_linhas():
  a = np.array([[1, 2, 3], [3, 2, 1], [2, 2, 2]])
  np.testing.assert_array_equal(nivelar(a), [[-1, 0, 1], [1, 0, -1], [0, 0, 0]])


def test_media_zero():
  a = np.array([[10, 90, 20], [70, 200, 30], [5, 15, 250]], dtype=np.uint8)
  b = nivelar(a)
  assert b.shape == a.shape
  assert b.mean() == pytest.approx(0)
