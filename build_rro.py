"""Build and v2-sign a tiny runtime resource overlay (RRO) APK.
usage: python build_rro.py out.apk target.pkg overlay.pkg dimen/NAME=12dp string/NAME=text ...
dimen units: px dp sp. The APK is meant to be preinstalled in /system/product/overlay.
"""
import hashlib, io, os, struct, sys, zipfile
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256

out, target, pkg = sys.argv[1], sys.argv[2], sys.argv[3]
values = {}      # type -> [(name, dataType, data)]
gstrings = []    # global string pool (string values)
files = {}       # extra zip entries (file resources)
for a in sys.argv[4:]:
    key, v = a.split("=", 1)
    typ, n = key.split("/")
    if typ == "dimen":
        unit = {"px": 0, "dp": 1, "sp": 2}[v[-2:]]
        values.setdefault(typ, []).append((n, 0x05, (int(round(float(v[:-2]))) << 8) | unit))
    elif typ == "xml":   # xml/NAME=path/to/compiled.xml  (binary XML file resource)
        path = f"res/xml/{n}.xml"
        files[path] = open(v, "rb").read()
        gstrings.append(path)
        values.setdefault(typ, []).append((n, 0x03, len(gstrings) - 1))
    elif typ == "string":
        gstrings.append(v)
        values.setdefault(typ, []).append((n, 0x03, len(gstrings) - 1))
    else:
        raise SystemExit("unsupported type " + typ)

u16 = lambda x: struct.pack("<H", x)
u32 = lambda x: struct.pack("<I", x & 0xFFFFFFFF)

def strpool(strings, utf8=False):
    offs, body = [], b""
    for s in strings:
        offs.append(len(body))
        if utf8:
            e = s.encode()
            body += bytes([len(s), len(e)]) + e + b"\0"
        else:
            body += u16(len(s)) + s.encode("utf-16le") + b"\0\0"
    while len(body) % 4: body += b"\0"
    hsz = 28
    start = hsz + 4 * len(strings)
    flags = 0x100 if utf8 else 0
    chunk = u16(1) + u16(hsz) + u32(start + len(body)) + u32(len(strings)) + u32(0) + u32(flags) + u32(start) + u32(0)
    return chunk + b"".join(u32(o) for o in offs) + body

# ---------- resources.arsc ----------
def arsc():
    types = list(values)
    typestr = strpool(types)
    keys = [n for t in types for n, _, _ in values[t]]
    keystr = strpool(keys)
    cfg = u32(64) + b"\0" * 60
    hsz = 20 + 64
    chunks_ = b""
    k = 0
    for tid, t in enumerate(types, 1):
        ents = values[t]
        n = len(ents)
        chunks_ += u16(0x202) + u16(16) + u32(16 + 4 * n) + bytes([tid, 0]) + u16(0) + u32(n) + b"".join(u32(0) for _ in range(n))
        entries = b""
        for _, dt, d in ents:
            entries += u16(8) + u16(0) + u32(k) + u16(8) + bytes([0, dt]) + u32(d)
            k += 1
        offs = b"".join(u32(i * 16) for i in range(n))
        estart = hsz + 4 * n
        chunks_ += u16(0x201) + u16(hsz) + u32(estart + len(entries)) + bytes([tid, 0]) + u16(0) + u32(n) + u32(estart) + cfg + offs + entries
    name = pkg.encode("utf-16le").ljust(256, b"\0")
    phsz = 288
    tso = phsz
    kso = phsz + len(typestr)
    body = typestr + keystr + chunks_
    pk = u16(0x200) + u16(phsz) + u32(phsz + len(body)) + u32(0x7F) + name + u32(tso) + u32(len(types)) + u32(kso) + u32(len(keys)) + u32(0)
    pk += body
    gpool = strpool(gstrings)
    total = 12 + len(gpool) + len(pk)
    return u16(2) + u16(12) + u32(total) + u32(1) + gpool + pk

