# 5. Extrai partes de um texto.
def utilizador(endereco):
  """Devolve o que está antes da arroba de um endereço de correio."""
  return endereco[:endereco.find("@")]
