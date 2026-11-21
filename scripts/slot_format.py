"""The one place that defines how screening is asked in the slot format (Qwen3_5ForSlotDecision / OneJev prompt).

state    = {"review": <review fields>}                       shared by every article of a review (the prefix)
question = noul, instructions = INCLUDE + the record as indented JSON   one per article

Rendering mirrors vLLM main's SlotLMStrategy byte for byte (entrypoints/openai/decisions/strategies.py and
slot_prompt.py at c2fb5c5): chat template with the fixed system prompt, user turn "<state>\n{state}\n</state>\n\n{suffix}",
generation prompt, thinking off; the prefix (everything before the suffix) and the rest are tokenized separately.
"""
import json

INCLUDE = ("The record should be included in the systematic review: it meets all inclusion criteria and none of the "
           "exclusion criteria.")
SYSTEM_PROMPT = ("Apply the question to the state. Choose exactly one of the listed options. "
                 "Respond with only its uppercase letter, with no explanation or reasoning.")
PREFIX_MARK = "QEV_PREFIX_MARK"
NOUL = [("yes", "the statement is true / the answer is yes"), ("no", "the statement is false / the answer is no")]


def state(review: dict) -> dict:
    return {"review": review}


def question(record: dict) -> str:
    return INCLUDE + "\n\nRecord:\n" + json.dumps(record, ensure_ascii=False, indent=2)


def render_state(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)


def render_suffix(instructions: str, swap: bool = False) -> str:
    """vLLM's slot_prompt.render_suffix for a noul question. swap=True lists no before yes (training augmentation
    only; vLLM always serves yes = A)."""
    opts = NOUL[::-1] if swap else NOUL
    lines = "\n".join(f"{l}. {n}: {d}" for l, (n, d) in zip("AB", opts))
    return f"Question: {instructions.strip()}\n\nOptions:\n{lines}\n\nAnswer with one letter: A, B."


def prompt(tokenizer, state_text: str, suffix: str) -> str:
    return tokenizer.apply_chat_template(
        [{"role": "system", "content": SYSTEM_PROMPT},
         {"role": "user", "content": f"<state>\n{state_text}\n</state>\n\n{suffix}"}],
        tokenize=False, add_generation_prompt=True, enable_thinking=False)


def encode(tokenizer, state_value, suffixes):
    """(prefix ids, [suffix ids]) exactly as vLLM's SlotLMStrategy.read tokenizes them."""
    st = render_state(state_value)
    marked = prompt(tokenizer, st, PREFIX_MARK)
    prefix_text = marked[: marked.rindex(PREFIX_MARK)]
    enc = lambda t: tokenizer.encode(t, add_special_tokens=False)
    out = []
    for s in suffixes:
        p = prompt(tokenizer, st, s)
        assert p.startswith(prefix_text)
        out.append(enc(p[len(prefix_text):]))
    return enc(prefix_text), out
