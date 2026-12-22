# 3 e 8. Testes das contagens.
from frequencias import contar, mais_frequente


def test_contagens():
  assert contar("Um dois UM") == {"um": 2, "dois": 1}


def test_mais_repetida():
  assert mais_frequente("sim não talvez não talvez talvez") == "talvez"


def test_uma_so_palavra():
  assert mais_frequente("Olá") == "olá"


def test_texto_vazio():
  assert mais_frequente("") is None
