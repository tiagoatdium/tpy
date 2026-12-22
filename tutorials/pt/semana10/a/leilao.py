# 2. Quem vai à frente em cada leilão?
def licitar(leilao, nome, valor):
  """Regista o lance, se for válido, e diz se o aceitou."""
  if leilao["lances"]:
    valido = valor > leilao["lances"][-1][1]
  else:
    valido = valor >= leilao["minimo"]
  if valido:
    leilao["lances"].append((nome, valor))
  return valido


if __name__ == "__main__":
  quadro = {"peca": "quadro", "minimo": 50, "lances": []}
  relogio = {"peca": "relógio", "lances": []}
  print(licitar(quadro, "Ana", 50))
  print(licitar(quadro, "Rui", 50))
  print(licitar(relogio, "Eva", 80))
