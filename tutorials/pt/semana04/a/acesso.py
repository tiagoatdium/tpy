# 6. Verifica uma palavra-passe.
def tem_algarismo(palavra):
  """Diz se a palavra-passe contém pelo menos um algarismo."""
  for c in palavra:
    if c.isdigit():
      return True
    else:
      return False
