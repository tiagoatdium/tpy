# 6. Dois relógios medem a pulsação das mesmas pessoas.
import numpy as np


def media(a, b):
  """Devolve a média das duas medições de cada pessoa."""
  return (a + b) / 2


if __name__ == "__main__":
  pulso = np.array([62, 118, 151, 97], dtype=np.uint8)
  peito = np.array([60, 122, 157, 99], dtype=np.uint8)
  print(media(pulso, peito))
