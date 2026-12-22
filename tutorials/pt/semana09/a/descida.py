# 1. Quem acaba primeiro?
def descer(n):
  if n > 0:
    print(n)
    descer(n - 1)


descer(3)
