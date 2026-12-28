"""VS Code で実行すると、提出用の Python コードを Mac のクリップボードにコピーする。"""

import ast
import subprocess
from pathlib import Path
from textwrap import indent

ROOT = Path(__file__).resolve().parent
LIBRARY_URL = "https://github.com/anchoveta-for-atcoder/atcoder-library"


def uses_library(source):
    """コメントや文字列を除き、提出前に展開が必要な import を検出する。"""
    for node in ast.walk(ast.parse(source, "main.py")):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules = [node.module]
        else:
            continue
        if any(name.split(".")[0] in {"library", "meguru"} for name in modules):
            return True
    return False


def package_sources(names):
    """公開名を調べ、対象のファイルを一度ずつ結合する。"""
    sources = []
    seen = set()
    for path in sorted((ROOT / "library").glob("*.py")):
        if path.name.startswith("_"):
            continue
        source = path.read_text(encoding="utf-8")
        definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        public = {node.name for node in ast.parse(source, str(path)).body
                  if isinstance(node, definitions) and not node.name.startswith("_")}
        if seen & public:
            raise ValueError(f"library 内で名前が重複しています。{sorted(seen & public)}")
        seen.update(public)
        if "*" in names or names & public:
            sources.append(source.rstrip())
    missing = names - seen - {"*"}
    if missing:
        raise ValueError(f"library に見つからない名前があります。{sorted(missing)}")
    return "\n\n\n".join(sources) + "\n"


def build_source():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source, "main.py")
    imports = []
    names = set()
    aliases = []
    use_package = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name == "meguru" for a in node.names):
            if node not in tree.body or len(node.names) != 1:
                raise ValueError("import meguru はファイルの先頭に単独で書いてください。")
            imports.append(node)
            aliases.append(node.names[0].asname or "meguru")
        if isinstance(node, ast.ImportFrom) and node.module in ("library", "library.meguru", "meguru"):
            if node not in tree.body or node.level or any(a.asname for a in node.names):
                raise ValueError("ライブラリはファイルの先頭で別名を付けずに読み込んでください。")
            if node.module == "library":
                use_package = True
            imports.append(node)
            names.update(a.name for a in node.names)
    if not imports:
        return source

    if use_package and aliases:
        raise ValueError("import meguru と from library import の併用はできません。")
    lines = source.splitlines(keepends=True)
    for node in imports:
        for i in range(node.lineno - 1, node.end_lineno):
            if ";" in lines[i]:
                raise ValueError("ライブラリの import は独立した行に書いてください。")
            lines[i] = ""
    first = imports[0].lineno - 1
    if not any(LIBRARY_URL in line and line.lstrip().startswith("#") for line in lines):
        lines.insert(first, f"# Library: {LIBRARY_URL}\n")
        first += 1
    if use_package:
        lines[first] = package_sources(names)
        return "".join(lines)

    library = (ROOT / "library/meguru.py").read_text(encoding="utf-8")
    functions = {f.name: f for f in ast.parse(library).body if isinstance(f, ast.FunctionDef)}
    if not names - {"*"} <= functions.keys():
        raise ValueError("ライブラリにある関数名を指定してください。")
    if "*" in names:
        lines[first] = library.rstrip() + "\n"
        return "".join(lines)
    if aliases:
        # 関数を同じローカルスコープに置き、解答側の同名関数との衝突を防ぐ。
        exports = ", ".join(f"{name}={name}" for name in functions)
        bindings = [f"{name} = {aliases[0]}.{name}" for name in sorted(names)]
        lines[first] = (
            "def _make_meguru():\n"
            "    from types import SimpleNamespace\n\n"
            + indent(library.rstrip(), "    ")
            + f"\n\n    return SimpleNamespace({exports})\n\n\n"
            + " = ".join(aliases) + " = _make_meguru()\n"
            + "".join(line + "\n" for line in bindings)
        )
        return "".join(lines)

    # last_le などが内部で使う関数も含める。
    pending = list(names)
    while pending:
        for node in ast.walk(functions[pending.pop()]):
            if isinstance(node, ast.Name) and node.id in functions and node.id not in names:
                names.add(node.id)
                pending.append(node.id)
    definitions = [ast.get_source_segment(library, f) for name, f in functions.items()
                   if name in names]
    lines[first] = "\n\n\n".join(definitions) + "\n"
    return "".join(lines)


if __name__ == "__main__":
    try:
        code = build_source()
        if not code.strip():
            raise ValueError("main.py が空です。")
        compile(code, "main.py", "exec")
        if uses_library(code):
            raise ValueError("ライブラリの import が残っています。from library import 関数名 の形式を使ってください。")
    except (OSError, ValueError, SyntaxError) as exc:
        raise SystemExit(f"提出コードを作れませんでした。{exc}")

    try:
        subprocess.run(["pbcopy"], input=code.encode("utf-8"), check=True)
    except (OSError, subprocess.CalledProcessError):
        print("コピーできませんでした。以下のコードを手動でコピーしてください。")
        print(code)
    else:
        print("提出コードをコピーしました。AtCoder の提出欄に ⌘V で貼り付けてください。")
