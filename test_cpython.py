"""VS Code の実行ボタンから CPython で解答をテストする。"""

import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    tester = Path(__file__).resolve().with_name("test.py")
    sys.exit(subprocess.call([sys.executable, str(tester), "--cpython", *sys.argv[1:]]))
