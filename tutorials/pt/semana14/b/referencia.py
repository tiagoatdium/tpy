# Pesquisa sem índice, para confirmar as respostas.
from texto import palavras


def procurar(titulos: list[str], consulta: str) -> list[int]:
  """Faz o mesmo que Indice.pesquisar, mas lê todos os títulos."""
  pedidas = set(palavras(consulta))
  if not pedidas:
    return []
  numeros = []
  for numero, titulo in enumerate(titulos, start=1):
    if pedidas <= set(palavras(titulo)):
      numeros.append(numero)
  return numeros