# ---------- AndroidManifest.xml (binary) ----------
def manifest():
    attrs = ["versionCode", "minSdkVersion", "targetSdkVersion", "targetPackage", "hasCode", "priority", "isStatic"]
    ids = [0x0101021b, 0x0101020c, 0x01010270, 0x01010021, 0x0101000c, 0x0101001c, 0x0101055a]
    rest = ["android", "http://schemas.android.com/apk/res/android", "package", "manifest", "uses-sdk", "overlay", "application", pkg, target]
    S = attrs + rest
    ix = {s: i for i, s in enumerate(S)}
    NS = ix["http://schemas.android.com/apk/res/android"]
    pool = strpool(S)
    rmap = u16(0x180) + u16(8) + u32(8 + 4 * len(ids)) + b"".join(u32(i) for i in ids)
    nodes = b""
    def node(t, ext):
        return u16(t) + u16(16) + u32(16 + len(ext)) + u32(1) + u32(0xFFFFFFFF) + ext
    def attr(ns, name, typ, data, raw=0xFFFFFFFF):
        return u32(ns) + u32(ix[name]) + u32(raw) + u16(8) + bytes([0, typ]) + u32(data)
    def start(name, at):
        ext = u32(0xFFFFFFFF) + u32(ix[name]) + u16(20) + u16(20) + u16(len(at)) + u16(0) + u16(0) + u16(0) + b"".join(at)
        return node(0x102, ext)
    def end(name):
        return node(0x103, u32(0xFFFFFFFF) + u32(ix[name]))
    nsx = u32(ix["android"]) + u32(NS)
    nodes += node(0x100, nsx)
    nodes += start("manifest", [attr(NS, "versionCode", 0x10, 1), attr(0xFFFFFFFF, "package", 0x03, ix[pkg], ix[pkg])])
    nodes += start("uses-sdk", [attr(NS, "minSdkVersion", 0x10, 29), attr(NS, "targetSdkVersion", 0x10, 35)]) + end("uses-sdk")
    # static overlay: enabled automatically at boot, not user-toggleable (attrs sorted by res id)
    nodes += start("overlay", [attr(NS, "priority", 0x10, 10), attr(NS, "targetPackage", 0x03, ix[target], ix[target]), attr(NS, "isStatic", 0x12, 0xFFFFFFFF)]) + end("overlay")
    nodes += start("application", [attr(NS, "hasCode", 0x12, 0)]) + end("application")
    nodes += end("manifest")
    nodes += node(0x101, nsx)
    body = pool + rmap + nodes
    return u16(3) + u16(8) + u32(8 + len(body)) + body

# ---------- zip ----------
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    zi = zipfile.ZipInfo("AndroidManifest.xml", (2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(zi, manifest())
    off = buf.tell()
    name = "resources.arsc"
    pad = (-(off + 30 + len(name) + 4)) % 4
    zi = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
    zi.extra = b"\x35\xd9" + u16(pad) + b"\0" * pad
    z.writestr(zi, arsc())
    for fn, data in files.items():
        zi = zipfile.ZipInfo(fn, (2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, data)
apk = buf.getvalue()

# split into entries / central directory / eocd
eocd_off = apk.rfind(b"PK\x05\x06")
cd_off = struct.unpack_from("<I", apk, eocd_off + 16)[0]
entries, cd, eocd = apk[:cd_off], apk[cd_off:eocd_off], bytearray(apk[eocd_off:])

# ---------- key + cert ----------
keyf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rro_key.pem")
if os.path.exists(keyf):
    key = RSA.import_key(open(keyf).read())
else:
    key = RSA.generate(2048); open(keyf, "w").write(key.export_key().decode())
spki = key.publickey().export_key("DER")

def der(tag, b):
    l = len(b)
    if l < 128: L = bytes([l])
    else:
        lb = l.to_bytes((l.bit_length() + 7) // 8, "big"); L = bytes([0x80 | len(lb)]) + lb
    return bytes([tag]) + L + b
seq = lambda *x: der(0x30, b"".join(x))
oid_sha256rsa = bytes.fromhex("06092a864886f70d01010b")
algid = seq(oid_sha256rsa, b"\x05\x00")
name_ = seq(der(0x31, seq(bytes.fromhex("0603550403"), der(0x0C, b"nx1rro"))))
validity = seq(der(0x17, b"260101000000Z"), der(0x17, b"491231000000Z"))
tbs = seq(der(0xA0, der(0x02, b"\x02")), der(0x02, b"\x01\x23"), algid, name_, validity, name_, spki)
cert = seq(tbs, algid, der(0x03, b"\0" + pkcs1_15.new(key).sign(SHA256.new(tbs))))

# ---------- v2 signature ----------
def chunks(b):
    return [b[i:i + 1048576] for i in range(0, len(b), 1048576)] or []
lp = lambda b: u32(len(b)) + b
def digest(entries, cd, eocd):
    cs = chunks(entries) + chunks(cd) + chunks(bytes(eocd))
    ds = b"".join(hashlib.sha256(b"\xa5" + u32(len(c)) + c).digest() for c in cs)
    return hashlib.sha256(b"\x5a" + u32(len(cs)) + ds).digest()
eocd_d = bytearray(eocd); struct.pack_into("<I", eocd_d, 16, len(entries))
dg = digest(entries, cd, eocd_d)
ALG = 0x0103
signed = lp(lp(u32(ALG) + lp(dg))) + lp(lp(cert)) + lp(b"")
sig = pkcs1_15.new(key).sign(SHA256.new(signed))
signer = lp(signed) + lp(lp(u32(ALG) + lp(sig))) + lp(spki)
value = lp(lp(signer))
pair = struct.pack("<Q", 4 + len(value)) + u32(0x7109871a) + value
bsize = len(pair) + 8 + 16
block = struct.pack("<Q", bsize) + pair + struct.pack("<Q", bsize) + b"APK Sig Block 42"
struct.pack_into("<I", eocd, 16, len(entries) + len(block))
open(out, "wb").write(entries + block + cd + bytes(eocd))
print("wrote", out, len(entries + block + cd + eocd), values, gstrings)
