# Reserva C. Troca a última ocorrência de um texto.
def trocar_ultimo(texto, antigo, novo):
  """Devolve o texto com a última ocorrência de antigo trocada por novo."""
  posicao = texto.rfind(antigo)
  return texto[:posicao] + novo + texto[posicao + 1:]
