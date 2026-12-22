# 3. Quantas casas avança o peão?
from collections import Counter
from random import Random


def avanco(gerador):
  """Devolve a soma de dois dados de seis faces."""
  return gerador.randint(2, 12)


if __name__ == "__main__":
  gerador = Random(1)
  contagens = Counter([avanco(gerador) for i in range(180)])
  for soma in range(2, 13):
    print(f"{soma:>2} {'#' * contagens[soma]}")
