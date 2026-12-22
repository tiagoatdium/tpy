# 6. Testes do histórico.
from historico import desfazer, guardar


def test_versao_independente():
  comandos = ["abrir"]
  pilha = []
  guardar(comandos, pilha)
  comandos.append("editar")
  assert pilha == [["abrir"]]


def test_retira_versao():
  pilha = [["abrir"]]
  assert desfazer(pilha) == ["abrir"]
  assert pilha == []
