# 8. Que quiosque vende mais gelados?
import matplotlib.pyplot as plt


def desenhar(dias, praia, serra):
  """Devolve uma figura com os gelados vendidos em dois quiosques."""
  fig, eixos = plt.subplots(1, 2)
  eixos[0].plot(dias, praia, marker="o")
  eixos[0].set_title("Praia")
  eixos[0].set_ylabel("Gelados por dia")
  eixos[1].plot(dias, serra, marker="o")
  eixos[1].set_title("Serra")
  return fig


if __name__ == "__main__":
  dias = ["seg", "ter", "qua", "qui", "sex"]
  figura = desenhar(dias, [210, 260, 300, 380, 350], [21, 26, 30, 38, 35])
  figura.savefig("quiosques.png")
  plt.show()
