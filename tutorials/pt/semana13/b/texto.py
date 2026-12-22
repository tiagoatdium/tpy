# Diz o que é uma palavra.


def palavras(texto: str) -> list[str]:
  """Devolve as palavras em minúsculas, só com letras e algarismos.

  Qualquer outro caráter separa palavras. Mantém a ordem e as repetições.
  """
  limpo = ""
  for c in texto.lower():
    if c.isalnum():
      limpo += c
    else:
      limpo += " "
  return limpo.split()
