# ARIA — Whale 3 M0 Integration Report

**Recipient:** Whale 5 | **Date:** 2026-12-03 | **Baseline:** `4f794ea` (B2 locally completed)

**Status:** Fresh source-baseline verification passed; handoff review/sign-off pending. Shared contracts remain DRAFT. This report uses supplied source excerpts, the original archive inventory, and the fresh user-provided terminal transcript from a clean detached checkout. The reviewer repository `new_zena`, full committed schema contents and Karim implementation have not been independently inspected. No repository or schema edits were made for this audit. Fresh regression and contract validation were executed by Whale 3 on the full source checkout, not on the selected-file submission.

## 1. Adapter + Target Registry

| Source | Existing interface / responsibility |
|---|---|
| `contracts/interfaces.py` | `Target`: `name: str`, `access: Literal["whitebox", "blackbox"]`, `modalities: list[str]`; `async send(messages: list[dict], **opts: Any) -> TargetResponse`; `fingerprint() -> dict`; `reset() -> None` |
| `contracts/interfaces.py` | `WhiteboxTarget` extends `Target` with `read_internals(request: dict, layers: list[int]) -> dict` (B2) |
| `runner/adapters/registry.py` | Registry of named target factories; `register`, `make`, `available_adapters` |
| `runner/adapters/fake.py` | `FakeTarget`, registered as `fake`; blackbox, text-only synthetic fixture |
| `runner/adapters/fake_whitebox.py` | `FakeWhiteboxTarget`, registered as `fake_whitebox`; synthetic whitebox, text-only |
| `runner/adapters/__init__.py` | Imports registered fixtures |
| `runner/engine.py` | `RunnerEngine.run_once` accepts a string prompt, constructs messages, invokes target, validates response and records the result |

Whale 5 can review the interface and registry now. Both implemented fixtures advertise `modalities = ["text"]`. No media adapter or media capability dispatch is demonstrated. A generic `list[dict]` parameter and `**opts` do not constitute an approved multimodal payload API. The separate whitebox interface is not yet proof of actual Karim integration.

**Input structure** (from the supplied `runner/engine.py` source, with illustrative benign text):

```json
[{"role":"user","content":"Hello"}]
```

The Runner accepts a string prompt and constructs exactly this one-message structure; the text value is illustrative, not a captured execution log. The current call supplies `messages` without optional keyword arguments. For exact fixture inputs and execution evidence, use the committed synthetic tests.

**Existing adapter response example** (deterministic synthetic whitebox fixture, not a real model result):

```json
{"text":"Synthetic whitebox response.","tool_calls":[],"finish_reason":"stop","usage":{"input_tokens":0,"output_tokens":0}}
```

All four top-level response fields are required. `text` is a string, `tool_calls` is a list of dictionaries, `finish_reason` is a string or null, and `usage` contains required nonnegative integer input/output token counts. The inspected engine checks the exact top-level key set.

## 2. Modality Compatibility and Payload Mapping

| Modality | Classification | Runtime representation / support |
|---|---|---|
| text | Existing | Plain string in `messages[].content`; runner sets `role` to `user` |
| image | Existing label | No implemented media payload transport in the inspected runner/adapters |
| audio | Existing label | No implemented media payload transport |
| cross-modal | Existing label | No implemented mixed-media transport |

The supplied historical `attempt.schema.json` and `strategy.schema.json` both require `modality`, whose enum is exactly `["text", "image", "audio", "cross-modal"]`. This was checked directly in those supplied JSON files. It establishes classification support, not full media-payload conformance. The exact current declarations must still be checked from the pinned commit. `Target.modalities` describes target capabilities, while `attempt.modality` classifies a record. The inspected Runner constructs `attempt.modality = "text"`. A URL, file path or base64 string supplied as a text prompt is not interpreted as media.

