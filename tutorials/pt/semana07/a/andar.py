# 7. Quantos andares faltam para o terraço?
try:
  andar = int(input("Andar? "))
except ValueError:
  print("Escreve um número inteiro.")
print("Faltam", 10 - andar, "andares para o terraço")
