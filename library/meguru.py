def boundary(ok, ng, is_ok):
    """判定が一度だけ切り替わる整数区間で、ng に最も近い OK 側の位置を返す。

    両端は判定しないので、配列の外側を番兵にできる。ok > ng でも使える。
    """
    while abs(ok - ng) > 1:
        mid = (ok + ng) // 2
        if is_ok(mid):
            ok = mid
        else:
            ng = mid
    return ok


def last_le(a, key):
    """昇順の a で key 以下の最後の添字を返す。該当なしなら -1。"""
    return boundary(-1, len(a), lambda i: a[i] <= key)


def meguru_bisect(*, a, ok=-1, ng=None, is_ok=None, key=None):
    """以前のコード用。新しく書くときは last_le または boundary を使う。"""
    if ng is None:
        ng = len(a)
    if key is not None:
        return boundary(ok, ng, lambda i: a[i] <= key)
    if is_ok is None:
        raise TypeError("key または is_ok を指定してください")
    return boundary(ok, ng, is_ok)
