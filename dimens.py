"""List dimen resources (all configs) whose name matches a regex.
usage: python dimens.py app.apk REGEX"""
import re, struct, sys, zipfile
sys.argv, args = sys.argv[:1], sys.argv[1:]
src = open(__file__.replace("dimens.py", "axml_dump.py"), encoding="utf-8-sig").read().split("z = zipfile.ZipFile")[0]
exec(src)
a = zipfile.ZipFile(args[0]).read("resources.arsc")
rx = re.compile(args[1])
UN = ["px", "dp", "sp", "pt", "in", "mm"]
p = 12 + struct.unpack_from("<I", a, 16)[0]
while p < len(a):
    t, h, sz = struct.unpack_from("<HHI", a, p)
    if t == 0x200:
        tso, _, kso = struct.unpack_from("<III", a, p + 268)
        types = pool(a, p + tso); keys = pool(a, p + kso)
        q = p + h
        while q < p + sz:
            ct, ch, cs = struct.unpack_from("<HHI", a, q)
            if ct == 0x201 and types[a[q + 8] - 1] == "dimen":
                flags = a[q + 9]; cnt, est = struct.unpack_from("<II", a, q + 12)
                cfg = a[q + 20:q + 20 + struct.unpack_from("<I", a, q + 20)[0]]
                sw = struct.unpack_from("<H", cfg, 32)[0] if len(cfg) > 33 else 0
                land = cfg[12] if len(cfg) > 12 else 0
                for j in range(cnt):
                    if flags & 1: i, o = struct.unpack_from("<HH", a, q + ch + 4 * j); o *= 4
                    elif flags & 2:
                        o = struct.unpack_from("<H", a, q + ch + 2 * j)[0]
                        if o == 0xFFFF: continue
                        o *= 4
                    else:
                        o = struct.unpack_from("<I", a, q + ch + 4 * j)[0]
                        if o == 0xFFFFFFFF: continue
                    e = q + est + o
                    ef = struct.unpack_from("<H", a, e + 2)[0]
                    if ef & 8:
                        key = struct.unpack_from("<H", a, e)[0]; dt = ef >> 8; d = struct.unpack_from("<I", a, e + 4)[0]
                    else:
                        if ef & 1: continue
                        key = struct.unpack_from("<I", a, e + 4)[0]; dt = a[e + 11]; d = struct.unpack_from("<I", a, e + 12)[0]
                    n = keys[key]
                    if not rx.search(n): continue
                    if dt == 5:
                        m = (d >> 8) * [1, 1/128, 1/32768, 1/8388608][(d >> 4) & 3]
                        v = f"{m:g}{UN[d & 15]}"
                    else: v = f"type{dt}:{d:#x}"
                    print(f"{n:55s} {v:10s} cfg(sw={sw},orient={land},len={len(cfg)})")
            q += cs
    p += sz
