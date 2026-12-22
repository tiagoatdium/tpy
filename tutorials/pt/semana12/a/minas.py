# Reserva A. Um campo minado, em que cada 1 é uma mina.
import numpy as np

CAMPO = np.array([
  [1, 0, 0, 0, 0],
  [0, 0, 1, 1, 0],
  [0, 0, 1, 0, 0],
  [0, 0, 0, 0, 1],
], dtype=np.uint8)
print(CAMPO)
