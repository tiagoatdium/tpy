# 3. Testes de avanco, em avanco.py.
from random import Random

from avanco import avanco


def test_limites():
  gerador = Random(1)
  for i in range(1000):
    assert 2 <= avanco(gerador) <= 12


def test_saem_todas_as_somas():
  gerador = Random(1)
  somas = [avanco(gerador) for i in range(1000)]
  assert set(somas) == set(range(2, 13))


def test_mesma_semente():
  a = Random(1)
  b = Random(1)
  for i in range(100):
    assert avanco(a) == avanco(b)
