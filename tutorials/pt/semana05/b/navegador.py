# 9. Os botões Recuar e Avançar de um navegador.
def abrir(nova, atual, anteriores, seguintes):
  """Abre uma página nova. Devolve a página que fica no ecrã."""
  anteriores.append(atual)
  seguintes = []
  return nova


def recuar(atual, anteriores, seguintes):
  """Volta à página anterior, se existir. Devolve a página que fica no ecrã."""
  if not anteriores:
    return atual
  seguintes.append(atual)
  return anteriores.pop()
