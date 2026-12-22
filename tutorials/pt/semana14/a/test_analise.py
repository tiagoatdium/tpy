# 2. Testes de analise.py, até ao exercício 7.
from analise import contagens
from catalogo import construir


def test_contagens():
  indice = construir(["Passo a passo", "", "A passo de caracol"])
  assert contagens(indice) == {"passo": 2, "a": 2, "de": 1, "caracol": 1}
