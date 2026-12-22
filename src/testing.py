import json
import os
import re

from .backend import python_executable
from .i18n import _, _n
from .language import explain_exception


def is_test_file(path):
    """Ficheiro de testes do pytest (test_*.py ou *_test.py). Aceita caminhos do
    sistema e caminhos relativos com "/" (os ficheiros de uma ficha)."""
    name = re.split(r"[\\/]", path)[-1]
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def pytest_command(test_file=None, python=None, report=False):
    """pytest com o Python do ambiente; -v e tracebacks curtos, para a saída caber no ecrã.

    Com ``report``, carrega o módulo de PYTEST_PLUGIN (ver pytest_report_env)."""
    args = [python or python_executable(), "-m", "pytest", "-v", "--tb=short",
            "-p", "no:cacheprovider"]
    if report:
        args += ["-p", PYTEST_PLUGIN_NAME]
    if test_file:
        args.append(os.path.basename(test_file))
    return args


# Módulo carregado no pytest (-p) para o editor saber o resultado de cada
# teste: escreve um JSON com o nome, o estado, a linha do teste que falhou,
# a linha onde o erro aconteceu (que pode ser no código do estudante) e a
# mensagem. Só usa o que o pytest já calcula para mostrar os erros.
PYTEST_PLUGIN_NAME = "tpy_pytest_report"
PYTEST_PLUGIN = '''\
import json
import os
import re

_results = []
_root = [os.getcwd()]


def pytest_configure(config):
    _root[0] = str(config.rootpath)


def _full(path):
    return os.path.normpath(os.path.join(_root[0], str(path)))


def _place(report):
    longrepr = report.longrepr
    test_file = _full(report.location[0]) if report.location else None
    place = crash = None
    entries = getattr(getattr(longrepr, "reprtraceback", None), "reprentries", [])
    for entry in entries:
        loc = getattr(entry, "reprfileloc", None)
        if loc is not None and _full(loc.path) == test_file:
            place = [test_file, loc.lineno]
    found = getattr(longrepr, "reprcrash", None)
    if found is not None:
        crash = [_full(found.path), found.lineno]
        if place is None:
            place = crash
        if crash[0] == place[0]:
            crash = None
    if place is None and report.location and report.location[1] is not None:
        place = [test_file, report.location[1] + 1]
    return place, crash


def _message(report):
    longrepr = report.longrepr
    if isinstance(longrepr, tuple):
        return str(longrepr[2])
    found = getattr(longrepr, "reprcrash", None)
    if found is not None:
        return found.message
    lines = [line[1:].strip() for line in str(longrepr).splitlines()
             if line.startswith("E ")]
    return lines[-1] if lines else ""


def _add(report, outcome):
    place, crash = _place(report)
    _results.append({"id": report.nodeid, "outcome": outcome, "place": place,
                     "crash": crash,
                     "message": "" if outcome == "passed" else _message(report)})


def pytest_runtest_logreport(report):
    if report.when == "call":
        _add(report, report.outcome)
    elif report.failed:
        _add(report, "error")
    elif report.skipped:
        _add(report, "skipped")


def pytest_collectreport(report):
    if report.failed:
        locations = re.findall(r'File "([^"]+)", line ([0-9]+)', str(report.longrepr))
        crash = None
        if locations:
            path, line = locations[-1]
            crash = [_full(path), int(line)]
        _results.append({"id": report.nodeid, "outcome": "error", "collection": True,
                         "place": [_full(report.nodeid), None] if report.nodeid else None,
                         "crash": crash, "message": _message(report)})


def pytest_sessionfinish(session, exitstatus):
    with open(os.environ["TPY_PYTEST_REPORT"], "w", encoding="utf-8") as f:
        json.dump(_results, f)
'''


