# 3. Testes dos comandos da lâmpada.
from lampada import liga


def test_ligar():
  assert liga("ligar")


def test_outra_palavra():
  assert not liga("apagar")


def test_espacos_nas_pontas():
  assert liga("  ligar ")


def test_maiusculas():
  assert liga("LIGAR")
