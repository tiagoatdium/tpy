# 8. Versão B.
def arredondar(centimos):
  """Devolve o total arredondado aos 5 cêntimos mais próximos."""
  return (centimos % 100 + 2) // 5 * 5
