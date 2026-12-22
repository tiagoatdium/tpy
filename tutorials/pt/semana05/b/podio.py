# 5. Resultados de uma corrida, em segundos.
def podio(tempos):
  """Devolve uma lista nova com os três melhores tempos."""
  tempos.sort()
  return tempos[:3]


if __name__ == "__main__":
  nomes = ["Ana", "Rui", "Eva", "Gil"]
  tempos = [52, 48, 55, 50]
  print("Pódio", podio(tempos))
  for nome, tempo in zip(nomes, tempos):
    print(nome, tempo)
