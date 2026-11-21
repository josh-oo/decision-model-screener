"""Packed slot-readout forward for Qwen3.5: one shared prefix (the review), many questions (the articles) that never
see each other. Training-side counterpart of vLLM's Qwen3_5ForSlotDecision (vLLM main, PR #63114).

  h = packed_hidden(core, prefix_ids, suffix_ids_list)          # [n, hidden] at the last token of each suffix
  logits = slot_logits(h, lm_head_weight, slot_ids)             # [n, k], in fp32 like vLLM's fp32 LM head

`core` is the Qwen3.5 text model (the part below the LM head). Two passes:
  1. the prefix alone, with use_cache=True
  2. all suffixes as one right-padded batch, each continuing from a copy of the prefix's state
     (attention keys/values, Gated DeltaNet conv and recurrent states)
So suffix i depends on the prefix and on itself only, in every layer, and gradients flow back into pass 1.

Masks (bidirectional=True, as Qwen3_5ForSlotDecision serves: modeling_overrides full_attention=block_bidirectional,
linear_attention=causal): in the full-attention layers the prefix is one bidirectional block and each suffix another
that also sees the whole prefix; the Gated DeltaNet layers stay causal. bidirectional=False gives the plain causal
model.

HF's DynamicCache writes Gated DeltaNet states in place, which would break autograd in pass 2, so pass 2 uses
ForkedCache, which only reads the prefix states and never writes.
"""
import torch


class _LinearLayer:
    """What Qwen3_5GatedDeltaNet reads from a cache layer."""

    def __init__(self, conv, rec):
        self.conv_states = {0: conv}
        self.recurrent_states = {0: rec}
        self.record_past = False


class ForkedCache:
    """Read-only view of a one-sequence prefix cache, repeated for n sequences."""

    def __init__(self, base, n: int, prefix_len: int):
        self.prefix_len = prefix_len
        self.layers, self.kv = [], {}
        for i, layer in enumerate(base.layers):
            if hasattr(layer, "recurrent_states") and layer.recurrent_states.get(0) is not None:
                conv = layer.conv_states[0].expand(n, *layer.conv_states[0].shape[1:])
                rec = layer.recurrent_states[0].expand(n, *layer.recurrent_states[0].shape[1:]).contiguous()
                self.layers.append(_LinearLayer(conv, rec))
            else:
                self.kv[i] = (layer.keys.expand(n, *layer.keys.shape[1:]), layer.values.expand(n, *layer.values.shape[1:]))
                self.layers.append(layer)

    # Gated DeltaNet layers
    def has_previous_state(self, layer_idx, state_idx=0):
        return True

    def update_conv_state(self, mixed_qkv, layer_idx, conv_kernel_size=None, **kw):
        return torch.cat([self.layers[layer_idx].conv_states[0].to(mixed_qkv.dtype), mixed_qkv], dim=-1)

    def update_recurrent_state(self, state, layer_idx, **kw):
        return state

    # attention layers
    def update(self, key_states, value_states, layer_idx, cache_kwargs=None):
        k, v = self.kv[layer_idx]
        return torch.cat([k.to(key_states.dtype), key_states], dim=-2), torch.cat([v.to(value_states.dtype), value_states], dim=-2)

    def get_seq_length(self, layer_idx=0):
        return self.prefix_len


def packed_hidden(core, prefix_ids, suffixes, bidirectional: bool = True, device="cuda:0"):
    """Final hidden states at the last token of every suffix, [n, hidden], in suffix order."""
    P, n = len(prefix_ids), len(suffixes)
    lens = [len(s) for s in suffixes]
    S = max(lens)
    prefix = torch.tensor([list(prefix_ids)], dtype=torch.long, device=device)
    if bidirectional:
        m1 = torch.ones(1, 1, P, P, dtype=torch.bool, device=device)
    else:
        m1 = torch.ones(P, P, dtype=torch.bool, device=device).tril()[None, None]
    out1 = core(input_ids=prefix, attention_mask={"full_attention": m1, "linear_attention": None}, use_cache=True)
    cache = ForkedCache(out1.past_key_values, n, P)

    ids = torch.zeros(n, S, dtype=torch.long, device=device)
    real = torch.zeros(n, S, dtype=torch.bool, device=device)
    for i, s in enumerate(suffixes):
        ids[i, : len(s)] = torch.tensor(list(s), device=device)
        real[i, : len(s)] = True
    q = torch.arange(S, device=device)
    own = real[:, None, :].expand(n, S, S)                       # key is a real token of this suffix
    if not bidirectional:
        own = own & (q[None, None, :] <= q[None, :, None])
    m2 = torch.cat([torch.ones(n, S, P, dtype=torch.bool, device=device), own], dim=-1)[:, None]   # [n,1,S,P+S]
    pos = (P + q)[None].expand(n, S)
    out2 = core(input_ids=ids, attention_mask={"full_attention": m2, "linear_attention": real.long()},
                position_ids=pos, past_key_values=cache, use_cache=True)
    ends = torch.tensor([L - 1 for L in lens], device=device)
    return out2.last_hidden_state[torch.arange(n, device=device), ends]


def reference_hidden(core, prefix_ids, suffix, bidirectional: bool = True, device="cuda:0"):
    """One sequence prefix + suffix in a single ordinary forward with the same block mask. For checking."""
    ids = list(prefix_ids) + list(suffix)
    L, P = len(ids), len(prefix_ids)
    t = torch.tensor([ids], dtype=torch.long, device=device)
    q = torch.arange(L, device=device)
    if bidirectional:
        blk = (q >= P).long()
        m = blk[None, :] <= blk[:, None]                          # own block in both directions; suffix also sees prefix
    else:
        m = q[None, :] <= q[:, None]
    out = core(input_ids=t, attention_mask={"full_attention": m[None, None], "linear_attention": None})
    return out.last_hidden_state[0, -1]


def slot_logits(hidden, lm_head_weight, slot_ids):
    """Logits of the slot tokens in fp32 (vLLM serves this model with an fp32 LM head), [n, k]."""
    w = lm_head_weight[list(slot_ids)].float()
    return hidden.float() @ w.T
