# 3. Testes dos blocos completos.
from blocos import blocos_completos


def test_vazio():
  assert blocos_completos(0) == 0


def test_bloco_exato():
  assert blocos_completos(1024) == 1


def test_um_byte_a_mais():
  assert blocos_completos(1025) == 1
