# 7. Guarda um jogo para o continuar noutro dia
import json
from pathlib import Path


def guardar(jogo, caminho):
  """Grava o jogo em JSON."""
  with caminho.open("w", encoding="utf-8") as f:
    json.dump(jogo, f)


def carregar(caminho):
  """Devolve o jogo gravado."""
  with caminho.open(encoding="utf-8") as f:
    return json.load(f)


if __name__ == "__main__":
  jogo = {
    "casa": (4, 2),
    "portas": {1: "aberta", 12: "fechada"},
    "chaves": {"latão", "prata"},
  }
  guardar(jogo, Path("jogo.json"))
  print(carregar(Path("jogo.json")))
