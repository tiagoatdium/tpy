# 5. Testes das filas da sala de cinema.
from cinema import fila


def test_primeiro_lugar():
  assert fila(1) == 1


def test_mudanca_de_fila():
  assert fila(20) == 1


def verifica_filas_de_dez():
  assert fila(10, lugares=10) == 1


def test_fim_da_segunda_fila():
  fila(40) == 2


def test_mudanca_de_fila():
  assert fila(21) == 2


def test_ultimo_lugar_da_sala():
  assert fila(200) == 11
