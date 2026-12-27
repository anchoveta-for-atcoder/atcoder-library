"""python3 test.py で tests/ の入出力例をまとめて検査する。"""

import argparse
import ctypes
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEST_DIR = ROOT / "tests"
SOLUTION = ROOT / "main.py"
MIB = 1024 * 1024
OUTPUT_LIMIT = 16 * MIB  # 手元で大量出力を止めるための目安。各ストリームごと。
TOKEN = re.compile(rb"[^ \t\r\n]+")
MEANING = {
    "AC": "一致", "WA": "出力が違います", "RE": "実行時エラー",
    "TLE": "時間超過", "MLE": "メモリ超過または確保失敗", "OLE": "出力超過（16 MiB）",
}


def options():
    parser = argparse.ArgumentParser(description="main.py を各サンプルで実行します。", allow_abbrev=False)
    parser.add_argument("--cpython", action="store_true", help="解答を CPython で実行（通常は PyPy）")
    parser.add_argument("--clear", action="store_true", help="確認後に main.py と全入出力例の中身を消去")
    parser.add_argument("--time", type=float, default=2, help="制限時間（秒、初期値 2）")
    parser.add_argument("--memory", type=int, default=1024, help="メモリ制限（MiB、初期値 1024）")
    parser.add_argument("--strict", action="store_true", help="空白・末尾の改行も含めて完全一致で比較")
    args = parser.parse_args()
    if not math.isfinite(args.time) or args.time <= 0 or args.memory <= 0:
        parser.error("制限時間とメモリには正の有限の値を指定してください。")
    return args


def clear_files(samples):
    if TEST_DIR.is_symlink():
        sys.exit("tests がリンクのため、消去を中止しました。")
    paths = [SOLUTION, *samples]
    for path in paths:
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            sys.exit(f"消去を中止しました。通常の単独ファイルか確認してください  {path}")

    print("以下のファイルの中身をすべて消去します。元には戻せません。")
    for path in paths:
        print(f"  {path.relative_to(ROOT)}")
    try:
        answer = input("消去しますか？ [y/N] ")
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer.strip().lower() != "y":
        print("消去をキャンセルしました。")
        return 0

    # 全ファイルを書き込み用に開けることを確認してから、中身だけを消す。
    with ExitStack() as stack:
        files = [stack.enter_context(path.open("r+b")) for path in paths]
        for file in files:
            file.truncate(0)
    print(f"{len(paths)} 個のファイルを空にしました。")
    return 0


if sys.platform == "darwin":
    # macOS の proc_taskinfo は先頭に仮想サイズ、次に常駐サイズを持つ。
    proc_pidinfo = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo
    proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                             ctypes.c_void_p, ctypes.c_int]
    PROC_PIDTASKINFO = 4


def current_rss(pid):
    """実行中の常駐メモリをバイトで取得。終了直前などで取得できなければ wait4 に任せる。"""
    if sys.platform == "darwin":
        info = (ctypes.c_uint64 * 12)()  # Darwin の struct proc_taskinfo（96 バイト）
        size = proc_pidinfo(pid, PROC_PIDTASKINFO, 0, info, ctypes.sizeof(info))
        if size == ctypes.sizeof(info):
            return info[1]
    elif sys.platform.startswith("linux"):
        try:
            fields = Path(f"/proc/{pid}/statm").read_text().split()
            if len(fields) >= 2:
                return int(fields[1]) * os.sysconf("SC_PAGE_SIZE")
        except OSError:
            pass
    return 0


def exceeded(peak, elapsed, streams, args):
    if peak > args.memory * MIB:
        return "MLE"
    if any(os.fstat(stream.fileno()).st_size > OUTPUT_LIMIT for stream in streams):
        return "OLE"
    if elapsed > args.time:
        return "TLE"
    return None


def monitor(proc, streams, start, args):
    peak = 0
    limit = None
    while True:
        # wait4 でこのケースだけのピークを取得。短時間で終了した解答も測れる。
        pid, status, usage = os.wait4(proc.pid, os.WNOHANG if limit is None else 0)
        if pid:
            proc.returncode = os.waitstatus_to_exitcode(status)
            break
        peak = max(peak, current_rss(proc.pid))
        limit = exceeded(peak, time.monotonic() - start, streams, args)
        if limit:
            # Popen.kill() の内部で waitpid が呼ばれると wait4 の計測値を失う。
            try:
                os.kill(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            time.sleep(0.003)

    elapsed = max(time.monotonic() - start, usage.ru_utime + usage.ru_stime)
    peak = max(peak, usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024))
    limit = limit or exceeded(peak, elapsed, streams, args)
    return limit, elapsed, peak


