# 6. Testes de Avaliacoes, em avaliacoes.py.
import pytest
from avaliacoes import Avaliacoes


def test_juntar():
  a = Avaliacoes()
  a.juntar(5)
  a.juntar(3)
  assert a._notas == [5, 3]


def test_media():
  a = Avaliacoes()
  assert a.media() is None
  for estrelas in [5, 1, 5, 4]:
    a.juntar(estrelas)
  assert a.media() == 3.75
  assert len(a) == 4


def test_quantas():
  a = Avaliacoes()
  a.juntar(5)
  a.juntar(5)
  a.juntar(1)
  assert (a.quantas(5), a.quantas(4), a.quantas(1)) == (2, 0, 1)
  assert a.quantas(0) == 0
  assert a.quantas(6) == 0


def test_recusa():
  a = Avaliacoes()
  for estrelas in [0, 6]:
    with pytest.raises(ValueError):
      a.juntar(estrelas)
  assert len(a) == 0
