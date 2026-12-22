# Reserva C. Onde há mais ninhos de tartaruga?
import matplotlib.pyplot as plt


def desenhar(praias, ninhos):
  """Devolve uma figura com um círculo para cada praia."""
  fig, ax = plt.subplots()
  ax.scatter(praias, [1, 1, 1], s=[n ** 2 for n in ninhos])
  ax.margins(0.2)  # Espaço à volta dos círculos.
  ax.set_title("Ninhos de tartaruga em cada praia")
  return fig


if __name__ == "__main__":
  figura = desenhar(["Norte", "Centro", "Sul"], [10, 20, 40])
  figura.savefig("ninhos.png")
  plt.show()
