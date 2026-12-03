"""Make Pixel Launcher's "Medium" grid 4x5 instead of 4x6, then re-sign (APK Signature Scheme v2).

usage: python patch_launcher_grid.py NexusLauncherRelease.apk out.apk [rows=5]

Why: the launcher picks, among <GridSize> entries of res/xml/spec_row_count_4_col.xml whose
minDeviceWidthPx/minDeviceHeightPx fit the display, the one with the most columns, then rows.
In this build all thresholds are 0, so 4x6 always wins. Raising minDeviceHeightPx of every
GridSize with more rows than wanted to 999999 rules them out on any phone.
"""
import io, struct, sys, zipfile
sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else ".")
from sign_v2 import sign_v2

src, out = sys.argv[1], sys.argv[2]
rows = int(sys.argv[3]) if len(sys.argv) > 3 else 5
XML = "res/xml/spec_row_count_4_col.xml"

def patch(b):
    b = bytearray(b)
    p = 8; S = []; hit = 0
    def pool(p):
        n, _, fl, ss = struct.unpack_from("<IIII", b, p + 8); h = struct.unpack_from("<H", b, p + 2)[0]; o = []
        for i in range(n):
            q = p + ss + struct.unpack_from("<I", b, p + h + 4 * i)[0]
            if fl & 0x100:
                q += 2 if b[q] & 0x80 else 1; l = b[q]; q += 1; o.append(b[q:q + l].decode())
            else:
                l = struct.unpack_from("<H", b, q)[0]; o.append(b[q + 2:q + 2 + 2 * l].decode("utf-16le"))
        return o
    while p < len(b):
        t, h, sz = struct.unpack_from("<HHI", b, p)
        if t == 1: S = pool(p)
        elif t == 0x102 and S[struct.unpack_from("<I", b, p + 20)[0]] == "GridSize":
            ast, asz, ac = struct.unpack_from("<HHH", b, p + 24)
            at = {S[struct.unpack_from("<I", b, p + 16 + ast + k * asz + 4)[0]]: p + 16 + ast + k * asz for k in range(ac)}
            nrows = struct.unpack_from("<I", b, at["numGridRows"] + 16)[0]
            if nrows > rows:
                struct.pack_into("<I", b, at["minDeviceHeightPx"] + 16, 999999); hit += 1
        p += sz
    if not hit: raise SystemExit("nothing patched")
    print(f"ruled out {hit} GridSize entries with more than {rows} rows")
    return bytes(b)

zin = zipfile.ZipFile(src)
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as zo:
    for i in zin.infolist():
        n = i.filename
        if n.startswith("META-INF/") and n.rsplit(".", 1)[-1].upper() in ("SF", "RSA", "DSA", "EC", "MF"):
            continue  # old v1 signature files
        data = zin.read(n)
        if n == XML: data = patch(data)
        zi = zipfile.ZipInfo(n, i.date_time); zi.compress_type = i.compress_type
        zi.external_attr = i.external_attr
        if i.compress_type == zipfile.ZIP_STORED:  # keep stored entries 4-byte aligned (zipalign)
            off = buf.tell() + 30 + len(n.encode())
            pad = (-(off + 4)) % 4
            zi.extra = b"\x35\xd9" + struct.pack("<H", pad) + b"\0" * pad
        zo.writestr(zi, data)
open(out, "wb").write(sign_v2(buf.getvalue()))
print("wrote", out)
