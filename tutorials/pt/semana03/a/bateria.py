# 5. Três versões do aviso de bateria.
def aviso_a(carga):
  if carga <= 50:
    return "média"
  elif carga <= 10:
    return "crítica"
  else:
    return "boa"


def aviso_b(carga):
  aviso = "boa"
  if carga <= 10:
    aviso = "crítica"
  if carga <= 50:
    aviso = "média"
  return aviso


def aviso_c(carga):
  if carga <= 10:
    return "crítica"
  elif carga <= 50:
    return "média"
  elif carga < 100:
    return "boa"


if __name__ == "__main__":
  print(5, aviso_a(5), aviso_b(5), aviso_c(5))
  print(30, aviso_a(30), aviso_b(30), aviso_c(30))
  print(100, aviso_a(100), aviso_b(100), aviso_c(100))
