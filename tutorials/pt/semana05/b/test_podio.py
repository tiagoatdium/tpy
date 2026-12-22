# 5. Testes do pódio.
from podio import podio

tempos = [52, 48, 55, 50]


def test_tres_melhores():
  assert podio(tempos) == [48, 50, 52]


def test_nao_altera():
  antes = tempos[:]
  podio(tempos)
  assert tempos == antes
