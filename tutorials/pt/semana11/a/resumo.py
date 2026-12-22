# 4. Alguns números para descrever muitos.
def media(valores):
  """Devolve a média ou None se não houver valores."""
  if not valores:
    return None
  return sum(valores) / len(valores)
