# 8. Testes da chuva.
from clima import total_mes


def test_primeiro_mes():
  assert total_mes([[10, 30], [30, 20]], 0) == 40


def test_segundo_mes():
  assert total_mes([[10, 30], [30, 20]], 1) == 50
