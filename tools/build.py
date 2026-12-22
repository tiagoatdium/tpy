"""Gera o ficheiro único a partir dos módulos Python, sem dependências externas."""

import argparse
import ast
import symtable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
OUTPUT = ROOT / "tpy.pyw"

# O auxiliar tem de poder sair antes de importar Tk. Cada módulo usa apenas
# nomes definidos nos anteriores. Os imports da biblioteca padrão ficam no sítio.
MODULES = (
    "constants", "helper", "translations", "i18n", "shortcuts", "backend", "storage",
    "environments", "language", "testing", "formulas", "markdown", "worksheets",
    "icons", "ui", "math_view", "explorer", "editor", "debugger", "memory",
    "console", "help_text", "documents", "worksheet_view", "worksheet_pane", "app", "__main__",
)


def render():
    files = {path.stem for path in SOURCE.glob("*.py")} - {"__init__"}
    if files != set(MODULES):
        raise ValueError(f"Rever a lista MODULES em tools/build.py: {files ^ set(MODULES)}")
    output = ["#!/usr/bin/env python3\n# Gerado por tools/build.py. Editar em src/."]
    owners = {}
    for name in MODULES:
        path = SOURCE / (name + ".py")
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        local_imports = set()
        for node in ast.parse(source, str(path)).body:
            if isinstance(node, ast.ImportFrom) and node.level:
                for item in node.names:
                    local_imports.add(item.name)
                    if node.level != 1 or item.asname or owners.get(item.name) != node.module:
                        raise ValueError(f"{path}:{node.lineno}: import incompatível de {item.name}")
                for i in range(node.lineno - 1, node.end_lineno):
                    lines[i] = ""
        for symbol in symtable.symtable(source, str(path), "exec").get_symbols():
            key = symbol.get_name()
            if key in local_imports:
                continue
            if symbol.is_assigned() or symbol.is_imported():
                # Vários módulos podem importar o mesmo módulo da biblioteca padrão.
                if key in owners and not symbol.is_imported():
                    raise ValueError(f"{key} definido em {owners[key]} e {name}")
                owners.setdefault(key, name)
        output.append(f"# --- src/{name}.py ---\n" + "".join(lines).strip())
    result = "\n\n\n".join(output) + "\n"
    compile(result, str(OUTPUT), "exec")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verificar sem gravar")
    args = parser.parse_args()
    source = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != source:
            parser.error("tpy.pyw desatualizado. Execute python tools/build.py")
    else:
        OUTPUT.write_bytes(source.encode("utf-8"))


if __name__ == "__main__":
    main()
