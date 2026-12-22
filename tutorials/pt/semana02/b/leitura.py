# 4. Tempo de leitura de um artigo.
def minutos(palavras, ritmo=200):
  """Devolve os minutos de leitura, arredondados para cima."""
  return (palavras + ritmo - 1) // ritmo


palavras = int(input("Palavras do artigo? "))
print(f"Leitura = {minutos(palavras)} min")
