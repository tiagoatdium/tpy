# 6. O que está no ficheiro em cada momento?
from pathlib import Path

p = Path("teste.txt")
p.write_text("um", encoding="utf-8")
f = p.open("w", encoding="utf-8")
print("A", p.read_text(encoding="utf-8"))
f.write("dois")
print("B", p.read_text(encoding="utf-8"))
f.close()
print("C", p.read_text(encoding="utf-8"))
