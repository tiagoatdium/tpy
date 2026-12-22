# 3. Que funções alteram a mochila de quem joga?
def juntar_a(mochila, objeto):
  mochila.append(objeto)
  print("a na função", mochila)


def juntar_b(mochila, objeto):
  mochila = mochila + [objeto]
  print("b na função", mochila)


def juntar_c(mochila, objeto):
  mochila += [objeto]
  print("c na função", mochila)


def subir(nivel):
  nivel += 1
  print("nível na função", nivel)


if __name__ == "__main__":
  mochila = ["corda"]
  nivel = 1
  juntar_a(mochila, "mapa")
  print("a depois", mochila)
  juntar_b(mochila, "remo")
  print("b depois", mochila)
  juntar_c(mochila, "lupa")
  print("c depois", mochila)
  subir(nivel)
  print("nível depois", nivel)
