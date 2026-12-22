# 7. Escolhe quem aparece em destaque num jogo.
def em_destaque(vitorias, jogos, convite):
  """Diz se a pessoa aparece em destaque."""
  if vitorias / jogos >= 0.5 or convite:
    return True
  else:
    return False
