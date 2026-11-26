import ast
import struct
from pathlib import Path


def parse_po(text):
    entries = {}
    ctx = mid = mstr = None
    cur = None

    def flush():
        if mid is not None and mstr is not None:
            key = mid if ctx is None else ctx + "\x04" + mid
            if mstr:
                entries[key] = mstr

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            if not line:
                flush()
                ctx = mid = mstr = cur = None
            continue
        if line.startswith("msgctxt"):
            flush()
            ctx, mid, mstr, cur = ast.literal_eval(line[7:].strip()), None, None, "ctx"
        elif line.startswith("msgid"):
            if mid is not None:
                flush()
                ctx = None
            mid, mstr, cur = ast.literal_eval(line[5:].strip()), None, "id"
        elif line.startswith("msgstr"):
            mstr, cur = ast.literal_eval(line[6:].strip()), "str"
        elif line.startswith('"'):
            part = ast.literal_eval(line)
            if cur == "ctx":
                ctx += part
            elif cur == "id":
                mid += part
            elif cur == "str":
                mstr += part
    flush()
    return entries


def write_mo(entries, path):
    keys = sorted(entries)
    ids = b""
    strs = b""
    offsets = []
    for k in keys:
        kb = k.encode("utf-8")
        vb = entries[k].encode("utf-8")
        offsets.append((len(ids), len(kb), len(strs), len(vb)))
        ids += kb + b"\0"
        strs += vb + b"\0"
    n = len(keys)
    start = 7 * 4 + 16 * n
    kstart = start
    vstart = start + len(ids)
    table_k = b""
    table_v = b""
    for o1, l1, o2, l2 in offsets:
        table_k += struct.pack("<ii", l1, kstart + o1)
        table_v += struct.pack("<ii", l2, vstart + o2)
    header = struct.pack("<Iiiiiii", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 0)
    Path(path).write_bytes(header + table_k + table_v + ids + strs)


def compile_all(root):
    done = []
    for po in Path(root).glob("*/LC_MESSAGES/django.po"):
        entries = parse_po(po.read_text(encoding="utf-8"))
        head = entries.pop("", None)
        entries[""] = head or "Content-Type: text/plain; charset=UTF-8\n"
        write_mo(entries, po.with_suffix(".mo"))
        done.append((str(po.parent.parent.name), len(entries) - 1))
    return done
