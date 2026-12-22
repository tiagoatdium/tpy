# 5. Que lâmpada dura mais?
import matplotlib.pyplot as plt


def desenhar(marcas, horas):
  """Devolve uma figura com a duração de cada marca."""
  fig, ax = plt.subplots()
  ax.bar(marcas, horas)
  ax.set_ylim(980, 1010)
  ax.set_ylabel("Duração (horas)")
  return fig


if __name__ == "__main__":
  figura = desenhar(["Lumi", "Clara", "Astra"], [990, 995, 1005])
  figura.savefig("lampadas.png")
  plt.show()
