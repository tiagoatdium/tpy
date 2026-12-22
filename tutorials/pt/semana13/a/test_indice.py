# 7. Testes de Indice, da ficha 20. Têm de passar sempre.
from indice import Indice


def test_palavras():
  indice = Indice()
  indice.adicionar(1, "Sol sol")
  indice.adicionar(2, "Lua e sol")
  assert indice.linhas("SOL") == {1, 2}
  assert indice.linhas("lua") == {2}


def test_resultado_independente():
  indice = Indice()
  indice.adicionar(7, "Rio")
  indice.linhas("rio").clear()
  assert indice.linhas("rio") == {7}


def test_dados_sao_uma_copia():
  indice = Indice()
  assert indice.dados == {}
  indice.adicionar(7, "Rio")
  indice.dados.clear()
  assert indice.dados == {"rio": {7}}
  indice.dados["rio"].clear()
  assert indice.dados == {"rio": {7}}


def test_pesquisar():
  indice = Indice()
  indice.adicionar(40, "Sol e mar")
  indice.adicionar(9, "Mar de sol")
  indice.adicionar(3, "Mar de inverno")
  assert indice.pesquisar("SOL mar") == [9, 40]
  assert indice.pesquisar("mar mar") == [3, 9, 40]
  assert indice.pesquisar("mar lua") == []
  assert indice.pesquisar("lua mar") == []


def test_sem_palavras():
  indice = Indice()
  indice.adicionar(1, "Sol")
  assert indice.pesquisar("  ") == []
