# 1. O primeiro gráfico.
import matplotlib.pyplot as plt


def desenhar(semanas, sol, sombra):
  """Devolve uma figura com as alturas de dois girassóis."""
  fig, ax = plt.subplots()
  ax.plot(semanas, sol, marker="o", label="Ao sol")
  return fig


if __name__ == "__main__":
  figura = desenhar([1, 2, 4, 7], [8, 20, 61, 140], [7, 12, 25, 48])
  figura.savefig("girassol.png")
  plt.show()
