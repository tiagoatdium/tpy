# 7. Testes das reservas.
from mesas import reservar


def test_mesa_nova():
  assert reservar("Ana") == ["Ana"]
