# Reserva A. Substituições numa equipa.
def substituir(equipa, sai, entra):
  """Devolve uma lista nova em que uma pessoa ocupa o lugar de outra."""
  if sai not in equipa:
    return equipa
  nova = equipa[:]
  nova[nova.index(sai)] = entra
  return nova
