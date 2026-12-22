# 4. Retira a publicidade de uma caixa de correio.
def sem_publicidade(assuntos):
  """Devolve os assuntos que não começam por PROMO."""
  restantes = assuntos[:]
  for assunto in restantes:
    if assunto.startswith("PROMO"):
      restantes.remove(assunto)
  return restantes


if __name__ == "__main__":
  print(sem_publicidade(["Olá", "PROMO 1", "Notas", "PROMO 2"]))
