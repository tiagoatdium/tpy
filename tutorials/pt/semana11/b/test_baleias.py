# 9. Testes de desenhar, em baleias.py.
from baleias import desenhar


def test_uma_baleia():
  figura = desenhar("Alba", [12, 15, 9])
  ax = figura.axes[0]
  assert ax.get_title() == "Alba"
  assert list(ax.lines[0].get_xdata()) == [1, 2, 3]
  assert list(ax.lines[0].get_ydata()) == [12, 15, 9]
