# 4. Testes de contar, em pastas.py.
from pastas import contar


def test_nome():
  assert contar("a") == 1


def test_pasta_vazia():
  assert contar([]) == 0


def test_niveis():
  assert contar([[[["a"]]]]) == 1
