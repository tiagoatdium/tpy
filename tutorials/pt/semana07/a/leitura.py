# 3. Em que linha está um título?
from pathlib import Path


def procurar(caminho, titulo):
  """Devolve o número da primeira linha igual ao título ou None."""
  with caminho.open(encoding="utf-8") as f:
    for numero, linha in enumerate(f, start=1):
      if linha == titulo:
        return numero
  return None


if __name__ == "__main__":
  print("Linha", procurar(Path("titulos.txt"), "Índices"))
