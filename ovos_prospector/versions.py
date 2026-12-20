"""Version numbers and ranges (PEP 440, enough of it), with no dependencies – the same rules OVOS Atlas uses."""
import re


def vkey(v):
    m = re.match(r"v?(\d+(?:\.\d+)*)(?:[-_.]?(a|alpha|b|beta|rc|c|dev|post)[-_.]?(\d*))?", str(v or "").strip().lower())
    if not m:
        return None
    rel = tuple(int(x) for x in m.group(1).split("."))[:6]
    rel += (0,) * (6 - len(rel))
    rank = {"dev": -1, "a": 0, "alpha": 0, "b": 1, "beta": 1, "rc": 2, "c": 2, "post": 4}.get(m.group(2), 3)
    return rel + (rank, int(m.group(3) or 0))


def inside(version, spec):
    """Does a version meet a range such as ">=1.0,<2.0"? None when either can't be read."""
    key = vkey(version)
    if key is None:
        return None
    for part in [x.strip() for x in str(spec or "").split(",") if x.strip()]:
        m = re.match(r"(~=|===|==|!=|>=|<=|>|<)\s*(.+)", part)
        if not m:
            return None
        op, raw = m.groups()
        if raw.endswith(".*"):
            want = vkey(raw[:-2])
            n = len(raw[:-2].split("."))
            same = want is not None and key[:n] == want[:n]
            if (op == "==" and not same) or (op == "!=" and same):
                return False
            continue
        want = vkey(raw)
        if want is None:
            return None
        if op == "~=":
            n = max(len(raw.split(".")) - 1, 1)
            if not (key >= want and key[:n] == want[:n]):
                return False
            continue
        if not {"==": key == want, "===": key == want, "!=": key != want, ">=": key >= want,
                "<=": key <= want, ">": key > want, "<": key < want}[op]:
            return False
    return True
