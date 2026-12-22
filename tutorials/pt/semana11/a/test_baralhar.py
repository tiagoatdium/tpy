# Reserva A. Testes de baralhada, em baralhar.py.
from random import Random

from baralhar import baralhada


def test_mesmos_elementos():
  gerador = Random(1)
  for n in range(20):
    lista = list(range(n))
    assert sorted(baralhada(lista, gerador)) == lista


def test_saem_todas_as_ordens():
  gerador = Random(1)
  ordens = ["".join(baralhada(["a", "b", "c"], gerador)) for i in range(1000)]
  assert len(set(ordens)) == 6
