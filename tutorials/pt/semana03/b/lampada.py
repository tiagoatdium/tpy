# 3. Comandos de uma lâmpada inteligente.
def liga(comando):
  """Diz se o comando é ligar. Ignora maiúsculas e espaços nas pontas."""
  comando.strip()
  comando.lower()
  return "ligar" in comando


if __name__ == "__main__":
  if liga(input("Comando? ")):
    print("Luz acesa")
  else:
    print("Luz apagada")
