# 3. Testes da quota.
from quota import classificar


def test_cabe():
  assert classificar(9, 10) == "aceite"


def test_excede():
  assert classificar(11, 10) == "recusado"


def test_tamanho_negativo():
  assert classificar(-1, 10) == "inválido"
