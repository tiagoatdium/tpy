# 7. Testes da triagem.
from triagem import atender, nomes


def test_urgencias_diferentes():
  chegada = [
    {"nome": "Ivo", "urgência": 3},
    {"nome": "Eva", "urgência": 1},
    {"nome": "Rui", "urgência": 2},
  ]
  assert nomes(atender(chegada)) == ["Eva", "Rui", "Ivo"]


def test_empate():
  chegada = [
    {"nome": "Rui", "urgência": 1},
    {"nome": "Ivo", "urgência": 2},
    {"nome": "Eva", "urgência": 2},
  ]
  assert nomes(atender(chegada)) == ["Rui", "Ivo", "Eva"]
