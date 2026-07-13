# DeepHat Agent Court — a multi-agent LLM "judge panel" for security Q&A

A small, dependency-light Python project that turns a single self-hosted language model into a
**multi-agent review court**. One model *answers* a security question; a **panel of role-specialized
judge agents** critiques that answer, each in its own narrow lane; and a **presiding judge** reads the
whole panel and issues a final ruling (`ACCEPT` / `REVISE` / `REJECT`) plus a corrected answer.

It runs entirely on a **local model** — [DeepHat-V1-7B](https://huggingface.co/mradermacher/DeepHat-V1-7B-GGUF)
(IQ4_XS GGUF quantization) served over an **Ollama** HTTP endpoint — and is built **from scratch**: no
LangChain, no agent framework, just Python, a hand-written streaming HTTP client, and a carefully
engineered prompt library.

> Built for **authorized** security work only — pentesting, blue-team, research, and CTFs.

---

## The idea

A single LLM answering a security question is fast but unreliable: it can hallucinate a flag, ignore the
defense that would catch the technique, or quietly answer an easier question than the one asked. This
project applies an **LLM-as-a-judge / ensemble self-verification** pattern to catch exactly those
failure modes — instead of trusting one pass, it makes the model **defend its answer to a panel of
adversarial critics** and then synthesizes their verdicts.

```
                    user question
                         │
                         ▼
                  ┌──────────────┐
                  │  RESPONDER   │   red-team operator persona
                  │  (temp 0.5)  │   → streams a candidate answer
                  └──────┬───────┘
                         │  question + candidate answer
          ┌──────────────┼──────────────┐
          ▼              ▼               ▼
     ┌─────────┐   ┌─────────┐    ┌─────────┐     panel of role-specialized
     │ JUDGE 1 │   │ JUDGE 2 │ …  │ JUDGE N │     judges, each BLIND to the
     │technical│   │tradecraft│   │prereqs  │     others, low temp, stop=END
     └────┬────┘   └────┬────┘    └────┬────┘
          └─────────────┼──────────────┘
                        │  question + answer + all panel verdicts
                        ▼
                 ┌───────────────┐
                 │ PRESIDING     │  merges & de-dupes the panel, overrides
                 │ JUDGE         │  noisy severity labels, writes the ruling
                 └───────┬───────┘
                         ▼
        RULING: ACCEPT | REVISE | REJECT  +  corrected answer
```

---

## Repository layout

Two files, cleanly layered — the engine and the orchestration on top of it.

| File | Role |
|------|------|
| [`terminal_chat.py`](terminal_chat.py) | The **engine**: a from-scratch streaming client for the Ollama chat API, an interactive command-driven chat REPL, and the hand-engineered **prompt library** (responder + judges + presiding judge). |
| [`agents.py`](agents.py) | The **orchestration**: a reusable `Agent` class (model + role prompt + memory + decoding params) and the multi-agent **court loop** that wires the responder, the judge panel, and the presiding judge together. |

### `terminal_chat.py`

- **Streaming Ollama client (`call`)** — POSTs to `/api/chat` with `httpx.stream(...)`, iterates the
  server's newline-delimited JSON frames, extracts each token, and **`yield`s them as a Python
  generator**, so every caller gets live token-by-token output. Malformed frames (missing
  `message`/`content` → `KeyError`) and corrupt/partial frames (`ValueError`, which also covers
  `JSONDecodeError`) are caught and surfaced as readable errors instead of tearing down the stream.
- **Interactive chat REPL** (`python terminal_chat.py`) — a full terminal chat with slash-commands:
  - `/sys` — set or replace the system prompt mid-session (with cancel + correct insert-vs-replace logic),
  - `/context` — change the context-window size (strict positive-integer validation with a re-prompt loop),
  - `/freez` · `/unfreez` — toggle whether conversation history is sent (stateful chat vs. stateless single turns),
  - `/bye` — quit.

  Responses stream to the terminal, and every step is written to a **timestamped debug transcript**.
- **Prompt library** — five role prompts (responder, three critic judges, presiding judge) plus a
  `system_prompt_pull()` dispatcher (see *Prompt design* below).

### `agents.py`

- **`Agent` class** — wraps a name, a system prompt, a model (default: the DeepHat GGUF), an optional
  per-agent **conversation memory**, and a per-agent **decoding-options dict** (context window,
  temperature, `num_predict`, stop sequences). It exposes two interfaces over the streaming client:
  `prompt()` (drain the stream, return the full text) and `prompt_stream()` (yield tokens live). Both
  optionally persist the turn to the agent's own memory.
- **The court loop** — for each user question: the responder streams an answer → the answer is packaged
  into a judging prompt → a configurable number of judge agents review it → their verdicts are
  concatenated with the original Q&A and handed to the presiding judge, which streams the final ruling.
  Decoding is chosen per role: the responder runs warmer for reasoning; the judges and presiding judge
  run cold with `stop=["END"]` and a capped `num_predict` for bounded, parseable output.

---

## Prompt design (the interesting part)

The judges aren't just "please grade this." Each judge prompt follows a deliberate, reusable skeleton so
its output is **machine-parseable and hard to game**:

1. **A single identity + explicit exclusion** — "You are TECHNICAL-CORRECTNESS … you judge ONE thing and
   are BLIND to everything else." Each judge owns exactly one lane (technical correctness, tradecraft /
   real-world efficacy, unstated prerequisites) and is told not to stray.
2. **A mechanical procedure** — the judge is told *how* to look (check each claim one by one; name the
   single most likely defense; list what the answer silently assumes), not just *what* to conclude.
3. **A `CHECK:` evidence line before the verdict** — the judge must show its reasoning before it rules.
4. **A categorical verdict bound to the issue** — a four-level rubric (`PASS` / `MINOR` / `MAJOR` /
   `BLOCKER`) where the verdict must match the issue it named (name a serious problem → you may not PASS).
5. **An explicit `ISSUE: none → PASS` path** — a correct answer is *allowed* to pass; the judge is told
   not to manufacture a complaint to look rigorous.
6. **A strict output schema + `END` stop sentinel + a one-shot example** — fixed lines, then `END`,
   nothing after, with a deliberately *unrelated* few-shot example so the model copies the *format*, not
   the content.

The **presiding judge** doesn't re-grade from scratch — it reads each member's evidence, treats the
members' severity labels as noisy, merges and de-duplicates their issues, drops any that are out of lane,
and writes one corrected answer.

---

## Running it

```bash
python -m pip install -r requirements.txt

# 1) plain interactive chat with the local model
python terminal_chat.py

# 2) the full multi-agent court
python agents.py
```

### Configuration

The Ollama server URL and the default model are set at the top of
[`terminal_chat.py`](terminal_chat.py):

```python
URL = "http://<your-ollama-host>:11434/api/chat"
DEFAULT_MODEL = "hf.co/mradermacher/DeepHat-V1-7B-GGUF:IQ4_XS"
```

Point `URL` at your own Ollama instance and pull the model with
`ollama pull hf.co/mradermacher/DeepHat-V1-7B-GGUF:IQ4_XS`. The setup is tuned to run comfortably on a
6 GB-VRAM GPU (e.g. a GTX 1660 Super) — keep `num_ctx` modest for the 7B model.

---

## Notes

- This is a focused, single-developer project exploring multi-agent LLM verification and prompt
  engineering for the security domain. It's a research/learning tool, not production software.
- Intended strictly for **authorized** security testing, defense, research, and CTF use.
