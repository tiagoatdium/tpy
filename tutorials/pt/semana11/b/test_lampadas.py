# 5. Testes de desenhar, em lampadas.py.
import matplotlib.pyplot as plt
from lampadas import desenhar


def test_barras():
  fig = desenhar(["Lumi", "Astra"], [990, 1005])
  ax = fig.axes[0]
  assert [barra.get_height() for barra in ax.patches] == [990, 1005]
  assert ax.get_ylabel() == "Duração (horas)"
  plt.close(fig)
