# 4. Testes da caixa de correio.
from correio import sem_publicidade


def test_so_publicidade():
  assert sem_publicidade(["PROMO 1"]) == []


def test_publicidade_no_meio():
  assert sem_publicidade(["Olá", "PROMO 1", "Notas"]) == ["Olá", "Notas"]


def test_publicidade_nas_pontas():
  assert sem_publicidade(["PROMO 1", "Olá", "PROMO 2"]) == ["Olá"]


def test_sem_publicidade():
  assert sem_publicidade(["Olá", "Acaba a PROMO"]) == ["Olá", "Acaba a PROMO"]
