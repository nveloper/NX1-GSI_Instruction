"""Print SHA-256 of the signing certificate(s) in an APK's v2/v3 signature block.
usage: python apkcert.py a.apk [b.apk ...]   (also accepts .apkm/.apks bundles: checks every inner apk)"""
import hashlib, io, struct, sys, zipfile

def certs(data):
    eocd = data.rfind(b"PK\x05\x06")
    cd = struct.unpack_from("<I", data, eocd + 16)[0]
    if data[cd - 16:cd] != b"APK Sig Block 42": return {}
    size = struct.unpack_from("<Q", data, cd - 24)[0]
    p = cd - size - 8 + 8; end = cd - 24
    out = {}
    while p < end:
        ln, bid = struct.unpack_from("<QI", data, p); v = data[p + 12:p + 8 + ln]; p += 8 + ln
        if bid not in (0x7109871a, 0xf05368c0): continue
        q = 4  # signers seq
        signer_len = struct.unpack_from("<I", v, q)[0]; s = v[q + 4:q + 4 + signer_len]
        sd_len = struct.unpack_from("<I", s, 0)[0]; sd = s[4:4 + sd_len]
        dl = struct.unpack_from("<I", sd, 0)[0]; c = sd[4 + dl:]
        cl = struct.unpack_from("<I", c, 0)[0]; first = c[4:4 + cl]
        l1 = struct.unpack_from("<I", first, 0)[0]; cert = first[4:4 + l1]
        out["v2" if bid == 0x7109871a else "v3"] = hashlib.sha256(cert).hexdigest()
    return out

for f in sys.argv[1:]:
    d = open(f, "rb").read()
    z = zipfile.ZipFile(io.BytesIO(d))
    inner = [n for n in z.namelist() if n.endswith(".apk")]
    if inner and "AndroidManifest.xml" not in z.namelist():
        for n in inner: print(f, n, certs(z.read(n)))
    else:
        print(f, certs(d))
