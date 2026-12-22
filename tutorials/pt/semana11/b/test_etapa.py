# 2. Testes de ler e desenhar, em etapa.py.
from pathlib import Path

import matplotlib.pyplot as plt
from etapa import desenhar, ler


def test_ler():
  kms, altitudes = ler(Path("etapa.csv"))
  assert kms == [0, 12, 30, 45, 58, 80, 104]
  assert len(altitudes) == 7


def test_linha():
  fig = desenhar([0, 5, 9], [100, 300, 200])
  ax = fig.axes[0]
  assert list(ax.lines[0].get_xdata()) == [0, 5, 9]
  assert list(ax.lines[0].get_ydata()) == [100, 300, 200]
  plt.close(fig)


def test_eixos():
  fig = desenhar([0, 5], [100, 300])
  ax = fig.axes[0]
  assert ax.get_xlabel() == "Distância (km)"
  assert ax.get_ylabel() == "Altitude (m)"
  plt.close(fig)
