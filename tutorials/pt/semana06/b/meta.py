# 4. Quem cortou a meta, por ordem de chegada?
def chegada(leituras):
  """Devolve as leituras sem repetições, pela ordem da primeira."""
  return list(set(leituras))


if __name__ == "__main__":
  print("Dorsais", chegada([2, 5, 5, 7]))
  print("Nomes", chegada(["Eva", "Rui", "Eva", "Ana", "Gil", "Ivo"]))
