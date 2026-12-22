# 3. Dormir muda o número de erros?
import matplotlib.pyplot as plt

PESSOAS = [
  (7, 5), (5, 12), (8, 3), (4, 15), (6, 8),
  (9, 4), (6, 10), (8, 5), (5, 10), (7, 7),
]


def colunas(pessoas):
  """Devolve duas listas, com as horas de sono e com os erros."""
  sono = sorted([horas for horas, erros in pessoas])
  falhas = sorted([erros for horas, erros in pessoas])
  return sono, falhas


def desenhar(sono, falhas):
  """Devolve uma figura com os erros de cada pessoa."""
  fig, ax = plt.subplots()
  ax.plot(sono, falhas, marker="o")
  ax.set_xlabel("Sono (horas)")
  ax.set_ylabel("Erros no teste")
  return fig


if __name__ == "__main__":
  sono, falhas = colunas(PESSOAS)
  figura = desenhar(sono, falhas)
  figura.savefig("sono.png")
  plt.show()
