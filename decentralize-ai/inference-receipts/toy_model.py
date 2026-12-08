"""A tiny, deterministic character-level language model used only to exercise
the receipt and audit logic end to end on a CPU. It stands in for a real
open-weight model; the verification code does not depend on its internals."""
import hashlib
import numpy as np

VOCAB = list("abcdefghijklmnopqrstuvwxyz .,")
V = len(VOCAB)
IDX = {c: i for i, c in enumerate(VOCAB)}


class ToyLM:
    def __init__(self, seed=7, dim=48, quantize_bits=None):
        rng = np.random.default_rng(seed)
        self.E = rng.normal(0, 1.0, (V, dim)).astype(np.float32)
        self.W = rng.normal(0, 1.0 / np.sqrt(dim), (dim, dim)).astype(np.float32)
        self.O = rng.normal(0, 1.6 / np.sqrt(dim), (dim, V)).astype(np.float32)
        if quantize_bits:  # the "cheap impostor": same model, crushed weights
            for name in ("E", "W", "O"):
                w = getattr(self, name)
                scale = np.abs(w).max() / (2 ** (quantize_bits - 1) - 1)
                setattr(self, name, (np.round(w / scale) * scale).astype(np.float32))

    def weights_bytes(self):
        return self.E.tobytes() + self.W.tobytes() + self.O.tobytes()

    def weights_hash(self):
        return hashlib.sha256(self.weights_bytes()).hexdigest()

    def _logits(self, ctx):
        h = np.zeros(self.E.shape[1], np.float32)
        for c in ctx[-12:]:
            h = np.tanh(h @ self.W + self.E[IDX[c]])
        return h @ self.O

    def _logprobs(self, ctx):
        z = self._logits(ctx)
        z = z - z.max()
        return z - np.log(np.exp(z).sum())

    def generate(self, prompt, max_tokens=64, temperature=0.0, seed=0):
        rng = np.random.default_rng(seed)
        out = ""
        for _ in range(max_tokens):
            lp = self._logprobs(prompt + out)
            if temperature == 0:
                i = int(lp.argmax())
            else:
                p = np.exp(lp / temperature)
                i = int(rng.choice(V, p=p / p.sum()))
            out += VOCAB[i]
        return out

    def score(self, prompt, completion):
        """Mean log-probability of `completion` given `prompt` under this model."""
        total = 0.0
        for k, c in enumerate(completion):
            total += float(self._logprobs(prompt + completion[:k])[IDX[c]])
        return total / max(1, len(completion))
