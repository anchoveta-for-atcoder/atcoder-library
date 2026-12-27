"""library 直下の各ファイルで定義した公開関数・クラスをまとめて使う。"""

from importlib import import_module as _import_module
from inspect import isclass as _isclass, isfunction as _isfunction
from pathlib import Path as _Path


def _load():
    exports = {}
    for path in sorted(_Path(__file__).parent.glob("*.py")):
        if path.name.startswith("_"):
            continue
        module = _import_module(f".{path.stem}", __name__)
        for name, obj in vars(module).items():
            if name.startswith("_") or not (_isfunction(obj) or _isclass(obj)):
                continue
            if obj.__module__ != module.__name__:
                continue
            if name in exports:
                raise ImportError(f"library 内で名前が重複しています。{name}")
            exports[name] = obj
    globals().update(exports)
    return list(exports)


__all__ = _load()
