# 8. Quanto demora suavizar uma imagem com ciclos e sem eles?
from timeit import timeit

import numpy as np
from suave import suavizar, suavizar_rapido

y = np.array([[i] for i in range(200)])
a = (y * np.arange(200) % 256).astype(np.uint8)
for nome, funcao in [("Com ciclos", suavizar), ("Sem ciclos", suavizar_rapido)]:
  tempo = min([timeit(lambda: funcao(a), number=1) for vez in range(5)])
  print(f"{nome} {tempo * 1000:8.2f} ms")
