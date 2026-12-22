# Reserva A. Testes das substituições.
from equipa import substituir


def test_troca():
  assert substituir(["Ana", "Rui"], "Rui", "Eva") == ["Ana", "Eva"]


def test_nao_altera():
  equipa = ["Ana", "Rui"]
  substituir(equipa, "Rui", "Eva")
  assert equipa == ["Ana", "Rui"]


def test_quem_sai_nao_joga():
  assert substituir(["Ana", "Rui"], "Gil", "Eva") == ["Ana", "Rui"]
