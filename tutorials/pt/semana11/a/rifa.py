# 2. Quem ganha os prémios da rifa?
from random import Random


def vencedor(nomes, gerador):
  """Devolve um dos nomes. Todos têm a mesma probabilidade."""
  return nomes[gerador.randint(0, len(nomes))]


def ordem(nomes, gerador):
  """Devolve uma lista nova com os nomes por uma ordem ao acaso."""
  return gerador.shuffle(nomes)


def premiados(nomes, quantos, semente):
  """Devolve uma lista com pessoas premiadas, todas diferentes."""
  lista = []
  for i in range(quantos):
    gerador = Random(semente)
    lista.append(gerador.choice(nomes))
  return lista


if __name__ == "__main__":
  nomes = ["Ana", "Rui", "Eva", "Gil"]
  gerador = Random(3)
  print("Vencedor", vencedor(nomes, gerador))
  print("Ordem", ordem(nomes, gerador))
  print("Premiados", premiados(nomes, 3, 3))
