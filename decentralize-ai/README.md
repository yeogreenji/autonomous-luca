# Decentralize AI: reference implementations

Small, runnable code behind two HackerNoon articles. CPU only, runs in seconds.

```
pip install cryptography numpy
cd inference-receipts && python demo.py   # signed receipts + log-prob spot audits
cd model-lineage && python demo.py        # signed lineage records + Merkle membership proofs
```

Each folder has `demo_output.txt` with the exact output quoted in the article.

- `inference-receipts/`: Ed25519-signed receipts, Merkle batching, and a 2,000-job network simulation where a quantized impostor and a different model both claim the pinned model's hash. Uses a tiny deterministic toy language model as a stand-in for a real open-weight model, so the numbers show the audit logic, not real-GPU noise.
- `model-lineage/`: builds a signed manifest for a synthetic LoRA fine-tune, verifies a mirrored copy file by file, proves (and disproves) training-set membership, and walks a parent chain.

License: MIT.
