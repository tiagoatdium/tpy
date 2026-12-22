# 9. Procura caracteres repetidos num código de convite.
if __name__ == "__main__":
  codigo = "ABCAB"
  for i in range(len(codigo)):
    for j in range(i + 1, len(codigo)):
      if codigo[i] == codigo[j]:
        print("Iguais nas posições", i, "e", j)
        break
