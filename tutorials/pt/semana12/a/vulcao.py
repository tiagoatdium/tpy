# 10. A temperatura do chão de um vulcão, em graus, antes e depois.
import numpy as np

ANTES = np.array([
  [40, 41, 43, 40, 39, 38],
  [42, 60, 72, 55, 41, 39],
  [41, 75, 98, 80, 44, 40],
  [40, 52, 70, 61, 42, 38],
], dtype=np.uint8)
DEPOIS = np.array([
  [40, 40, 44, 41, 39, 37],
  [41, 61, 73, 63, 43, 39],
  [42, 74, 99, 95, 58, 41],
  [40, 53, 82, 64, 41, 38],
], dtype=np.uint8)
