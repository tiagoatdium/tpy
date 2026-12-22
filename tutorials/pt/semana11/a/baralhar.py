# Reserva A. Esta forma de baralhar é justa?
from collections import Counter
from random import Random


def baralhada(lista, gerador):
  """Devolve uma lista nova com os mesmos elementos, por uma ordem ao acaso."""
  nova = lista[:]
  for i in range(len(nova)):
    j = gerador.randrange(len(nova))
    nova[i], nova[j] = nova[j], nova[i]
  return nova


if __name__ == "__main__":
  gerador = Random(1)
  ordens = ["".join(baralhada(["a", "b", "c"], gerador)) for i in range(6000)]
  for ordem, vezes in sorted(Counter(ordens).items()):
    print(ordem, vezes)
