# Reserva A. Por que ordem aparecem as letras?
def dividir(texto):
  try:
    print("A")
    n = int(texto)
    print("B")
  except ValueError:
    print("C")
    return 0
  else:
    print("D")
    return 100 // n
  finally:
    print("E")