def run_case(path, args):
    # 大量の print があってもテスターのメモリにため続けない。
    with path.open("rb") as source, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        start = time.monotonic()
        with subprocess.Popen([args.executable, str(SOLUTION)], cwd=ROOT,
                              stdin=source, stdout=out, stderr=err) as proc:
            try:
                limit, elapsed, peak = monitor(proc, (out, err), start, args)
            finally:
                if proc.returncode is None:
                    proc.kill()
        err.seek(max(0, err.tell() - 4096))
        error = err.read(4096).decode("utf-8", errors="replace").rstrip()
        if not limit and proc.returncode != 0:
            last = error.split("\n")[-1]
            if proc.returncode == 1 and (last == "MemoryError" or last.startswith("MemoryError:")):
                limit = "MLE"
            else:
                limit = "RE"
                if not error:
                    error = f"終了コード {proc.returncode}"
        out.seek(0)
        actual = b"" if limit else out.read(OUTPUT_LIMIT)
    return limit, elapsed, peak, actual, error


def first_wrong_value(expected, actual):
    # str.split() は全角スペースまで区切りとするので、公式の4文字だけを対象にする。
    left = (m[0] for m in TOKEN.finditer(expected))
    right = (m[0] for m in TOKEN.finditer(actual))
    for index, (a, b) in enumerate(zip_longest(left, right), 1):
        if a != b:
            return index, a, b
    return None


def preview(token):
    if token is None:
        return "（なし）"
    value = token[:64].decode("utf-8", errors="backslashreplace")
    return repr(value) + ("…" if len(token) > 64 else "")


def show_difference(expected, actual):
    left = expected.decode("utf-8", errors="backslashreplace")
    right = actual.decode("utf-8", errors="backslashreplace")
    pos = next((i for i, (a, b) in enumerate(zip(left, right)) if a != b),
               min(len(left), len(right)))
    line = left.count("\n", 0, pos) + 1
    column = pos - left.rfind("\n", 0, pos)
    print(f"  文字単位の最初の違いは {line} 行 {column} 列目（· は半角スペース、\\n は改行）")
    for label, value in [("出力例", left), ("実際の出力", right)]:
        start = max(0, pos - 24)
        part = repr(value[start:pos + 48]).replace(" ", "·")
        if not value:
            part = "（出力なし）"
        print(f"  {label}  {'…' if start else ''}{part}{'…' if len(value) > pos + 48 else ''}")


def has_sample_data(path):
    with path.open("rb") as source:
        while chunk := source.read(8192):
            if TOKEN.search(chunk):
                return True
    return False


def main():
    args = options()
    samples = sorted(p for p in TEST_DIR.glob("*") if p.suffix in (".in", ".out"))
    if args.clear:
        return clear_files(samples)
    names = sorted({p.stem for p in samples})
    missing = [TEST_DIR / (name + ext) for name in names for ext in (".in", ".out")
               if not (TEST_DIR / (name + ext)).is_file()]
    if missing:
        for path in missing:
            print(f"ファイルがありません  tests/{path.name}")
        return 1

    # 入出力の両方が空、または空白・改行だけなら解答を起動しない。
    names = [name for name in names
             if any(has_sample_data(TEST_DIR / (name + ext)) for ext in (".in", ".out"))]
    if not names:
        print("実行するケースがありません。tests/1.in と tests/1.out に入出力例を貼ってください。")
        return 0

    runtime = "CPython" if args.cpython else "PyPy"
    args.executable = ROOT / f".venv-{runtime.lower()}" / "bin" / "python"
    if not args.executable.is_file():
        if args.cpython and sys.implementation.name == "cpython":
            args.executable = sys.executable
        else:
            sys.exit(f"{runtime} の仮想環境がありません。README.md の作成手順を確認してください。")
    print(f"実行環境 {runtime}", flush=True)
    mode = "完全一致" if args.strict else "通常"
    print(f"制限 {args.time:g} 秒 / {args.memory} MiB   出力判定 {mode}")
    passed = 0
    for name in names:
        expected = (TEST_DIR / (name + ".out")).read_bytes()
        verdict, elapsed, peak, actual, error = run_case(TEST_DIR / (name + ".in"), args)
        note = ""
        wrong = None
        if not verdict and actual != expected:
            wrong = first_wrong_value(expected, actual)
            if wrong is None:
                verdict = "WA" if args.strict else "AC"
                note = "（空白・改行のみ異なります）"
            else:
                verdict = "WA"
        verdict = verdict or "AC"
        print(f"ケース {name}  {verdict}  {MEANING[verdict]}{note}  "
              f"{elapsed * 1000:.0f} ms  {peak / MIB:.1f} MiB")
        if verdict == "AC":
            passed += 1
        if verdict == "WA" or note:
            if wrong:
                index, a, b = wrong
                print(f"  {index} 番目の値  出力例 {preview(a)} / 実際 {preview(b)}")
            show_difference(expected, actual)
        if verdict == "WA":
            with (TEST_DIR / (name + ".in")).open("rb") as source:
                print(f"  入力  {preview(source.read(65))}")
        if error:
            print(f"  標準エラー出力（末尾）\n{error}")
    print(f"\n結果 {passed}/{len(names)} ケース成功")
    return 0 if passed == len(names) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:
        sys.exit(f"テストを実行できませんでした  {exc}")
