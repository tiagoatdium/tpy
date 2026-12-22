# 2. O ficheiro está na pasta?
from pathlib import Path

caminho = Path("semana07/a/titulos.txt")
print("Existe?", caminho.exists())