def pytest_report_env(folder):
    """Variáveis de ambiente para o pytest carregar PYTEST_PLUGIN e o caminho
    do relatório. ``folder`` é uma pasta temporária, apagada no fim."""
    with open(os.path.join(folder, PYTEST_PLUGIN_NAME + ".py"), "w", encoding="utf-8") as f:
        f.write(PYTEST_PLUGIN)
    paths = [folder] + [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    return {"PYTHONPATH": os.pathsep.join(paths),
            "TPY_PYTEST_REPORT": os.path.join(folder, "report.json")}


def read_pytest_report(path):
    """Resultados escritos por PYTEST_PLUGIN; [] se não existirem."""
    try:
        with open(path, encoding="utf-8") as f:
            results = json.load(f)
    except (OSError, ValueError):
        return []
    return [r for r in results if isinstance(r, dict) and "id" in r]


def describe_failure(message):
    """Linhas curtas a explicar um teste que falhou.

    ``assert media([1, 2]) == 2`` passa a «Obtido: 1.5 (media([1, 2]))» e
    «Esperado: 2». Os outros erros mostram a mensagem e, se houver, a dica
    de explain_exception.
    """
    lines = message.strip().splitlines()
    if not lines:
        return []
    first = re.sub(r"^AssertionError:\s*", "", lines[0])
    m = re.match(r"assert (.+?) == (.+)$", first)
    if m:
        left, right = m.group(1), m.group(2)
        obtained, expected, expr = left, right, None
        for line in lines[1:]:
            w = re.match(r"\s*\+\s+where (.+?) = (.+)$", line)
            if w:
                if w.group(1) == left:
                    expr = w.group(2)
                elif w.group(1) == right:
                    obtained, expected, expr = right, left, w.group(2)
                break
        got = _("Obtained:") + " " + obtained
        if expr:
            got += f"   ({expr})"
        return [got, _("Expected:") + " " + expected]
    if first.startswith("assert "):
        return [first]
    out = [first]
    e = re.match(r"(\w+(?:Error|Exception|Interrupt)): ?(.*)$", first)
    if e:
        info = {"type": e.group(1), "message": e.group(2)}
        n = re.search(r"name '(\w+)' is not defined", e.group(2))
        if n:
            info["name"] = n.group(1)
        tip = explain_exception(info)
        if tip:
            out.append(_("Tip:") + " " + tip)
    return out


_PYTEST_WORDS = {
    "passed": ("{n} passed", "{n} passed"),
    "failed": ("{n} failed", "{n} failed"),
    "error": ("{n} error", "{n} errors"),
    "errors": ("{n} error", "{n} errors"),
    "skipped": ("{n} skipped", "{n} skipped"),
    "xfailed": ("{n} expected failure", "{n} expected failures"),
    "xpassed": ("{n} unexpectedly passed", "{n} unexpectedly passed"),
}


def summarize_pytest(output, code, killed=False, collection=False):
    """Faixa final dos testes: (tipo, texto), com tipo ok, fail ou info."""
    if killed or (code == 2 and "KeyboardInterrupt" in output and not collection):
        return "fail", _("Tests interrupted")
    if collection or (code == 2 and "during collection" in output):
        return "fail", _("Error collecting tests. Check the files above.")
    if code == 2:
        return "fail", _("pytest could not run: see the message above")
    if code == 5:
        return "info", _("No tests found: pytest looks for test_*.py files with "
                         "test_... functions")
    if code in (3, 4):
        return "fail", _("pytest could not run: see the message above")
    parts = []
    passed = 0
    for line in reversed(output.splitlines()):
        found = re.findall(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed)\b", line)
        if found and " in " in line:
            for number, word in found:
                n = int(number)
                if word == "passed":
                    passed += n
                singular, plural = _PYTEST_WORDS[word]
                parts.append(_n(singular, plural, n))
            break
    summary = ", ".join(parts)
    if code == 0:
        if not passed:
            return "info", (_("No tests passed.") + " " + summary).strip()
        return "ok", _("Tests: {summary}").format(summary=summary)
    return "fail", (_("Tests: {summary}").format(summary=summary) if summary
                    else _("The tests failed: see the message above"))
