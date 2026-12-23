# saihm-crewai

**SAIHM memory for CrewAI — route CrewAI's memory through a store you own. Portable, encrypted, provably erasable.**

> **Looking for the installable package?** This repo is the runnable demo. The library is the
> CrewAI adapter in **[saihm-adapters](https://github.com/SAIHM-Admin/saihm-adapters)**
> and installs from PyPI:
>
> ```bash
> pip install "saihm-adapters[crewai]"
> ```
>
> (`pip install saihm-crewai` installs the same thing.) Demos stay here; the library ships there.

> ⭐ **[Star SAIHM on GitHub](https://github.com/SAIHM-Admin/saihm-adapters)** and share it — help every agent get portable, provable memory. [Share on X](https://x.com/intent/tweet?text=CrewAI%20with%20a%20memory%20you%20own%20-%20portable%2C%20encrypted%2C%20provably%20erasable%20-%20via%20SAIHM.&url=https%3A%2F%2Fgithub.com%2FSAIHM-Admin%2Fsaihm-crewai-demo).

A runnable demo of [SAIHM](https://saihm.net) as a [CrewAI](https://www.crewai.com/) storage backend. `SaihmStorageBackend` implements CrewAI's `StorageBackend` protocol, so you can route a crew's memory through SAIHM and get memory you own: portable across models *and* frameworks, non-custodial, and **provably erasable** (GDPR Art. 17). The same store opens from the core client, from this CrewAI backend, and from the LangChain, LlamaIndex, LangGraph and AutoGen adapters in [saihm-adapters](https://github.com/SAIHM-Admin/saihm-adapters). Erasing a record here with `delete` or `reset` erases it for all of them, and no later read returns it.

**No Python cryptography.** All sealing happens in a small **Node.js sidecar** that ships with `saihm-adapters`, built on the same sealing client as [`@saihm/mcp-server-pro`](https://www.npmjs.com/package/@saihm/mcp-server-pro). Python drives it over [MCP](https://modelcontextprotocol.io) stdio, so all of the cryptography stays in that one client, and with your key in a key file Python never reads it.

## Run it

You need Python 3.10 or later and Node.js 24.13.1 or later.

```
git clone https://github.com/SAIHM-Admin/saihm-crewai-demo
cd saihm-crewai-demo

python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt              # saihm-adapters[crewai]

python demo.py                               # offline blind sandbox; no account
```

The first run installs the sidecar's Node.js dependencies once (`npm ci`), into a per-user cache.

You'll see the backend register through CrewAI's documented factory hook, three CrewAI records sealed into one store, exact recall and a client-side search, and then a `delete` that crypto-shreds a record, after which reading it returns nothing.

## Use it in your code

`SaihmStorageBackend` satisfies CrewAI's `StorageBackend` protocol. Install it with `pip install "saihm-adapters[crewai]"`, wire it in once at startup with the documented factory hook, then ask for the `"saihm"` storage spec:

```python
from crewai import Memory
from crewai.memory.storage.factory import set_memory_storage_factory
from saihm_adapters import SaihmStorageBackend

# Route CrewAI's memory through SAIHM. Return None for specs you don't handle so
# CrewAI's built-in selection still works for everything else.
set_memory_storage_factory(lambda spec: SaihmStorageBackend() if spec == "saihm" else None)
memory = Memory(storage="saihm")  # give it to a crew: Crew(agents=..., tasks=..., memory=memory)
# (local blind sandbox by default; set SAIHM_ENDPOINT_URL to go live, see below)
```

> Already on MCP? Any MCP host (Claude Code, Cursor, your own client) can use the same store directly — see [demo-claude-code](https://github.com/SAIHM-Admin/demo-claude-code). This repo is the native CrewAI path.

### A note on retrieval (SAIHM is a *blind* store)

SAIHM's endpoint only ever holds ciphertext, so it cannot run a server-side vector index. Retrieval is therefore **client-side**: `search` ranks by cosine over the embedding CrewAI stored on each record (persisted in the sealed cell), and falls back to recency when no embedding is present (as in the offline demo). Exact recall (`get_record`, `list_records`) and **erasure** (`delete`, `reset` → crypto-shred) are always exact. That client-side boundary is the privacy guarantee. The store you don't trust never sees your plaintext or your query.

## Why this matters

A per-vendor or per-framework "memory" locks your context in one place. SAIHM gives you memory that is:

1. **Yours / portable.** One live store grounds every model (Claude, GPT, DeepSeek, Qwen, Kimi, GLM, your own agent) **and** every framework adapter — no per-tool export, no lossy import.
2. **Non-custodial.** Every record is sealed client-side by the Node sidecar; the endpoint only ever holds ciphertext and never sees your keys. Python does no crypto.
3. **Provably erasable.** `delete`/`reset` crypto-shred records. Each wrapped key is destroyed, so the stored bytes become unrecoverable noise and every later read returns nothing (GDPR Art. 17).

## Go live against the real SAIHM service

The local sandbox is a throwaway stand-in so you can try the protocol offline — it is **not** the SAIHM service and stores nothing beyond the current process. To run against the real, hosted, blind endpoint:

1. **Start free — no card.** Create your identity once:

   ```
   npx -y @saihm/mcp-server-pro free-join
   ```

   It shows a link and a short code: open the link, sign in to GitHub, enter the code and approve. The command then saves your key in a file only you can read. Paid plans and prices are on the [pricing page](https://saihm.net/pricing).
2. Point the demo at the service, and the same code goes live:

   ```
   export SAIHM_ENDPOINT_URL=https://saihm.net/mcp
   python demo.py
   ```

Your key stays in its key file, which the sidecar reads; the endpoint only ever receives ciphertext. If the sign-in was not finished, the demo stops at start-up with `SaihmNoIdentityError` and tells you what to run. The [saihm-adapters README](https://github.com/SAIHM-Admin/saihm-adapters#start-free--one-command) has the details. With the default free-join key file, the sidecar also keeps a local copy of your memories, so recall is fast. That copy is not encrypted, and only your user account can read it. Setting `SAIHM_RECALL_CACHE=0` in every app that uses this key, MCP hosts included, stops new copies. A copy written earlier stays, and `backend.delete` and `backend.reset` no longer update it. To remove it, delete `~/.saihm/recall.*`, or `recall.*` in `SAIHM_HOME` if you set it; with `SAIHM_RECALL_CACHE_PATH`, delete that file and its `.lock` and `.tmp.*` files too ([details](https://github.com/SAIHM-Admin/saihm-adapters#how-it-works)).

## How it works

- The **Node sidecar** that ships with `saihm-adapters` exposes four MCP tools — `saihm_remember`, `saihm_recall`, `saihm_forget`, `saihm_status` — and seals every cell before it leaves your machine.
- `SaihmMemoryClient` spawns that sidecar once and keeps a single long-lived MCP session, exposing blocking `remember` / `recall` / `forget` / `status`. `SaihmStorageBackend` maps each CrewAI `MemoryRecord` to one sealed cell over it (with async `asave`/`asearch`/`adelete` wrappers).
- Only opaque ciphertext leaves your machine. With no `SAIHM_ENDPOINT_URL`, the sidecar talks to a local *blind operator* that stores and returns ciphertext and **never holds a key**.

## Built on / see also

- **[saihm-adapters](https://github.com/SAIHM-Admin/saihm-adapters)** — the library: LangChain, LangGraph, LlamaIndex, RAG, CrewAI and AutoGen adapters over one store.
- **[saihm-langgraph-demo](https://github.com/SAIHM-Admin/saihm-langgraph-demo)** — the same store as a LangGraph `BaseStore`.
- **[saihm-langchain](https://github.com/SAIHM-Admin/saihm-langchain)** — the same store for LangChain (`BaseChatMessageHistory`) and LlamaIndex (`BaseMemory`).
- **[saihm-autogen](https://github.com/SAIHM-Admin/saihm-autogen)** — the same store as an AutoGen `Memory`.
- **[demo-cross-model-memory](https://github.com/SAIHM-Admin/demo-cross-model-memory)** — one memory across Claude, DeepSeek, Qwen, Kimi, GLM, and GPT.
- **[demo-claude-code](https://github.com/SAIHM-Admin/demo-claude-code)** — SAIHM as an MCP server for Claude Code, Cursor, and any MCP host.
- **[All demos + landing page](https://saihm-admin.github.io/saihm-demos/)**.
- **Learn more:** [AI memory needs a standard](https://saihm.net/blog/2026-05-18-ai-memory-needs-a-standard) · [What makes SAIHM different](https://saihm.net/blog/2026-05-31-what-makes-saihm-different).
- **Join SAIHM:** [saihm.net/join](https://saihm.net/join).

## License

Apache-2.0 © SAIHM
