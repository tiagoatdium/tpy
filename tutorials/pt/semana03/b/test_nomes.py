# 6. Testes dos nomes de ficheiros.
from nomes import valido


def test_curto_valido():
  assert valido("a.py")


def test_sem_base():
  assert not valido(".py")


def test_espaco():
  assert not valido("meu jogo.py")


def test_oculto():
  assert not valido(".jogo.py")
