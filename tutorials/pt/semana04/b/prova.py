# 8. Calcula a média dos tempos de uma prova.
def ler_tempo():
  """Pede um tempo até receber um inteiro ou fim."""
  resposta = input("Tempo? ")
  while not resposta.isdigit() or resposta != "fim":
    resposta = input("Escreve um inteiro ou fim. ")
  return resposta


if __name__ == "__main__":
  soma = 0
  quantos = 0
  resposta = ""
  while resposta != "fim":
    resposta = ler_tempo()
    soma += int(resposta)
    quantos += 1
  print(f"Média = {soma / quantos:.1f} s")
