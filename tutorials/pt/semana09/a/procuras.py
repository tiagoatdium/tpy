# 5. Duas formas de procurar um ficheiro.
def tem_a(pasta, nome):
  for filho in pasta:
    if filho == nome or nome in filho:
      return True
  return False


def tem_b(pasta, nome):
  for filho in pasta:
    if isinstance(filho, str):
      if filho == nome:
        return True
    else:
      return tem_b(filho, nome)
  return False
