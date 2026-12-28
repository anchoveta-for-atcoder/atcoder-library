"""VS Code の実行ボタンから入力例を1つ選び、main.py の出力をそのまま表示する。"""

import argparse
import subprocess
import sys

from test import ROOT, SOLUTION, TEST_DIR, find_interpreter, has_sample_data


def choose_input(case):
    inputs = {p.stem: p for p in sorted(TEST_DIR.glob("*.in"))
              if p.is_file() and has_sample_data(p)}
    if not inputs:
        sys.exit("入力例がありません。tests/1.in に入力を貼ってください。")

    interactive = case is None
    if interactive:
        print("入力例  " + "  ".join(p.name for p in inputs.values()), file=sys.stderr)
    while True:
        if interactive:
            print("入力例の番号または名前（Enter で中止）> ", end="", file=sys.stderr, flush=True)
            case = sys.stdin.readline().strip()
            if not case:
                return None
        name = case.removesuffix(".in")
        if name in inputs:
            return inputs[name]
        print(f"入力例がないか空です  {case}", file=sys.stderr)
        if not interactive:
            sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", help="入力例の番号または名前（例 2、2.in）")
    parser.add_argument("--cpython", action="store_true", help="CPython で実行（通常は PyPy）")
    args = parser.parse_args()
    path = choose_input(args.case)
    if path is None:
        return 0
    executable = find_interpreter("CPython" if args.cpython else "PyPy")
    with path.open("rb") as source:
        return subprocess.call([executable, "-u", SOLUTION], cwd=ROOT, stdin=source)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except OSError as exc:
        sys.exit(f"実行できませんでした  {exc}")
