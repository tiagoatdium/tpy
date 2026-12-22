# 8. Chuva em milímetros. Cada linha é uma cidade e cada coluna um mês.
def total_mes(chuva, mes):
  """Devolve a chuva de todas as cidades num mês."""
  total = 0
  for cidade in range(len(chuva)):
    total += chuva[mes][cidade]
  return total
