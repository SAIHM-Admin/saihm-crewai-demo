#!/usr/bin/env python3
"""SAIHM memory for CrewAI — route CrewAI's memory through a store you own, with erasure you can prove.

    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt     # saihm-adapters[crewai]; needs Node.js >= 24.13.1 on PATH
    python demo.py                      # runs offline against a local blind sandbox; no account

Go live, free to start (no card): create your identity once, then point the demo at the hosted,
blind endpoint:
    npx -y @saihm/mcp-server-pro free-join
    export SAIHM_ENDPOINT_URL=https://saihm.net/mcp
Your key stays in the key file free-join saves; the endpoint only ever sees ciphertext.
"""
import os
import sys
import uuid

from crewai.memory.storage.backend import StorageBackend
from crewai.memory.storage.factory import resolve_memory_storage, set_memory_storage_factory
from crewai.memory.types import MemoryRecord

from saihm_adapters import SaihmMemoryClient, SaihmStorageBackend


def rule():
    print("-" * 72)


# This run's own scope, new on every run: the demo reads and writes only under it.
SCOPE = f"/demo/{uuid.uuid4().hex[:12]}"

# The id of every record this run saves, recorded before the save. The cleanup erases exactly
# these records, never a whole scope, so a record of yours is never touched.
SAVED = []


def clean_up(backend):
    # (4) delete(record_ids=...) crypto-shreds the records this run saved, after a failed step too,
    #     so a live run leaves none of them in your store. Returns the ids still there.
    rule(); print("(4) delete(record_ids=...) crypto-shreds the rest of this run's records:"); rule()
    if SAVED:
        backend.delete(record_ids=list(SAVED))
    left = [i for i in SAVED if backend.get_record(i) is not None]
    print("records this run saved that are still stored:", len(left))
    for i in left:
        r = backend.get_record(i)
        print(f"   - {r.content}  [id={r.id[:8]} scope={r.scope}]")
    print()
    return left


def main():
    live = bool(os.environ.get("SAIHM_ENDPOINT_URL"))
    client = SaihmMemoryClient()  # one store; reads SAIHM_* env for live mode automatically
    backend = SaihmStorageBackend(client=client)
    failure = None
    try:
        rule(); print("SAIHM memory for CrewAI"); rule()
        print("endpoint :", "hosted SAIHM (LIVE)" if live else "local blind sandbox")
        print("status   :", client.status())
        print("custody  : non-custodial (the endpoint stores ciphertext only; it holds no key)")
        print("backend  : implements crewai StorageBackend protocol:", isinstance(backend, StorageBackend))
        print("scope    :", SCOPE, "(new for each run; the demo reads and writes only under it)")
        print()

        # How you wire it into CrewAI — the documented factory hook. No LLM needed to show it
        # resolves: register once at startup, then the "saihm" storage spec routes through SAIHM.
        set_memory_storage_factory(lambda spec: backend if spec == "saihm" else None)
        print('register : resolve("saihm") routes to our backend:', resolve_memory_storage("saihm") is backend)
        print('         : resolve("other") is None (defers to built-in):', resolve_memory_storage("other") is None)
        print()

        # 1) Save three personal facts as CrewAI MemoryRecords (sealed client-side).
        rule(); print("(1) save() — three CrewAI records, sealed into SAIHM:"); rule()
        facts = [
            "My name is Dana Okafor.",
            "I am allergic to penicillin.",
            "I am building a Rust ray tracer called Lumen.",
        ]
        records = [MemoryRecord(content=f, scope=f"{SCOPE}/dana", categories=["personal"]) for f in facts]
        SAVED.extend(r.id for r in records)
        backend.save(records)
        print(f"Sealed {backend.count(scope_prefix=SCOPE)} records. list_records (newest first):")
        for r in backend.list_records(scope_prefix=SCOPE):
            print(f"   - {r.content}  [id={r.id[:8]} scope={r.scope}]")
        print()

        # 2) Retrieval. SAIHM is blind, so ranking is client-side; exact recall is exact.
        rule(); print("(2) search() + get_record():"); rule()
        hits = backend.search(query_embedding=[], scope_prefix=SCOPE, limit=3)
        print("search(SCOPE) returns", len(hits), "records (recency-ranked offline):")
        for r, s in hits:
            print(f"   - {r.content}  (score={s:.2f})")
        pen = records[1]  # the penicillin record this run saved
        print("get_record(id) ->", backend.get_record(pen.id).content)
        print()

        # 3) Provable erasure — delete crypto-shreds; the record is gone, not hidden.
        rule(); print("(3) delete() — crypto-shred the medical record:"); rule()
        removed = backend.delete(record_ids=[pen.id])
        print(f"delete(record_ids=[{pen.id[:8]}...]) removed {removed} record(s) (crypto-shredded).")
        print("count now:", backend.count(scope_prefix=SCOPE))
        print("get_record(that id) now returns:",
              "NOTHING (crypto-shredded)" if backend.get_record(pen.id) is None else "STILL PRESENT (unexpected)")
        if backend.get_record(pen.id) is not None:
            failure = "erasure failed: the deleted record is still stored"
        print()
    finally:
        try:
            if clean_up(backend) and failure is None:
                failure = "cleanup failed: a record this run saved is still stored"
        finally:
            set_memory_storage_factory(None)
            client.close()
    if failure:
        sys.exit(failure)

    rule()
    print("CrewAI memory, in a store you own — with erasure you can prove.")
    print("Try it live, free: npx -y @saihm/mcp-server-pro free-join, then SAIHM_ENDPOINT_URL=https://saihm.net/mcp (see README). Plans: https://saihm.net/pricing")
    rule()


if __name__ == "__main__":
    main()
