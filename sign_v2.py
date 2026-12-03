"""APK Signature Scheme v2 signing with the module key (rro_key.pem, created on first use)."""
import hashlib, os, struct
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256

u32 = lambda x: struct.pack("<I", x & 0xFFFFFFFF)
lp = lambda b: u32(len(b)) + b

def _der(tag, b):
    l = len(b)
    if l < 128: L = bytes([l])
    else:
        lb = l.to_bytes((l.bit_length() + 7) // 8, "big"); L = bytes([0x80 | len(lb)]) + lb
    return bytes([tag]) + L + b

def sign_v2(apk):
    eocd_off = apk.rfind(b"PK\x05\x06")
    cd_off = struct.unpack_from("<I", apk, eocd_off + 16)[0]
    entries, cd, eocd = apk[:cd_off], apk[cd_off:eocd_off], bytearray(apk[eocd_off:])
    keyf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rro_key.pem")
    if os.path.exists(keyf): key = RSA.import_key(open(keyf).read())
    else:
        key = RSA.generate(2048); open(keyf, "w").write(key.export_key().decode())
    spki = key.publickey().export_key("DER")
    seq = lambda *x: _der(0x30, b"".join(x))
    algid = seq(bytes.fromhex("06092a864886f70d01010b"), b"\x05\x00")
    name = seq(_der(0x31, seq(bytes.fromhex("0603550403"), _der(0x0C, b"nx1rro"))))
    validity = seq(_der(0x17, b"260101000000Z"), _der(0x17, b"491231000000Z"))
    tbs = seq(_der(0xA0, _der(0x02, b"\x02")), _der(0x02, b"\x01\x23"), algid, name, validity, name, spki)
    cert = seq(tbs, algid, _der(0x03, b"\0" + pkcs1_15.new(key).sign(SHA256.new(tbs))))
    def chunks(b): return [b[i:i + 1048576] for i in range(0, len(b), 1048576)]
    eocd_d = bytearray(eocd); struct.pack_into("<I", eocd_d, 16, len(entries))
    cs = chunks(entries) + chunks(cd) + chunks(bytes(eocd_d))
    ds = b"".join(hashlib.sha256(b"\xa5" + u32(len(c)) + c).digest() for c in cs)
    dg = hashlib.sha256(b"\x5a" + u32(len(cs)) + ds).digest()
    ALG = 0x0103
    signed = lp(lp(u32(ALG) + lp(dg))) + lp(lp(cert)) + lp(b"")
    sig = pkcs1_15.new(key).sign(SHA256.new(signed))
    value = lp(lp(lp(signed) + lp(lp(u32(ALG) + lp(sig))) + lp(spki)))
    pair = struct.pack("<Q", 4 + len(value)) + u32(0x7109871a) + value
    bsize = len(pair) + 8 + 16
    block = struct.pack("<Q", bsize) + pair + struct.pack("<Q", bsize) + b"APK Sig Block 42"
    struct.pack_into("<I", eocd, 16, len(entries) + len(block))
    return entries + block + cd + bytes(eocd)
