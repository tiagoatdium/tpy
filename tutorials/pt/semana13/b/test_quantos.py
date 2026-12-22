# 6. Testes da consola do colega.
from quantos import iniciar


def test_duas_pesquisas(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Sol e mar\nSol\nLua\n", encoding="utf-8")
  teclas = ["sol", "rio", ""]
  ecra = []
  iniciar(p, ler=lambda pergunta: teclas.pop(0), escrever=ecra.append)
  assert ecra == ["sol: 2", "rio: 0"]


def test_so_enter(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Sol\n", encoding="utf-8")
  ecra = []
  iniciar(p, ler=lambda pergunta: "", escrever=ecra.append)
  assert ecra == []
