# 6. Guarda as versões de uma lista de comandos.
def guardar(comandos, pilha):
  """Põe no topo da pilha uma cópia dos comandos."""
  pilha.append(comandos)


def desfazer(pilha):
  """Retira a última versão guardada e devolve-a. Sem versões, devolve None."""
  return None


if __name__ == "__main__":
  comandos = []
  versoes = []
  for comando in ["abrir", "editar", "gravar"]:
    guardar(comandos, versoes)
    comandos.append(comando)
  print("Versões", versoes)
  print("Anterior", desfazer(versoes))
