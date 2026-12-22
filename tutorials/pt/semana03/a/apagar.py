# 6. Pede confirmação antes de apagar um ficheiro.
def confirma(resposta):
  """Diz se a resposta autoriza a apagar o ficheiro."""
  if resposta == "s" or "sim":
    return True
  else:
    return False


if __name__ == "__main__":
  if confirma(input("Apagar o ficheiro (s/n)? ")):
    print("Ficheiro apagado")
  else:
    print("Ficheiro guardado")
