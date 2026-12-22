# 9. Uma figura para cada baleia.
import matplotlib.pyplot as plt

fig, ax = plt.subplots()


def desenhar(nome, minutos):
  """Devolve uma figura com a duração de cada mergulho."""
  ax.plot(range(1, len(minutos) + 1), minutos, marker="o")
  ax.set_title(nome)
  ax.set_xlabel("Mergulho")
  ax.set_ylabel("Duração (min)")
  return fig


if __name__ == "__main__":
  mergulhos = {
    "Alba": [12, 15, 9, 14, 11, 13],
    "Bruma": [30, 34, 31, 29, 33, 35],
    "Coral": [21, 7, 18, 24, 6, 20],
  }
  for nome, minutos in mergulhos.items():
    figura = desenhar(nome, minutos)
    figura.savefig(f"{nome}.png")
