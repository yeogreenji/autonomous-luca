"""Reproduce every number in the article:  python demo.py
Builds a signed lineage record for a synthetic LoRA fine-tune, verifies a
mirrored copy, proves training-set membership, and walks a version chain."""
import json
import os
import random
import shutil
import tempfile
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lineage import (build_manifest, sign, verify_record, verify_folder, merkle_proof, verify_proof,
                     example_hash, canonical)

rng = random.Random(42)
work = tempfile.mkdtemp()
weights = os.path.join(work, "adapter")
os.makedirs(weights)
for i, mb in enumerate((24, 24, 8)):  # adapter shards, 56 MB total
    with open(os.path.join(weights, f"adapter-{i:05d}.safetensors"), "wb") as f:
        f.write(rng.randbytes(mb * 1024 * 1024))

CODES = ["A01", "B20", "C34", "E11", "I10", "J45", "K21", "M54", "N39", "R07"]
examples = [{"text": f"visit note {i}: patient reports symptom {rng.randint(1, 999)}", "label": rng.choice(CODES)} for i in range(48210)]
base = {"name": "open-8b", "weights": "sha256:" + "0" * 64}
license_text = "Example open model license v1. Permission is granted to ..."
key = Ed25519PrivateKey.generate()

t0 = time.time()
v2, _ = build_manifest("billing-codes-8b-v2", weights, examples[:30000], base, license_text,
                       {"type": "LoRA", "rank": 16, "epochs": 3, "lr": 0.0002}, [{"suite": "held-out codes", "metric": "exact match", "score": 0.851}])
rec_v2 = sign(v2, key)
v3, levels = build_manifest("billing-codes-8b-v3", weights, examples, base, license_text,
                            {"type": "LoRA", "rank": 16, "epochs": 3, "lr": 0.0002}, [{"suite": "held-out codes", "metric": "exact match", "score": 0.874}],
                            parent=rec_v2["id"])
rec_v3 = sign(v3, key)
build_s = time.time() - t0
print(f"built and signed 2 records over 56 MB of weights and {len(examples):,} examples in {build_s:.1f}s")
print("v3 record id:", rec_v3["id"][:24], "...  size:", len(canonical(rec_v3)), "bytes")
print("record signature valid:", verify_record(rec_v3))

forged = json.loads(json.dumps(rec_v3)); forged["body"]["evals"][0]["score"] = 0.95
print("edited eval score -> record valid:", verify_record(forged))

# mirror check
mirror = os.path.join(work, "mirror"); shutil.copytree(weights, mirror)
print("\nclean mirror:", {k: len(v) for k, v in verify_folder(rec_v3, mirror).items()})
with open(os.path.join(mirror, "adapter-00001.safetensors"), "r+b") as f:
    f.seek(1234); f.write(b"\x00")          # one flipped byte
os.remove(os.path.join(mirror, "adapter-00002.safetensors"))
open(os.path.join(mirror, "extra.bin"), "wb").write(b"x")
r = verify_folder(rec_v3, mirror)
print("tampered mirror:", {k: v for k, v in r.items()})

# membership proofs
inside = examples[12345]
leaf = example_hash(inside)
proof = merkle_proof(levels, leaf)
root = rec_v3["body"]["data"]["fingerprint"]
print(f"\nmembership proof for one example: {len(proof)} hashes ({len(json.dumps(proof))} bytes), valid={verify_proof(root, leaf, proof)}")
outside = {"text": "visit note x: never in training", "label": "A01"}
print("same proof reused for an example NOT in the set: valid =", verify_proof(root, example_hash(outside), proof))
reformatted = {"label": inside["label"], "text": inside["text"]}
print("same example with keys in a different order hashes the same:", example_hash(reformatted) == leaf)
in_v2 = example_hash(examples[40000]) in set(example_hash(e) for e in examples[:30000])
print("was example 40000 in v2's training set?", in_v2, "(added in v3)")

# version chain
print("\nchain:", rec_v3["body"]["name"], "-> parent", rec_v3["body"]["parent"][:16], "==", rec_v2["id"][:16], "->", rec_v2["body"]["name"])
shutil.rmtree(work)
