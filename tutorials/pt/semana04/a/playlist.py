# 5. De quantas formas se podem ordenar n canções?
def ordens_a(n):
  total = 0
  for k in range(1, n + 1):
    total = total * k
  return total


def ordens_b(n):
  total = 1
  for k in range(1, n):
    total = total * k
  return total


def ordens_c(n):
  for k in range(1, n + 1):
    total = 1
    total = total * k
  return total


def ordens_d(n):
  total = 1
  for k in range(1, n + 1):
    total = total * k
    return total


if __name__ == "__main__":
  print("a", ordens_a(1), ordens_a(4))
  print("b", ordens_b(1), ordens_b(4))
  print("c", ordens_c(1), ordens_c(4))
  print("d", ordens_d(1), ordens_d(4))
