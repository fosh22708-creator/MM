#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
apk_sign.py — توقيع APK (v2+v3) بدون Java أو apksigner.

يولّد شهادة debug ذاتياً (ملف .key/.pem بجانب الناتج) ثم يبني
APK Signing Block (v2 block id 0x7109871a + v3 block id 0xf05368c0)
ويلصقه قبل الـ central directory، بنفس مخططات apksig (AOSP).

الاستخدام:
    python3 apk_sign.py in.apk out.apk [--key k.pem --cert c.pem]
"""
import argparse
import datetime
import hashlib
import struct
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

SIG_V2_BLOCK_ID = 0x7109871A
SIG_V3_BLOCK_ID = 0xF05368C0
CHUNK = 1024 * 1024
ALG_RSA_PKCS1_SHA256 = 0x0103


def u32(n):
    return struct.pack("<I", n)


def u64(n):
    return struct.pack("<Q", n)


def lp(b):
    """len-prefixed uint32 LE"""
    return u32(len(b)) + b


def find_eocd(data):
    pos = data.rfind(b"PK\x05\x06", max(0, len(data) - 70000))
    if pos < 0:
        sys.exit("ما لكيت End Of Central Directory — الملف مو APK/zip صالح")
    return pos


def chunked_digest(chunks):
    out = bytearray()
    n = 0
    for chunk in chunks:
        h = hashlib.sha256()
        h.update(b"\xa5")
        h.update(u32(len(chunk)))
        h.update(chunk)
        out += h.digest()
        n += 1
    h = hashlib.sha256()
    h.update(b"\x5a")
    h.update(u32(n))
    h.update(bytes(out))
    return h.digest()


def apk_digest(before_cd, cd, eocd22, new_cd_off):
    eocd_fixed = eocd22[:16] + u32(new_cd_off) + eocd22[20:]
    chunks = []
    for part in (before_cd, cd, eocd_fixed):
        for i in range(0, len(part), CHUNK):
            chunks.append(part[i:i + CHUNK])
    return chunked_digest(chunks)


def make_key_cert(key_path, cert_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "MirageCityModMenu debug"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "modmenu"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(subject).issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=10000))
            .sign(key, hashes.SHA256()))
    with open(key_path, "wb") as f:
        f.write(key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption()))
    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    return key, cert


def load_key_cert(key_path, cert_path):
    with open(key_path, "rb") as f:
        key = serialization.load_pem_private_key(f.read(), password=None)
    with open(cert_path, "rb") as f:
        cert = x509.load_pem_x509_certificate(f.read())
    return key, cert


def v2_signed_data(cert_der, digest):
    digest_rec = u32(ALG_RSA_PKCS1_SHA256) + lp(digest)
    certs_field = lp(cert_der)
    return lp(lp(digest_rec)) + lp(certs_field) + lp(b"")


def build_v2_value(cert_der, pub_der, digest, sig):
    """APK Signature Scheme v2 Block value = lp(lp(signer))"""
    signed_data = v2_signed_data(cert_der, digest)
    sig_rec = u32(ALG_RSA_PKCS1_SHA256) + lp(sig)
    signer = lp(signed_data) + lp(lp(sig_rec)) + lp(pub_der)
    return lp(lp(signer))


def v3_signed_data(cert_der, digest, min_sdk=21, max_sdk=0x7FFFFFFF):
    digest_rec = u32(ALG_RSA_PKCS1_SHA256) + lp(digest)
    certs_field = lp(cert_der)
    return (lp(lp(digest_rec)) + lp(certs_field)
            + u32(min_sdk) + u32(max_sdk) + lp(b""))


def build_v3_value(cert_der, pub_der, digest, sig, min_sdk=21, max_sdk=0x7FFFFFFF):
    """APK Signature Scheme v3 Block value — نفس بنية v2: [u32 seq_len][lp signer]..."""
    signed_data = v3_signed_data(cert_der, digest, min_sdk, max_sdk)
    sig_rec = u32(ALG_RSA_PKCS1_SHA256) + lp(sig)
    signer = (lp(signed_data) + u32(min_sdk) + u32(max_sdk)
              + lp(lp(sig_rec)) + lp(pub_der))
    return lp(lp(signer))


def block_pair(block_id, value):
    """pair: [uint64 length][uint32 id][value]"""
    payload = u32(block_id) + value
    return u64(len(payload)) + payload


def sign_apk(in_apk, out_apk, key, cert):
    data = open(in_apk, "rb").read()
    eocd_pos = find_eocd(data)
    cd_size, cd_off = struct.unpack_from("<II", data, eocd_pos + 12)
    before_cd = data[:cd_off]
    cd = data[cd_off:cd_off + cd_size]
    eocd22 = data[eocd_pos:eocd_pos + 22]

    pub_der = key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo)
    cert_der = cert.public_bytes(serialization.Encoding.DER)

    # الدورة الأولى: نحسب الطول بـ digest/sig وهميين (نفس الطول الحقيقي)
    dummy_d = b"\x00" * 32
    dummy_s = b"\x00" * 256
    pairs = block_pair(SIG_V2_BLOCK_ID, build_v2_value(cert_der, pub_der, dummy_d, dummy_s)) \
        + block_pair(SIG_V3_BLOCK_ID, build_v3_value(cert_der, pub_der, dummy_d, dummy_s))
    signing_block = u64(len(pairs) + 24) + pairs + u64(len(pairs) + 24) + b"APK Sig Block 42"
    new_cd_off = cd_off + len(signing_block)

    digest = apk_digest(before_cd, cd, eocd22, cd_off)
    # التوقيع على signed_data نفسها (حسب AOSP: signature فوق Signed Data bytes)
    sd2 = v2_signed_data(cert_der, digest)
    sig2 = key.sign(sd2, padding.PKCS1v15(), hashes.SHA256())
    sd3 = v3_signed_data(cert_der, digest)
    sig3 = key.sign(sd3, padding.PKCS1v15(), hashes.SHA256())

    pairs = block_pair(SIG_V2_BLOCK_ID, build_v2_value(cert_der, pub_der, digest, sig2)) \
        + block_pair(SIG_V3_BLOCK_ID, build_v3_value(cert_der, pub_der, digest, sig3))
    signing_block = u64(len(pairs) + 24) + pairs + u64(len(pairs) + 24) + b"APK Sig Block 42"
    assert cd_off + len(signing_block) == new_cd_off

    eocd_fixed = eocd22[:16] + u32(new_cd_off) + eocd22[20:]
    out = data[:cd_off] + signing_block + cd + eocd_fixed + data[eocd_pos + 22:]
    with open(out_apk, "wb") as f:
        f.write(out)
    return len(out)


def main():
    ap = argparse.ArgumentParser(description="توقيع APK v2+v3 بدون Java")
    ap.add_argument("in_apk")
    ap.add_argument("out_apk")
    ap.add_argument("--key", default="debug-key.pem")
    ap.add_argument("--cert", default="debug-cert.pem")
    args = ap.parse_args()

    try:
        key, cert = load_key_cert(args.key, args.cert)
        print(f"استخدمنا المفتاح الموجود: {args.key}")
    except FileNotFoundError:
        key, cert = make_key_cert(args.key, args.cert)
        print(f"ولّدنا شهادة debug جديدة: {args.key} + {args.cert}")

    n = sign_apk(args.in_apk, args.out_apk, key, cert)
    print(f"✔ وُقّع: {args.out_apk} ({n/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
