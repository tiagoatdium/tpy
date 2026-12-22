# 6. Dá um bónus ao jogador.
def com_bonus(pontos):
  extra = 50
  pontos = pontos + extra
  return pontos


pontos = 100
com_bonus(pontos)
print("Pontos do jogador", pontos)
