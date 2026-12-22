# 2. Testes de Barco, em barco.py.
import pytest
from barco import Barco


def test_passar():
  a = Barco(10)
  b = Barco(4)
  a.entrar(8)
  a.passar(b, 4)
  assert (a.pessoas, b.pessoas) == (4, 4)


def test_sem_lugares():
  a = Barco(10)
  b = Barco(4)
  a.entrar(8)
  with pytest.raises(ValueError, match="lugares"):
    a.passar(b, 5)
