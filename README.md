# AtCoder Library for Python

AtCoder の問題を解くための個人用 Python ライブラリと、サンプルのテスト・提出準備に使うツールをまとめています。

## ライブラリ

[めぐる式二分探索](library/meguru.py) では、次の関数を使えます。

| 関数 | 戻り値 |
| --- | --- |
| `boundary(ok, ng, is_ok)` | 判定が一度だけ切り替わる整数区間で、NG 側に最も近い OK の位置 |
| `last_le(a, key)` | 昇順の配列で `key` 以下の最後の添字。該当なしなら `-1` |
| `meguru_bisect(...)` | 旧版との互換用。条件を満たす側の境界位置 |

```python
from library import last_le

scores = [10, 20, 20, 40]
print(last_le(scores, 20))  # 2
```

## 開発用ツール

| ファイル | 用途 |
| --- | --- |
| [test.py](test.py) / [test_cpython.py](test_cpython.py) | PyPy / CPython でサンプルを実行し、出力・時間・メモリを確認 |
| [debug.py](debug.py) | ▶ で入力例を1つ選び、`main.py` の出力をそのまま表示。番号を直接指定する場合は `python3 debug.py 2` |
| [prepare.py](prepare.py) | 解答とライブラリを提出用の Python コードにまとめる |
| [clear.py](clear.py) | 確認後に解答とサンプルを消去し、テスト設定を初期化 |

自作ライブラリを使って全ケースが AC になると、提出コードをコピーするか確認します。`y` で `prepare.py` を実行し、Enter だけならコピーせずに終了します。

テスト用の仮想環境は、プロジェクト直下で `pypy3 -m venv .venv-pypy` または `python3 -m venv .venv-cpython` で作成します。
