# 6. Testes de Caminhada, em caminhada.py.
from caminhada import Caminhada


def test_inscrever():
  serra = Caminhada("serra", ["Ana"])
  serra.inscrever("Rui")
  serra.inscrever("Ana")
  assert serra.inscritos == ["Ana", "Rui"]


def test_duas_caminhadas():
  serra = Caminhada("serra", ["Ana"])
  praia = Caminhada("praia", ["Ana"])
  serra.inscrever("Rui")
  assert praia.inscritos == ["Ana"]
