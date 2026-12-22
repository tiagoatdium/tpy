# 4. Testes do número em binário.
from binario import binario


def test_um_bit():
  assert binario(1) == "1"


def test_cinco():
  assert binario(5) == "101"


def test_sete():
  assert binario(7) == "111"
