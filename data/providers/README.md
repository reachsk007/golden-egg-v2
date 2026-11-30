# Data providers

The importable package is `data`. Its frozen dataclasses in
[`schemas.py`](../schemas.py) provide immutable, typed Python records with
runtime validation and require no serialization library. Provider interfaces
in [`base.py`](base.py) use structural typing through `Protocol`.

To add a vendor, implement the relevant protocol in one adapter file here.
Keep vendor dependencies, URLs and field mapping in that adapter. Return the
internal records with stable security IDs where applicable and tag each with
its data tier. Normalize timestamps to UTC. Use documented publication time
when available and first observation otherwise. Filings also require SEC
acceptance at or before the query cutoff. Preserve original records alongside
amendments and keep revised observations as distinct records.

Run the same contract cases against the new adapter using fixture responses
for its upstream data. Cover inclusive query dates, publication and
observation cutoffs, amendments where applicable and schema validation. Run
`uv run --locked pytest tests/test_provider_contracts.py tests/test_vendor_boundaries.py`
from the repository root. Update the import guard's module and domain lists
if the adapter introduces a new vendor. The guard checks static Python
imports and literal known hostnames.

The in-memory implementations in [`fake.py`](fake.py) serve the tests and
accept synthetic records from [test fixtures](../../tests/fixtures/).
