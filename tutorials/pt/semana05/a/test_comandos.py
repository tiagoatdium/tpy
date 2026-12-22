# 3 e 6. Testes do histórico.
from comandos import limpar, posicoes


def test_retira_espacos():
  assert limpar([" abrir", "", "  ", "sair "]) == ["abrir", "sair"]


def test_numeracao():
  assert posicoes(["abrir", "sair"], "sair") == [2]
