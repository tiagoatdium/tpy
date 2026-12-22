# 2. O placar de um jogo, guardado em duas listas.
def ganhar(nomes, pontos, nome, valor):
  """Soma pontos a uma pessoa que está no jogo."""
  pontos[nomes.index(nome)] += valor


def sair(nomes, pontos, nome):
  """Retira uma pessoa do jogo."""
  nomes.remove(nome)


if __name__ == "__main__":
  nomes = ["Eva", "Rui", "Ana"]
  pontos = [12, 9, 15]
  sair(nomes, pontos, "Eva")
  ganhar(nomes, pontos, "Ana", 5)
  for nome, valor in zip(nomes, pontos):
    print(nome, valor)
