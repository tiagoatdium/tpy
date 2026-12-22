# 7. Testes de series e desenhar, em grafico.py.
import matplotlib.pyplot as plt
from grafico import desenhar, series


def test_series(tmp_path):
  p = tmp_path / "m.csv"
  p.write_text("n,linear,binaria\n8,4.5,3\n16,8,4\n", encoding="utf-8")
  assert series(p) == ([8, 16], [4.5, 8], [3, 4])


def test_duas_linhas():
  fig = desenhar([4, 8], [2, 4], [1, 3])
  ax = fig.axes[0]
  assert len(ax.lines) == 2
  assert list(ax.lines[0].get_ydata()) == [2, 4]
  assert list(ax.lines[1].get_ydata()) == [1, 3]
  plt.close(fig)
