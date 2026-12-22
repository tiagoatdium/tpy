# 8. Quantos passos por dia, em média?
from pathlib import Path


def media(caminho):
  """Devolve a média dos passos. O ficheiro tem um número por linha."""
  try:
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    total = 0
    for linha in linhas:
      total += int(lihna)
    return total / len(linhas)
  except:
    print("O ficheiro não existe")


if __name__ == "__main__":
  print("Média", media(Path("passos.txt")))
