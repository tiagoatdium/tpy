# Reserva A. Um cartaz com três riscas, vermelha, verde e azul.
import numpy as np

CARTAZ = np.zeros((6, 9, 3), dtype=np.uint8)
CARTAZ[:, 0:3, 0] = 255
CARTAZ[:, 3:6, 1] = 255
CARTAZ[:, 6:9, 2] = 255
