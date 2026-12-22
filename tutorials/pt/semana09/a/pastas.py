# 4. Quantos ficheiros há nesta pasta?
def contar(no):
  """Devolve quantos ficheiros há em no, uma pasta ou um ficheiro."""
  if isinstance(no, str):
    return 1
  total = 0
  # Falta tratar o que está dentro da pasta.
  return total


if __name__ == "__main__":
  raiz = ["a", ["b", []]]
  print(contar(raiz))
