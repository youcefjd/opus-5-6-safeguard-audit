"""Batch backends. MockBackend is the default and makes no network calls.
LiveBackend talks to the Anthropic Message Batches API and refuses to start unless the
user has explicitly enabled it with AUDIT_ALLOW_API=1. The API key is read by the SDK from
ANTHROPIC_API_KEY; this code never reads, prints or stores it."""
import itertools
import os


class LiveAPINotAllowed(RuntimeError):
    pass


class MockBackend:
    """Simulates the batch lifecycle. `scenario(meta, attempt)` returns the `result` object
    for one request, shaped like the API's (type succeeded/errored/expired/canceled)."""

    def __init__(self, scenario, meta_by_custom_id):
        self.scenario = scenario
        self.meta = meta_by_custom_id
        self.batches = {}
        self.attempts = {}
        self._ids = itertools.count(1)
        self.created = []  # for tests

    def create(self, requests):
        bid = f"msgbatch_mock_{next(self._ids):04d}"
        self.batches[bid] = [r["custom_id"] for r in requests]
        self.created.append((bid, [r["custom_id"] for r in requests], [r["params"] for r in requests]))
        return bid

    def retrieve(self, batch_id):
        return {"id": batch_id, "processing_status": "ended"}

    def results(self, batch_id):
        out = []
        for cid in self.batches[batch_id]:
            a = self.attempts.get(cid, 0)
            self.attempts[cid] = a + 1
            res = self.scenario(self.meta[cid], a)
            if res is not None:  # None simulates a missing result line
                out.append({"custom_id": cid, "result": res})
        return list(reversed(out))  # results are not in request order (DOC-BATCH)


class LiveBackend:
    def __init__(self):
        if os.environ.get("AUDIT_ALLOW_API") != "1":
            raise LiveAPINotAllowed(
                "Live API calls are disabled. The user must approve, then set AUDIT_ALLOW_API=1.")
        from .credentials import make_client  # key from .env.audit, passed explicitly (D-045)
        self.client = make_client()

    def __repr__(self):
        return "LiveBackend()"  # never include client or credentials

    def create(self, requests):
        return self.client.messages.batches.create(
            requests=[{"custom_id": r["custom_id"], "params": r["params"]} for r in requests]).id

    def retrieve(self, batch_id):
        return self.client.messages.batches.retrieve(batch_id).model_dump(mode="json")

    def results(self, batch_id):
        return [r.model_dump(mode="json") for r in self.client.messages.batches.results(batch_id)]
