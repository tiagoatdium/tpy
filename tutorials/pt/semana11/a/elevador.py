# Reserva B. Em que andar deve esperar o elevador?
from random import Random
from statistics import mean


def distancias(parado, gerador):
  """Devolve as distâncias a 100 chamadas, feitas dos andares 0 a 9."""
  return [abs(gerador.randrange(10) - parado) for i in range(100)]


def diferenca(a, b, semente):
  """Distância média de quem espera no andar a menos a de quem espera em b."""
  gerador = Random(semente)
  return mean(distancias(a, gerador)) - mean(distancias(b, gerador))


if __name__ == "__main__":
  for semente in range(5):
    print(semente, f"{diferenca(3, 4, semente):.2f}")
