# Reserva B. Quanta neve havia nos dias sem medição?
import matplotlib.pyplot as plt

NEVE = {3: 40, 4: 55, 5: 52, 9: 20, 11: 35, 12: 60}


def desenhar(medicoes):
  """Devolve uma figura com a altura da neve em cada dia."""
  fig, ax = plt.subplots()
  dias = sorted(medicoes)
  ax.plot(dias, [medicoes[dia] for dia in dias])
  ax.set_xlabel("Dia de janeiro")
  ax.set_ylabel("Neve (cm)")
  return fig


if __name__ == "__main__":
  figura = desenhar(NEVE)
  figura.savefig("neve.png")
  plt.show()
