# 6. Nomes de ficheiros do repositório da turma.
def valido(nome):
  """Diz se o nome cumpre as três regras."""
  return nome[0] != "." and " " not in nome and ".py" in nome