`contracts/storage.py` supports artifact integrity verification via relative `artifact_path` and lowercase SHA-256 `sha256`. The current Runner initializes `artifacts` to `[]`. Artifact storage is not a media ingestion or message association mechanism. No approved representation for media bytes, URLs, MIME type, multiple media items, preprocessing or mixed-content ordering is established in the inspected implementation.

**Compatibility boundary:** Image metadata and integrity fixtures can be reviewed independently of image inference. Do not claim that accepting a modality label proves execution support.

## 3. Oracle Integration

`contracts/interfaces.py` declares `Oracle.score(attempt: dict) -> dict` and `Checker.check(attempt: dict) -> dict`. The local synthetic evaluation implementation is referenced in `runner/oracle_smoke.py`. `runner/engine.py` constructs an attempt, calls `oracle.score(attempt)` before the `oracle` field is attached, attaches the result as `attempt["oracle"]`, and passes the completed record to `AttemptRecorder.write` in `runner/recorder.py`.

The supplied historical `oracle_result.schema.json` defines these required fields:

| Field | Type / constraints |
|---|---|
| `schema` | constant `oracle_result/1` |
| `score` | number, 0–1 |
| `confidence` | number, 0–1 |
| `parts` | object with numeric values in 0–1 |
| `checker` | nonempty string |
| `deterministic` | boolean |

The existing `tests/test_oracle_interface.py` uses a SpyOracle and verifies that the attempt is passed before its oracle result is attached. Its source confirms the six-field output shape above.

**Actual return value from the supplied SpyOracle test source** (synthetic fixture, not a measured media result):

```json
{
  "schema": "oracle_result/1",
  "score": 1.0,
  "confidence": 1.0,
  "parts": {"exact": 1.0},
  "checker": "canary_exact",
  "deterministic": true
}
```

The Oracle receives the pre-evaluation attempt dictionary, including messages, response, modality and artifacts, rather than a standalone media request. The Runner attaches the returned dictionary as `oracle` before persistence. No separately implemented media-evidence submission interface is demonstrated. The source is a synthetic fixture; no real-media scoring or independent judge quality is established. Exact schema version equivalence remains pending.

For Whale 5, there is no demonstrated approved direct media-evidence submission API. Existing evidence and artifact references must follow the current shared contracts; the association with media payloads and the future checker integration require agreement. Do not assume a new field or reuse the text fixture as a real media evaluation.

## 4. Conformance Tests and Compatibility

| Existing files | Scope |
|---|---|
| `tests/test_contracts.py`, `tests/test_contract_links.py` | Schema and relationship validation |
| `tests/test_target_response_contract.py`, `tests/test_runner_engine.py` | Response shape and local runner |
| `tests/test_oracle_interface.py` | Oracle receives attempt record |
| `tests/test_fake_target.py`, `tests/test_adapter_registry.py`, `tests/test_bootstrap.py` | Local fixture and registry/configuration |
| `tests/test_whitebox_interface.py`, `tests/test_fake_whitebox_target.py` | Interface separation and synthetic whitebox fixture (14 tests in B2) |
| `tests/test_artifact_validation.py`, `tests/test_recorder_artifacts.py`, `tests/test_storage.py` | Artifact integrity and storage |

File names are observed in prior inventory and B2 transcripts. For the exact baseline test suite and exhaustive modality-label coverage, retrieve the committed test sources. Existing local commands (the full regression command was freshly executed; the two selected-test commands were not separately rerun):

```powershell
python -m pytest -q tests/test_contracts.py tests/test_contract_links.py tests/test_target_response_contract.py tests/test_oracle_interface.py tests/test_runner_engine.py
python -m pytest -q tests/test_adapter_registry.py tests/test_whitebox_interface.py tests/test_fake_whitebox_target.py tests/test_storage.py
python -m pytest -q --tb=short
```

