# 8. Responde a um pedido de levantamento.
def levantar(valor, saldo, falhas):
  """Devolve a resposta do multibanco."""
  if falhas < 3:
    if valor > 0 and valor % 10 == 0:
      if valor < saldo:
        return "aprovado"
      else:
        return "saldo insuficiente"
    else:
      return "valor inválido"
  else:
    return "cartão bloqueado"
