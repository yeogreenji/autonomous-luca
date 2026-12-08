"""Model lineage records: build, sign, verify, and prove training-set membership."""
import hashlib
import json
import os
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

CANON_RULE = "json, sorted keys, no spaces, utf-8, NFC; sha256 per example"


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canonical(d):
    return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def file_hash(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def example_hash(example):
    return sha_bytes(canonical(example))


# ---- Merkle tree over training examples (sorted leaves => order-independent)
def _pair(a, b):
    return sha_bytes((a + b).encode())


def merkle_levels(leaves):
    level = sorted(leaves)
    levels = [level]
    while len(level) > 1:
        if len(level) % 2:
            level = level + [level[-1]]
        level = [_pair(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(level)
    return levels


def merkle_proof(levels, leaf):
    idx = levels[0].index(leaf)
    proof = []
    for level in levels[:-1]:
        lv = level + [level[-1]] if len(level) % 2 else level
        sib = idx ^ 1
        proof.append(("L" if sib < idx else "R", lv[sib]))
        idx //= 2
    return proof


def verify_proof(root, leaf, proof):
    h = leaf
    for side, sib in proof:
        h = _pair(sib, h) if side == "L" else _pair(h, sib)
    return h == root


# ---- manifest
def build_manifest(name, weights_dir, examples, base, license_text, method, evals, parent=None):
    files = sorted(os.listdir(weights_dir))
    weights = {f: "sha256:" + file_hash(os.path.join(weights_dir, f)) for f in files}
    leaves = [example_hash(e) for e in examples]
    levels = merkle_levels(leaves)
    manifest = {
        "name": name,
        "weights": weights,
        "weights_ref": "ar://<permanent-storage-id>",
        "base_model": {**base, "license": "sha256:" + sha_bytes(license_text.encode())},
        "method": method,
        "data": {"fingerprint": levels[-1][0], "size": len(leaves), "canonicalization": CANON_RULE,
                 "pii_policy": "removed before hashing"},
        "evals": evals,
        "parent": parent,
    }
    return manifest, levels


def sign(manifest, key):
    pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    body = {**manifest, "signed_by": [pub]}
    return {"body": body, "sig": key.sign(canonical(body)).hex(), "id": sha_bytes(canonical(body))}


def verify_record(record):
    body = record["body"]
    if sha_bytes(canonical(body)) != record["id"]:
        return False
    pk = Ed25519PublicKey.from_public_bytes(bytes.fromhex(body["signed_by"][0]))
    try:
        pk.verify(bytes.fromhex(record["sig"]), canonical(body))
        return True
    except InvalidSignature:
        return False


def verify_folder(record, folder):
    """Report which weight files match the record, which differ, which are missing, which are extra."""
    want = record["body"]["weights"]
    have = set(os.listdir(folder))
    report = {"match": [], "differ": [], "missing": [], "extra": sorted(have - set(want))}
    for f, h in want.items():
        p = os.path.join(folder, f)
        if f not in have:
            report["missing"].append(f)
        elif "sha256:" + file_hash(p) == h:
            report["match"].append(f)
        else:
            report["differ"].append(f)
    return report
