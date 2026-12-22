# Sugere palavras do índice para as que não existem.
from indice import Indice
from texto import palavras


def parecidas(a: str, b: str) -> bool:
  """Diz se trocar, juntar ou retirar uma letra transforma a em b."""
  if len(a) == len(b):
    return sum(1 for x, y in zip(a, b) if x != y) == 1
  if len(a) > len(b):
    maior, menor = a, b
  else:
    maior, menor = b, a
  return any(maior[:i] + maior[i + 1:] == menor for i in range(len(maior)))


def sugerir(indice: Indice, consulta: str) -> list[str]:
  """Devolve palavras do índice parecidas com as que não existem."""
  conhecidas = indice.dados
  encontradas = set()
  for pedida in palavras(consulta):
    if pedida not in conhecidas:
      for palavra in conhecidas:
        if parecidas(pedida, palavra):
          encontradas.add(palavra)
  return sorted(encontradas)