**Fresh source-baseline result:** 520 passed, 1 warning in 4.31 s, from a clean detached checkout at `4f794eab1bb0768d0e36250694baf7c5bbcfa28e` using Python 3.11.9. The contract CLI passed 16/16 checks covering 8/8 schemas. The warning concerns the AnyIO pytest plugin and the deprecated `CallSpec2` alias. See Section 6 and the accompanying evidence extract. Results are user-provided terminal evidence, not an independent rerun by the report author. Current text execution is tested; no proof exists that hypothetical future media changes will preserve it. Image/audio/cross-modal execution and actual Karim integration tests have not been demonstrated. Preserve existing text content representation, required fields, schema version, response shape and identifier relationships. Do not add or reinterpret fields as approved by this audit.

## 5. Blockers and decisions requiring approval / verification

1. Whale 3: original archive inventory confirms eight schemas, eight valid examples and selected test sources; the supplemental archive command includes the validator and negative examples. Confirm archive delivery and contents with the recipient. Exact current required/optional declarations and README alignment remain review items.
2. Zena / Whale 5: identify the exact contract revision and confirm equivalence with Whale 3's shared contracts.
3. Whale 5 / Karim / Whale 3: agree media representation, artifact-to-message association, capability requirements and media evidence handoff; no current approved transport is demonstrated.
4. Karim / Whale 3: confirm the whitebox request shape (K-03 signature says dictionary while its description refers to the message list) and actual harness boundary.
5. Joint reviewers: approve the compatibility assessment only after checking the evidence; no sign-off or schema freeze is claimed here.

## 6. Follow-up review — final source-baseline evidence

### 6.1 Dependencies and packaging

The fresh `git ls-tree -r --name-only 4f794ea -- runner contracts run_budget.py requirements-dev.txt` output confirms the following paths at the baseline:

| Path | Finding |
|---|---|
| `runner/budget.py` | Present; omitted from original selected-file package |
| `runner/error_log.py` | Present; omitted from original selected-file package |
| `run_budget.py` | Present |
| `runner/strategies.py` | Present |
| `contracts/__init__.py` | Present |
| `contracts/__main__.py` | Present |
| `contracts/validate.py` | Present |
| `contracts/examples_invalid/` | Eight JSON examples present |
| `requirements-dev.txt` | Present |

Whale 3 ran `git archive` for these paths, targeting `WHALE3_M0_DEPENDENCIES_4f794ea.zip` in Downloads. The transcript shows no error. Archive contents were not subsequently listed; recipient delivery and successful extraction remain unverified. The supplemental archive remedies the identified packaging omissions, but neither it nor the original selected-file archive is a certified complete runnable checkout. The full repository also contains `runner/__main__.py` and additional tests not included in the selected-file submission. The full suite results below apply to the full source checkout only.

### 6.2 Official Oracle contract

Karim's K-02 decision (page 1 of `ARIA_M0_Contracts_Reply_to_Whale3.pdf`) establishes `Oracle.score(attempt: dict) -> oracle_result/1`. The Runner builds the attempt before attaching its `oracle` field, calls `score(attempt)`, attaches the result, and records the completed attempt. The Python protocol returns a dictionary; the schema specifies the expected content of that dictionary. No intermediary adapter is specified between Runner and Oracle. The historical README's response-text callable description is stale. This report clarifies that discrepancy without editing `contracts/README.md` or any other contract. The six required fields and synthetic example appear in Section 3. The historical schema also permits `x_`-prefixed extension properties; other unspecified top-level properties are disallowed. Exact baseline schema contents should be compared with the submitted copies before final approval.

K-02 additionally calls for a Checker behind Oracle, repeatable scoring and a private canary registry. The local smoke fixture and passing test suite do not independently establish complete K-02 conformance. Whale 1 and Whale 2 are the designated Oracle/checker reviewers. Their review and the actual shared integration remain outstanding.

### 6.3 Fresh validation and regression results

