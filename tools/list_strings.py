"""List every literal passed to tr() in the package (used by tests/test_i18n.py and for translators).

    python tools/list_strings.py            # print strings
    python tools/list_strings.py --missing ru   # print strings missing from lang_ru
"""
import ast
import importlib
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "ytdnld"


def tr_strings() -> list[str]:
    out: list[str] = []
    for f in sorted(PKG.rglob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr" and node.args
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                if node.args[0].value not in out:
                    out.append(node.args[0].value)
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(PKG.parent))
    strings = tr_strings()
    if len(sys.argv) == 3 and sys.argv[1] == "--missing":
        table = importlib.import_module(f"ytdnld.lang_{sys.argv[2]}").STRINGS
        strings = [s for s in strings if s not in table]
    for s in strings:
        print(repr(s))
