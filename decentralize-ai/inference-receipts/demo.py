"""Reproduce every number in the article:  python demo.py
Runs honest and cheating nodes, signs receipts, audits a random fraction by
log-probability re-scoring, and reports detection rates. Fixed seeds."""
import random
import time
import numpy as np
from toy_model import ToyLM
from receipts import Node, verify_client_side, verify_signature, merkle_root, sha

random.seed(42)
REF = ToyLM(seed=7)                       # the pinned model everyone agrees on
REF_HASH = REF.weights_hash()
IMPOSTOR = ToyLM(seed=7, quantize_bits=3)  # same architecture, crushed weights (cheaper)
OTHER = ToyLM(seed=99)                     # a different model entirely

PROMPTS = ["the night shift ", "open models are ", "a receipt is ", "who answered you ", "verify then trust ",
           "storage is cheap ", "gpu nodes run ", "the auditor picks ", "signatures make ", "hash the weights "]
CALIBRATION = ["a quiet store ", "the model said ", "proof of work ", "every node signs ", "open weights ",
               "the client sends ", "random audits ", "tokens per second ", "slash the stake ", "keep the log "]
PARAMS = {"max_tokens": 48, "temperature": 0.0, "seed": 1234}

print("pinned model hash:", REF_HASH[:16], "...")
print("impostor hash:    ", IMPOSTOR.weights_hash()[:16], "... (differs, but the impostor CLAIMS the pinned hash)")

# 1) calibration: band of honest mean log-prob under the pinned model
honest_scores = [REF.score(p, REF.generate(p, **PARAMS)) for p in CALIBRATION]  # band set on held-out prompts
imp_scores = [REF.score(p, IMPOSTOR.generate(p, **PARAMS)) for p in PROMPTS]
oth_scores = [REF.score(p, OTHER.generate(p, **PARAMS)) for p in PROMPTS]
lo = min(honest_scores) - 0.10
test_honest = [REF.score(p, REF.generate(p, **PARAMS)) for p in PROMPTS]
print(f"\nmean log-prob under pinned model (test prompts)  honest {np.mean(test_honest):.3f}  impostor {np.mean(imp_scores):.3f}  other-model {np.mean(oth_scores):.3f}")
print(f"acceptance band: score >= {lo:.3f}")

def audit(prompt, output):
    return REF.score(prompt, output) >= lo

# 2) single-job checks
honest = Node("A-honest", REF, REF_HASH)
cheat = Node("B-impostor", IMPOSTOR, REF_HASH)
swap = Node("C-other", OTHER, REF_HASH)
out, rc = honest.run("job-1", PROMPTS[0], PARAMS)
print("\nreceipt valid for the user:", verify_client_side(rc, PROMPTS[0], out))
tampered = dict(rc, body=dict(rc["body"], output_hash=sha("edited")))
print("tampered receipt signature valid:", verify_signature(tampered))
for n in (honest, cheat, swap):
    o, r = n.run("job-x", PROMPTS[1], PARAMS)
    print(f"{n.name:11s} signature ok={verify_signature(r)}  audit passes={audit(PROMPTS[1], o)}")

# 3) network simulation: 3 honest + 1 impostor + 1 other, p = 5% audits
nodes = [Node(f"honest-{i}", REF, REF_HASH) for i in range(3)] + [cheat, swap]
stats = {n.name: {"jobs": 0, "audited": 0, "caught": 0} for n in nodes}
receipts = []
P, JOBS = 0.05, 2000
t0 = time.time()
for j in range(JOBS):
    n = random.choice(nodes)
    prompt = random.choice(PROMPTS)
    o, r = n.run(f"job-{j}", prompt, PARAMS)
    receipts.append(r)
    s = stats[n.name]; s["jobs"] += 1
    if random.random() < P:
        s["audited"] += 1
        if not audit(prompt, o):
            s["caught"] += 1
elapsed = time.time() - t0
print(f"\nsimulated {JOBS} jobs across {len(nodes)} nodes, audit rate {P:.0%}, {elapsed:.1f}s on CPU")
for name, s in stats.items():
    rate = s["caught"] / s["audited"] if s["audited"] else 0
    print(f"  {name:11s} jobs {s['jobs']:4d}  audited {s['audited']:3d}  caught {s['caught']:3d}  ({rate:.0%} of audits)")
print("hourly Merkle root of all receipts:", merkle_root([r["body"] for r in receipts])[:24], "...")

# 4) how fast does a 5% audit catch a node that always cheats?
for p in (0.01, 0.05, 0.10):
    jobs_to_95 = int(np.ceil(np.log(0.05) / np.log(1 - p)))
    print(f"audit rate {p:.0%}: a node that always cheats is caught with 95% probability within {jobs_to_95} jobs")

t0 = time.time()
for r in receipts:
    verify_signature(r)
print(f"\nverify {len(receipts)} signatures: {(time.time()-t0)*1000/len(receipts):.3f} ms each")