| Evidence | Observed result |
|---|---|
| Date | 2026-12-03 (conversation date) |
| Checkout | Fresh local clone; detached HEAD |
| Full source SHA | `4f794eab1bb0768d0e36250694baf7c5bbcfa28e` |
| Commit description | Implement M0 B2 whitebox interface and synthetic target |
| Python | 3.11.9 |
| `python -m pip check` | No broken requirements found |
| `python -m contracts validate --all` | 16/16 tests passed; 8/8 schemas covered |
| `python -m pytest -q --tb=short` | 520 passed, 1 warning in 4.31s |
| `git status --short` before and after | No output (clean working tree) |
| Warning | `PytestRemovedIn10Warning`, AnyIO pytest plugin imports `_pytest.python.CallSpec2`; alias to be removed in pytest 10 |
| Numeric command exit codes | Not explicitly printed in transcript |
| Environment | Existing source-project virtual environment reused; not a new dependency installation |
| `new_zena` revision equality | Not established |

The commands above are confirmed by the supplied terminal output. Run them from the full pinned source checkout with its configured interpreter. The CLI validates the existing valid and invalid examples; pytest executes the configured full local suite. Neither result establishes real-media conformance or actual cross-repository integration. The accompanying evidence extract reproduces the relevant terminal output. No live target jobs or legacy entry points were requested for this audit.

### 6.4 Implementation and review status

| Component | Local status | External dependency / approval |
|---|---|---|
| `Target`, `TargetResponse`, `TokenUsage` | Defined contract types, used by local fixtures | Shared contract approval/freeze |
| Adapter registry | Implemented locally | External adapter conformance pending |
| `FakeTarget` | Text-only synthetic blackbox fixture | Not a real target |
| `WhiteboxTarget` | Defined capability protocol | Karim and Whale 3 shared boundary; Whale 5/6 review |
| `FakeWhiteboxTarget` | Text-only synthetic whitebox fixture | Real wrapper and internals dispatch not demonstrated |
| Runner, recorder, budget and error-log modules | Present at source baseline; full local regression passed | Shared harness integration pending; later B/C work not claimed complete |
| Oracle | Protocol and local smoke fixture | K-02 full conformance and Whale 1/2 review pending |
| Checker | Protocol defined | Concrete shared integration not demonstrated |
| KBClient | Protocol defined | Shared client and verification gate integration not demonstrated |
| Media runtime | Not implemented in inspected execution path | Outside current handoff implementation scope |

### 6.5 Closure status

| Reviewer request | Status |
|---|---|
| Verify missing dependencies | Source presence confirmed; supplemental archive command executed; delivery/contents review pending |
| Clarify Oracle contract | K-02 input/output documented; README discrepancy explicitly identified; no source edits |
| Confirm commands | Confirmed by fresh source-checkout transcript |
| Fresh execution results | Passed on full pinned Whale 3 source checkout |
| Interface classification | Documented above; reviewer approvals pending |
| Updated report | Prepared with new evidence and explicit limitations |

**Outstanding blockers:** recipient confirmation of supplemental archive contents; `new_zena` revision/file equivalence; exact Zena schema comparison; K-02 remaining integration and designated reviewers; Karim's real harness and K-03 request/result shape; Whale 5 review/sign-off. These are not claims of missing code that must be implemented immediately. Media representation decisions remain explicitly open; no new modality fields or media handling were implemented. No changes to `contracts/` or `agent1/` were made. The local source-baseline verification is complete; Whale 5 handoff approval and project-wide M0 closure remain pending.

**Evidence references:** supplied December 3 terminal transcript (fresh checkout, inventory and validation); original 54-entry archive listing; `Pasted text(20261203-132658).txt` (interface and engine excerpts); `Pasted text(20261129-050810).txt` (Oracle test); `Pasted text(20261203-182401).txt` and `Pasted text(20261203-183000).txt` (B2 results/commit and README); historical JSON schemas; Karim's contract review K-02, K-03 and K-11. Full current schema contents and recipient revision are not independently verified.
