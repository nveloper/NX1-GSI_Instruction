"""Dump binary XML from an APK, resolving @0x7f... references to names via resources.arsc.
usage: python axml_dump.py app.apk res/xml/file.xml ..."""
import struct, sys, zipfile

def pool(b, p):
    n, _, fl, ss = struct.unpack_from("<IIII", b, p + 8)
    h = struct.unpack_from("<H", b, p + 2)[0]
    out = []
    for i in range(n):
        q = p + ss + struct.unpack_from("<I", b, p + h + 4 * i)[0]
        if fl & 0x100:
            q += 2 if b[q] & 0x80 else 1
            l = b[q]
            if l & 0x80: l = ((l & 0x7f) << 8) | b[q + 1]; q += 2
            else: q += 1
            out.append(b[q:q + l].decode("utf8", "replace"))
        else:
            l = struct.unpack_from("<H", b, q)[0]
            if l & 0x8000: l = ((l & 0x7fff) << 16) | struct.unpack_from("<H", b, q + 2)[0]; q += 2
            out.append(b[q + 2:q + 2 + 2 * l].decode("utf-16le", "replace"))
    return out

def resnames(a):
    names = {}
    p = 12 + struct.unpack_from("<I", a, 12 + 4)[0]  # skip global pool
    while p < len(a):
        t, h, sz = struct.unpack_from("<HHI", a, p)
        if t == 0x200:
            pid = struct.unpack_from("<I", a, p + 8)[0]
            tso, _, kso = struct.unpack_from("<III", a, p + 268)
            types = pool(a, p + tso); keys = pool(a, p + kso)
            q = p + h
            while q < p + sz:
                ct, ch, cs = struct.unpack_from("<HHI", a, q)
                if ct == 0x201:
                    tid = a[q + 8]; flags = a[q + 9]
                    cnt, est = struct.unpack_from("<II", a, q + 12)
                    for j in range(cnt):
                        if flags & 1:  # sparse: (index, offset/4)
                            i, o = struct.unpack_from("<HH", a, q + ch + 4 * j); o *= 4
                        elif flags & 2:
                            i = j; o = struct.unpack_from("<H", a, q + ch + 2 * j)[0]
                            if o == 0xFFFF: continue
                            o *= 4
                        else:
                            i = j; o = struct.unpack_from("<I", a, q + ch + 4 * j)[0]
                            if o == 0xFFFFFFFF: continue
                        e = q + est + o
                        ef = struct.unpack_from("<H", a, e + 2)[0]
                        key = struct.unpack_from("<H", a, e)[0] if ef & 8 else struct.unpack_from("<I", a, e + 4)[0]
                        if key < len(keys):
                            names[(pid << 24) | (tid << 16) | i] = f"{types[tid-1]}/{keys[key]}"
                q += cs
        p += sz
    return names

z = zipfile.ZipFile(sys.argv[1])
names = resnames(z.read("resources.arsc"))
for f in sys.argv[2:]:
    b = z.read(f); print("=====", f)
    p = 8; S = []; depth = 0
    while p < len(b):
        t, h, sz = struct.unpack_from("<HHI", b, p)
        if t == 1: S = pool(b, p)
        elif t == 0x102:
            name = S[struct.unpack_from("<I", b, p + 20)[0]]
            ac = struct.unpack_from("<H", b, p + 28)[0]
            attrs = []
            for i in range(ac):
                a = p + 36 + 20 * i
                an = S[struct.unpack_from("<I", b, a + 4)[0]]
                raw = struct.unpack_from("<I", b, a + 8)[0]
                dt = b[a + 15]; d = struct.unpack_from("<I", b, a + 16)[0]
                if dt == 1: v = "@" + names.get(d, hex(d))
                elif dt == 3: v = S[raw] if raw != 0xFFFFFFFF else S[d]
                elif dt == 5: v = f"{d>>8}{['px','dp','sp','pt','in','mm'][d&15]}"
                elif dt == 0x12: v = "true" if d else "false"
                else: v = hex(d)
                attrs.append(f"{an}={v}")
            print("  " * depth + "<" + name + " " + " ".join(attrs)); depth += 1
        elif t == 0x103: depth -= 1
        p += sz
