# 6. Testes de media, em relogios.py.
import numpy as np
from relogios import media


def test_em_repouso():
  a = np.array([60, 72, 55], dtype=np.uint8)
  b = np.array([64, 71, 55], dtype=np.uint8)
  np.testing.assert_array_equal(media(a, b), [62, 71.5, 55])


def test_a_caminhar():
  a = np.array([[110, 98], [121, 104]], dtype=np.uint8)
  b = np.array([[112, 100], [119, 104]], dtype=np.uint8)
  np.testing.assert_array_equal(media(a, b), [[111, 99], [120, 104]])


def test_nao_altera():
  a = np.array([80], dtype=np.uint8)
  b = np.array([90], dtype=np.uint8)
  media(a, b)
  assert (a[0], b[0]) == (80, 90)
