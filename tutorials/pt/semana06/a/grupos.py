# 5. Agrupa os ficheiros de uma pasta pela extensão.
def extensao(ficheiro):
  """Devolve o que está depois do último ponto."""
  return ficheiro[ficheiro.rfind(".") + 1:]


def agrupar_a(ficheiros):
  grupos = {}
  for ficheiro in ficheiros:
    grupos[extensao(ficheiro)] = [ficheiro]
  return grupos


def agrupar_b(ficheiros):
  grupos = dict.fromkeys(["png", "txt"], [])
  for ficheiro in ficheiros:
    grupos[extensao(ficheiro)].append(ficheiro)
  return grupos


if __name__ == "__main__":
  pasta = ["foto.png", "notas.txt", "mapa.png"]
  print("a", agrupar_a(pasta))
  print("b", agrupar_b(pasta))
