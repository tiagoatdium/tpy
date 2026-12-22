# 8. Versão C.
def arredondar(centimos):
  """Devolve o total arredondado aos 5 cêntimos mais próximos."""
  return (centimos // 5 + centimos % 5 // 3) * 5
