"""tpy — um editor de Python simples para quem está a aprender.

Abrir com duplo clique (Windows) ou com ``python tpy.pyw``.

O mesmo ficheiro tem duas partes:

* o processo auxiliar (``python tpy.pyw --helper``), que executa o código dos
  estudantes e o interpretador ``>>>``, isolado do editor;
* a interface gráfica (Tkinter): explorador de ficheiros, editor e consola.

O editor e o processo auxiliar comunicam por um único canal stdin/stdout, com
uma mensagem JSON por linha. Usa apenas a biblioteca padrão.
"""

APP_NAME = "tpy"
VERSION = "0.1.0"
GITHUB_USER = "tiagoatdium"
PROJECT_URL = f"https://github.com/{GITHUB_USER}/tpy"
