# 2. Testes da consola, sem ninguém ao teclado.
from catalogo import construir
from consola import executar


def sessao(teclas, titulos):
  """Devolve o que aparece a quem escreve estas linhas. Gasta a lista teclas."""
  ecra = []
  executar(
    construir(titulos),
    titulos,
    ler=lambda pergunta: teclas.pop(0),
    escrever=ecra.append,
  )
  return "\n".join(ecra)


def test_dois_titulos():
  titulos = ["Sol e mar", "Sol", "Lua"]
  assert sessao(["sol", ""], titulos) == "2 títulos\n1. Sol e mar\n2. Sol"
