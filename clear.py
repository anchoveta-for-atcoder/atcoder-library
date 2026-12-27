"""VS Code の実行ボタンから、確認付きで解答とサンプルを空にする。"""

import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    tester = Path(__file__).resolve().with_name("test.py")
    sys.exit(subprocess.call([sys.executable, str(tester), "--clear"]))
