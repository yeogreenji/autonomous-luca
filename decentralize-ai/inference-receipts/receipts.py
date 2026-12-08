"""Inference receipts: signed, content-addressed records of a model call."""
import hashlib
import json
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def canonical(d):
    return json.dumps(d, sort_keys=True, separators=(",", ":")).encode()


def pub_hex(key):
    return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()


class Node:
    """A GPU node. `model` is what it actually runs; `claimed_hash` is what it says it runs."""

    def __init__(self, name, model, claimed_hash, runtime="toylm-0.1/fp32"):
        self.name, self.model, self.claimed_hash, self.runtime = name, model, claimed_hash, runtime
        self.key = Ed25519PrivateKey.generate()
        self.pub = pub_hex(self.key)

    def run(self, job_id, prompt, params):
        out = self.model.generate(prompt, **params)
        body = {
            "model": self.claimed_hash,
            "model_ref": "ar://<permanent-storage-id>",
            "runtime": self.runtime,
            "params": params,
            "input_hash": sha(prompt),
            "output_hash": sha(out),
            "token_counts": {"in": len(prompt), "out": len(out)},
            "node": self.pub,
            "job": job_id,
            "ts": int(time.time()),
        }
        sig = self.key.sign(canonical(body)).hex()
        return out, {"body": body, "sig": sig}


def verify_signature(receipt):
    pk = Ed25519PublicKey.from_public_bytes(bytes.fromhex(receipt["body"]["node"]))
    try:
        pk.verify(bytes.fromhex(receipt["sig"]), canonical(receipt["body"]))
        return True
    except InvalidSignature:
        return False


def verify_client_side(receipt, prompt, output):
    """What the user can check alone: signature valid and hashes match their plaintext."""
    b = receipt["body"]
    return verify_signature(receipt) and b["input_hash"] == sha(prompt) and b["output_hash"] == sha(output)


def merkle_root(leaves):
    level = [sha(canonical(x)) for x in leaves] or [sha(b"")]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [sha((level[i] + level[i + 1]).encode()) for i in range(0, len(level), 2)]
    return level[0]
