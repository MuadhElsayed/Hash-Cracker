# HashCrypt — Project Documentation & Discussion Guide

**Hash identification and password-auditing toolkit**

Software version 2.1.0 · Repository commit `225925d` · Python 3.9–3.13

<!-- /cover -->

## Document Control

| Field | Value |
|---|---|
| Document title | HashCrypt — Project Documentation & Discussion Guide |
| Document ID | HC-DOC-2026-002 |
| Document version | 2.0 (concise edition) |
| Software version | 2.1.0 |
| Source repository | `github.com/MuadhElsayed/Hash-Cracker` |
| Reference commit | `225925d` (12 November 2026) |
| Date of issue | 5 December 2026 |
| Reference environment | Kali GNU/Linux, Python 3.13.12, 2 vCPU |
| Classification | Project deliverable |

### Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | November 2026 | Concept, phase breakdown and requirements baseline |
| 1.0 | 2026-11-12 | First complete repository release and documentation baseline |
| 2.0 | 2026-12-05 | Concise presentation edition aligned to commit `225925d` |

---

## Abstract

HashCrypt is a Python toolkit that identifies unknown cryptographic hashes and
recovers their plaintext through dictionary and brute-force searches. It provides a
command-line console, an optional Flask dashboard, and a local SQLite audit log. The
system is organised into four functional phases — identification, candidate search,
interfaces and audit storage — supported by visual-identity and quality-assurance
phases.

Identification combines digest length and character-set fingerprints with fifteen
structural markers for formats such as bcrypt, Unix crypt, Argon2, PBKDF2 and NTLM.
The engine supports fourteen algorithm names, including MD5, NTLM, SHA-1, SHA-2,
SHA-3 and BLAKE2. Dictionary work is divided into ordered chunks; with `-p` those
chunks run in worker processes. Brute force partitions each keyspace arithmetically,
so workers scan disjoint index ranges without materialising the candidate space.
Every completed session is written to SQLite, and searches can be stopped
cooperatively from the terminal or dashboard.

The final repository passes all **31 self-tests**, runs on Python 3.9 through 3.13 in
CI, and sustains roughly **50,000–130,000 candidate hashes per second** on a shared
two-vCPU reference machine, depending on algorithm and execution mode. This document
records the requirements, design, implementation, verification, measured results,
operating instructions and discussion material for the project.

### Reading Guide

Sections 1–4 establish the problem, theory, requirements and design. Section 5 maps the
implementation to the six project phases. Sections 6–7 present verification and measured
results. Section 8 is the operator guide, and Section 9 states the security, legal and
engineering limits. Appendices A–E provide the command reference, database schema,
repository layout, complete test log and discussion notes.

---

## Table of Contents

<!-- TOC -->

---

# 1. Introduction

## 1.1 Overview

Authentication systems normally store a cryptographic digest of each password rather
than the password itself. During a security assessment, forensic examination or
controlled laboratory exercise, the reviewer is therefore presented with opaque
strings such as:

```text
e10adc3949ba59abbe56e057f20f883e
8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92
$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iK8i
```

HashCrypt automates the workflow that follows: identify the likely algorithm, choose a
compatible search strategy, run the search with one or more workers, show live
progress, allow cancellation, and record the outcome. The implementation favours
readability and portability: the command-line tool depends only on the standard
library, and every rule, partition and comparison can be inspected in source.

## 1.2 Problem Statement

Manual password recovery is repetitive and difficult to audit. A reviewer must answer
four questions for every digest:

- Which algorithm most likely produced this string?
- Which candidate set should be tested, and in what order?
- How can multiple CPU cores be used without testing the same candidate twice?
- What was attempted, how long it took, and what was recovered?

HashCrypt answers these questions in one consistent tool. It must work offline,
remain portable across Python versions, avoid mandatory third-party packages, and
avoid writing a misleading audit row when a search is interrupted.

## 1.3 Objectives

| ID | Objective | Measure of success |
|---|---|---|
| O1 | Identify common digest and structured-hash formats | 35 rules; correct top result for all test vectors |
| O2 | Implement dictionary and brute-force recovery | Both paths recover known plaintexts in tests |
| O3 | Use multiple cores without duplicated work | Disjoint chunks and index slices; parity checks |
| O4 | Support simple prefix and suffix salts | Prepend and append cases verified |
| O5 | Provide live progress and cancellation | Progress bar, rate, ETA, Ctrl+C and web Stop |
| O6 | Persist completed sessions | SQLite schema, history filters, aggregate statistics |
| O7 | Provide terminal and browser interfaces | Six CLI commands; five functional web endpoints |
| O8 | Remain portable and installable | Standard-library CLI; Python 3.9–3.13 CI; console entry point |

## 1.4 Scope

**Included:** identification of 20 digest signatures and 15 structured formats;
dictionary and brute-force search; threaded and process-based execution; simple
salts; CLI and local web dashboard; SQLite audit history; packaging, tests and CI.

**Excluded:** GPU acceleration, rule-based mutation, mask and hybrid attacks, rainbow
tables, adaptive-KDF cracking (bcrypt, Argon2, scrypt, PBKDF2), remote network
interaction, multi-user authentication and distributed operation. Structured formats
outside the engine are identified but reported as identification-only.

---

# 2. Theoretical Background

## 2.1 Cryptographic Hash Functions

A hash function *H* maps an arbitrary-length message to a fixed-length digest *H(m)*.
For password verification, the important properties are:

| Property | Meaning | Relevance |
|---|---|---|
| Determinism | The same input always gives the same digest | Verification is possible |
| Fixed output | Digest size depends only on the algorithm | Primary identification signal |
| Preimage resistance | Finding *m* from *H(m)* is computationally infeasible | Defines search difficulty |
| Avalanche effect | Small input changes alter many output bits | Outputs look uniformly random |
| Collision resistance | Finding two inputs with equal digests is infeasible | Prevents credential substitution |

Recovery does not break these properties. It enumerates plausible preimages, hashes
each guess and compares the result. The cost is therefore the size of the candidate
set multiplied by the cost of one hash evaluation.

## 2.2 Digest Sizes and Identification

| Algorithm family | Digest (bits) | Hex length | Origin |
|---|---:|---:|---|
| CRC32 | 32 | 8 | ISO 3309 (checksum, not cryptographic) |
| MD4 / MD5 / NTLM | 128 | 32 | RFC 1320, RFC 1321, MS-NLMP |
| SHA-1 | 160 | 40 | FIPS 180-4 |
| SHA-224 | 224 | 56 | FIPS 180-4 |
| SHA-256 / SHA3-256 / BLAKE2s | 256 | 64 | FIPS 180-4, FIPS 202, RFC 7693 |
| SHA-384 / SHA3-384 | 384 | 96 | FIPS 180-4, FIPS 202 |
| SHA-512 / SHA3-512 / BLAKE2b | 512 | 128 | FIPS 180-4, FIPS 202, RFC 7693 |

Identification is inference, not proof. MD5, NTLM, MD4, MD2 and RIPEMD-128 all pro-
duce 32 hexadecimal characters; SHA-256, SHA3-256 and BLAKE2s-256 all produce 64.
HashCrypt therefore ranks candidates and gives additional weight to self-describing
format markers such as `$2b$` (bcrypt), `$6$` (SHA-512 crypt) or `$argon2id$`.

## 2.3 Password Storage and Recovery Strategies

| Generation | Storage form | Consequence |
|---|---|---|
| 1 | Plaintext | Immediate disclosure |
| 2 | Unsalted fast hash | Precomputed tables and fast guessing |
| 3 | Salted fast hash | Precomputation defeated; guessing remains fast |
| 4 | Adaptive KDF | Per-guess cost deliberately high |

HashCrypt targets generations 2 and 3. It identifies generation-4 formats so the
reviewer knows an external, format-aware tool is required.

| Strategy | Principle | Status |
|---|---|---|
| Dictionary | Test words from a curated list | Implemented (`-w`) |
| Brute force | Enumerate a charset and length range | Implemented (`-b`, `-l`) |
| Simple salt | Prepend or append a known value | Implemented |
| Rules / masks / hybrid | Mutate or constrain candidates | Not implemented |
| Rainbow tables | Trade storage for precomputation | Not implemented |

## 2.4 Concurrency and Partitioning

Python's Global Interpreter Lock allows one thread to execute Python bytecode at a
time, so CPU-bound Python loops do not scale linearly with threads. Separate worker
processes bypass the GIL. HashCrypt uses both models where they are appropriate.

For a wordlist of *N* candidates divided among *K* workers, the chunk width is:

```text
chunk = ceil(N / K)
```

For a brute-force keyspace of size *S*, each worker receives a half-open interval:

```text
span    = ceil(S / K)
slice i = [i × span, min((i + 1) × span, S))
```

Hashing is independent per candidate, so no synchronisation is needed beyond progress
accounting and cancellation. This version uses ordered chunks in dictionary mode; when
`-p` is supplied, those chunks are submitted to a process pool. Without `-p`, the
chunks are scanned sequentially, a behaviour documented in the repository README.

## 2.5 Performance Metrics

| Metric | Definition | Use |
|---|---|---|
| Attempts | Candidates hashed | Progress and audit accuracy |
| Elapsed | Wall-clock seconds | Throughput calculation |
| Rate | Attempts ÷ elapsed | Engine comparison |
| ETA | Remaining candidates ÷ rate | Operator feedback |
| Success rate | Cracked sessions ÷ total sessions | Aggregate reporting |

---

# 3. Requirements Analysis

## 3.1 Stakeholders and Use Cases

| Stakeholder | Interest |
|---|---|
| Security auditor | Recover weak passwords and document the result |
| Forensics analyst | Classify unknown digests and test offline |
| System administrator | Validate password-policy strength against a wordlist |
| Reviewer / examiner | Inspect a compact, transparent implementation |
| Developer | Extend algorithms, interfaces or storage |

| ID | Use case | Preconditions | Main flow | Postcondition |
|---|---|---|---|---|
| UC-01 | Identify a digest | Hash available | Run `identify` | Ranked candidates printed |
| UC-02 | Dictionary search | Hash and wordlist | Run `crack -w` | Plaintext or exhaustion; logged |
| UC-03 | Brute-force search | Charset and lengths | Run `crack -b -l` | Plaintext or exhaustion; logged |
| UC-04 | Salted search | Salt and position | Add `--salt` | Salted plaintext; logged |
| UC-05 | Audit review | A completed session | Run `history` or `stats` | Rows and aggregates |
| UC-06 | Dashboard operation | Flask installed | Open page, submit, stop | Result and audit row |
| UC-07 | Reference digest | Known plaintext | Run `gen` | Digests printed |

## 3.2 Functional Requirements

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-01 | Report hash length and character set | Must | Implemented |
| FR-02 | Rank candidates by length and charset | Must | Implemented |
| FR-03 | Recognise structured formats by marker | Must | Implemented |
| FR-04 | Map the best candidate to a searchable algorithm | Must | Implemented |
| FR-05 | Run dictionary searches | Must | Implemented |
| FR-06 | Run brute-force searches | Must | Implemented |
| FR-07 | Support prefix and suffix salts | Should | Implemented |
| FR-08 | Use configurable thread workers | Must | Implemented |
| FR-09 | Use configurable process workers | Should | Implemented |
| FR-10 | Show live attempts, percentage, rate and ETA | Should | Implemented |
| FR-11 | Abort a search cooperatively | Must | Implemented |
| FR-12 | Persist completed sessions | Must | Implemented |
| FR-13 | Filter and list history | Should | Implemented |
| FR-14 | Aggregate session statistics | Should | Implemented |
| FR-15 | Provide a local web dashboard | Could | Implemented |
| FR-16 | Provide a web stop control | Should | Implemented |
| FR-17 | Generate reference digests | Could | Implemented |
| FR-18 | Return deterministic exit codes | Should | Implemented |

## 3.3 Non-Functional Requirements

| ID | Category | Requirement | Verification |
|---|---|---|---|
| NFR-01 | Portability | Python 3.9–3.13 without code changes | CI matrix |
| NFR-02 | Dependencies | Standard library only for the CLI | Isolated run |
| NFR-03 | Performance | ≈10⁵ hashes/s class on a 2-vCPU machine | Benchmark |
| NFR-04 | Responsiveness | Live progress without blocking the search | Manual and code review |
| NFR-05 | Reliability | All checks pass; aborted searches are not logged | Test suite |
| NFR-06 | Usability | One-command workflows; offline dashboard; no colour in pipes | Walkthrough |
| NFR-07 | Maintainability | One responsibility per module; readable core loops | Review |
| NFR-08 | Security | Loopback dashboard; parameterised SQL; no telemetry | Inspection |
| NFR-09 | Storage | Zero-administration embedded database | SQLite |
| NFR-10 | Extensibility | New digest names require a small registry change | Code review |

## 3.4 Constraints and Assumptions

- Python executes the hot loops, so throughput remains below compiled and GPU tools.
- Flask is optional and required only for the dashboard.
- Wordlists are supplied by the operator; the repository includes a 33-entry list.
- NTLM needs MD4. Some OpenSSL 3 builds omit it, so a pure-Python MD4 fallback is
  included and validated against reference vectors.
- The audit database contains recovered plaintexts and must be protected.
- The dashboard runs one job at a time and has no authentication layer.

---

# 4. System Design

## 4.1 Architecture

HashCrypt uses four layers with dependencies pointing downward.

```text
┌───────────────────────────────────────────────────────────────┐
│ PRESENTATION:  CLI console            Flask dashboard         │
├───────────────────────────────────────────────────────────────┤
│ ORCHESTRATION: identifier · cracker · storage · formatting    │
├──────────────────────────────┬────────────────────────────────┤
│ ENGINE: dictionary · brute   │ DATA: SQLite audit database    │
│ threads · processes · stop   │ crack_sessions · wordlist_stats│
└──────────────────────────────┴────────────────────────────────┘
```

## 4.2 Components

| Component | File | Responsibility |
|---|---|---|
| Identification | `hashcrypt/identifier.py` | Signature and marker tables, scoring, engine mapping |
| Search engine | `hashcrypt/cracker.py` | Algorithms, MD4/NTLM, dictionary, brute force, salts, abort |
| CLI | `hashcrypt/cli.py` | Arguments, banner, progress, command handlers, colours |
| Web application | `hashcrypt/webapp.py` | Routes, single-job state, background runner |
| Dashboard UI | `hashcrypt/templates/index.html` | Layout, styling, polling, history |
| Storage | `hashcrypt/storage.py` | Schema, logging, history and statistics |
| Tests | `tests/run_tests.py` | 31 checks across all four phases |
| Packaging | `pyproject.toml` | Metadata, console script, optional web extra |

## 4.3 Identification Pipeline

```text
input → trim → 15 structural regex markers
                    │ match → format name + 0.95–0.99 confidence, not searchable
                    ▼ no match
             charset classification
                    ▼
             20 digest signatures with matching length
                    ▼
             penalties: non-hex ×0.3, uppercase ×0.8
                    ▼
             descending score → best guess + engine mapping
```

The analyzer returns a `HashAnalysis` dataclass with the raw input, length, charset,
ordered candidates, best guess and an optional engine algorithm. A 32-hex digest
remains ambiguous; the CLI and web layers may try MD5 and then NTLM.

## 4.4 Dictionary Pipeline

```text
wordlist → load, strip, skip blanks, de-duplicate
        → chunk into ceil(N / workers) blocks
        → without -p: scan chunks sequentially
        → with -p:    submit chunks to ProcessPoolExecutor
        → salt → hash → compare → progress
        → match: report; no match: exhaustion; abort: no audit row
```

Each chunk is contiguous and non-overlapping. The process path shares a lock-protected
counter and an `mp.Event` stop flag through the worker initializer. This version's
non-process path is intentionally documented as sequential rather than presented as a
parallel thread pool.

## 4.5 Brute-Force Pipeline

For charset size *b* and lengths *m…n*, the keyspace is:

```text
|K| = Σ b^k   for k = m … n
```

Each length is partitioned into half-open arithmetic slices. A linear index is mapped
to a candidate by base-*b* decomposition:

```python
def _word_at_index(index, charset, length):
    base = len(charset)
    chars = []
    for _ in range(length):
        index, remainder = divmod(index, base)
        chars.append(charset[remainder])
    return "".join(reversed(chars))
```

Example: charset `abc`, length 3, keyspace 27. Index 0 → `aaa`, index 26 → `ccc`.
Two workers receive `[0,14)` and `[14,27)`, so every candidate is tested exactly once
and memory use is independent of keyspace size.

## 4.6 Cancellation and Progress

```text
Ctrl+C (CLI)                    Stop button (web)
      └──────────► threading.Event ◄──────────┘
                         │
          ┌──────────────┴──────────────┐
          ▼                             ▼
  thread / sequential            process workers
  check every 4096 candidates    shared mp.Event, checked every 4096
          │                             │
          └──────► SearchAborted ◄──────┘
                         │
            abort reported; no audit row
```

Thread-mode progress uses a lock-protected counter and a callback every 20,000
attempts. Process-mode progress samples a shared `mp.Value` every 250 ms. Counter
updates are batched every 4,096 candidates to reduce lock traffic.

## 4.7 Data Design

| Table | Purpose | Key columns |
|---|---|---|
| `crack_sessions` | One row per completed search, successful or not | `target_hash`, `hash_algo`, `found`, `attempts`, `rate_hps` |
| `wordlist_stats` | Cached wordlist metadata | `path`, `entries`, `bytes`, `last_used` |

Indexes on `target_hash` and `ts_utc` support repeated-hash and chronological queries.
All SQL uses parameter binding. The database is created on first use under
`data/audit_log.db`, which is excluded from version control.

## 4.8 Interface Design

```text
hashcrypt [--version] [--no-color] <command> [options]

identify <hash>
gen <word> [--algorithms ALGO ...]
crack <hash> [-w PATH] [-a ALGO] [-b CHARSET] [-l MIN MAX]
             [-t N] [-p] [--salt TEXT] [--salt-pos append|prepend]
             [--db PATH] [--no-log] [--note TEXT]
history [--found-only] [--algo ALGO] [--limit N] [--db PATH]
stats [--db PATH]
web [--host HOST] [--port PORT]
```

| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Dashboard page |
| POST | `/identify` | Rank candidates for a digest |
| POST | `/crack` | Start a background job |
| POST | `/stop` | Request cancellation |
| GET | `/status` | Poll the current or last job |
| GET | `/history` | Return the latest 25 audit rows |

Only one job may run at a time; a second submission receives HTTP 409.

## 4.9 Design Decisions

| Decision | Rationale | Trade-off |
|---|---|---|
| Pure Python and standard library | Portable, inspectable, zero setup | Lower throughput |
| `hashlib` backend | Hardware acceleration where available | MD4 may be absent on OpenSSL 3 |
| Separate thread and process modes | Demonstrates GIL behaviour and true parallelism | More code paths |
| Arithmetic keyspace slicing | Constant memory for huge keyspaces | Slightly more index logic |
| Chunked dictionary | Fewer synchronisation points | Coarse balancing |
| Cooperative stop flag | Safe exit between work units | Stop latency up to one batch |
| Embedded SQLite | No server, one file, transactional | Not multi-user |
| Optional Flask | Keeps CLI dependency-free | Extra install for the dashboard |
| Single web job | Simple, predictable state | No parallel web sessions |

---

# 5. Implementation by Phase

The repository delivers six phases: four functional phases plus visual identity and
quality engineering.

| Phase | Output | Verification |
|---|---|---|
| 1 — Identification | `identifier.py` — 35 rules | 11 checks |
| 2 — Search engine | `cracker.py` — dictionary, brute force, threads/processes | 16 checks |
| 3 — Interfaces | `cli.py`, `webapp.py`, dashboard template | Smoke tests, walkthrough |
| 4 — Audit storage | `storage.py` — schema and reporting | 4 checks |
| 5 — Visual identity | DANGER theme, generated banner, screenshot | TTY and pipe inspection |
| 6 — Quality | Tests, CI matrix, packaging | 31/31 green |

## 5.1 Phase 1 — Hash Identification

Two declarative tables drive identification. `HASH_TABLE` contains 20 digest
signatures keyed by output length and character set. A representative extract:

```python
HASH_TABLE = [
    {"name": "CRC32",   "length": 8,   "confidence": 0.60, "charset": HEX},
    {"name": "MD5",     "length": 32,  "confidence": 0.50, "charset": HEX},
    {"name": "NTLM",    "length": 32,  "confidence": 0.45, "charset": HEX},
    {"name": "MD4",     "length": 32,  "confidence": 0.30, "charset": HEX},
    {"name": "SHA-1",   "length": 40,  "confidence": 0.90, "charset": HEX},
    {"name": "SHA-256", "length": 64,  "confidence": 0.92, "charset": HEX},
    # ... SHA-224/384/512, SHA3 family, BLAKE2, RIPEMD, WHIRLPOOL, MD2
]
```

`STRUCTURAL_MARKERS` contains 15 regular expressions for self-describing formats:
md5crypt and APR1, SHA-256/512 crypt (with and without rounds), bcrypt, Argon2,
PBKDF2, SCRAM, hashcat `$NT$`, LM, NTLM pairs, MySQL and Blowfish/Eggdrop. A marker
match returns immediately with 0.95–0.99 confidence and `crackable = None`, because
the engine does not implement those KDF formats.

The scoring algorithm is:

```text
score = base_confidence × hex_penalty × case_penalty
```

Non-hex input for a hex signature is multiplied by 0.3; uppercase hex by 0.8.
Candidates are sorted descending. The confidence values encode distinctiveness, not
calibrated probability: 56 hex characters strongly suggest SHA-224, while 32 hex
characters are inherently ambiguous.

Example output:

```text
Input           : 8621ffdbc5698829397d97767ac13db3
Length          : 32
Character set   : lowercase hex
Best guess      : MD5
Candidates      : MD5 50%, NTLM 45%, MD4 30%, ...
Crackable via   : md5
```

## 5.2 Phase 2 — Search Engine

The registry exposes fourteen algorithm names:

```text
MD4 · MD5 · NTLM · SHA-1 · SHA-224 · SHA-256 · SHA-384 · SHA-512
SHA3-224 · SHA3-256 · SHA3-384 · SHA3-512 · BLAKE2b-512 · BLAKE2s-256
```

`resolve_algorithm()` accepts friendly spellings such as `SHA-256`, `sha3_256` and
`NTLM`. Salted `sha512crypt` is rejected with a clear message rather than being sent
to the wrong engine.

**NTLM and MD4.** NTLM is MD4 over the UTF-16LE encoding of the password. Some
OpenSSL 3 builds do not expose MD4 through `hashlib`, so the toolkit includes a
compact pure-Python MD4 implementation:

```python
def _md4(data: bytes) -> bytes:
    try:
        return hashlib.new("md4", data).digest()
    except (ValueError, TypeError, AttributeError):
        return _pure_md4(data)
```

The fallback implements all three MD4 rounds, little-endian loading, 64-byte block
padding and the RFC 1320 initial state. Four reference checks validate the empty
string, `a`, `abc` and the NTLM digest of `password`.

**Dictionary search.** `load_wordlist()` reads UTF-8 with replacement for undecodable
bytes, strips CR/LF, skips blanks and de-duplicates while preserving order. Work is
split with:

```python
def _chunkify(seq, n_chunks):
    n_chunks = max(1, min(n_chunks, len(seq)))
    size = (len(seq) + n_chunks - 1) // n_chunks
    return [seq[i:i + size] for i in range(0, len(seq), size)]
```

The default dictionary path scans those chunks sequentially. With `-p`, one future per
chunk is submitted to a `ProcessPoolExecutor`; each worker is initialised with the
target, algorithm, salt configuration, a shared counter, a lock and an `mp.Event`.
The parent samples progress and marks the run aborted when a worker raises
`SearchAborted`. The returned result dictionary is identical in both modes:
`found`, `plaintext`, `attempts`, `elapsed`, `rate`, `workers`, `engine`,
`total_candidates` and `aborted`.

**Brute-force search.** Each length is divided into contiguous arithmetic slices and
submitted to a `ThreadPoolExecutor` by default, or a `ProcessPoolExecutor` with `-p`.
Candidates are generated by base-*b* decomposition, so memory is independent of the
keyspace. Two workers over `abc` length 3 receive `[0,14)` and `[14,27)`.

**Probe loop.** Both paths share the same structure: apply the salt transform, hash
the candidate, compare with the lowercase target, bump progress every 4,096 attempts,
check the cooperative stop flag, and return the plaintext on the first match. NTLM
uses UTF-16LE; other hashes use UTF-8 with `surrogatepass` so unusual candidate strings
do not crash a worker.

**Salts.** `_salted()` returns `salt + word` for `prepend` and `word + salt` for
`append`. The CLI exposes both options, and the audit row stores the value.

**Correctness argument.** Chunks partition the wordlist; slices partition each
keyspace. Intervals are half-open and never overlap, every loop advances a finite
range, a match returns immediately, and cancellation raises within one 4,096-candidate
batch. Workers share only a counter and a stop flag; target and configuration are
immutable. The recovered plaintext depends only on the target and candidate set, not
on scheduling.

## 5.3 Phase 3 — Interfaces

The CLI is reachable as the `hashcrypt` console script, as `python3 -m hashcrypt`, or
as `python3 hashcrypt/cli.py`. The banner is generated at runtime, not stored as art:
a per-session hex-rain canopy, a two-deck pixel logotype (`HASH` over `CRYPT`) with a
256-colour red gradient, a DANGER ZONE divider, command chips, information rails with
session ID/process ID/core count, and a closing ribbon. The design width is 78
columns.

| Command | Behaviour |
|---|---|
| `identify` | Analyse and print the dataclass and confidence bars |
| `gen` | Print reference digests through the shared digest helper |
| `crack` | Analyse, choose algorithms, run dictionary then brute force, report and log |
| `history` | Print filtered audit rows |
| `stats` | Aggregate up to 10,000 rows into a policy view |
| `web` | Import Flask lazily and start the dashboard |

`crack` handles the MD5/NTLM ambiguity: when the digest is 32 hex characters and no
algorithm is forced, it tries MD5 and then NTLM, stopping at the first hit. A
successful run prints a framed report with password, algorithm, target, attempts,
elapsed time, rate and engine. Exhaustion prints attempts and suggestions. Exit codes
are stable: `0` cracked, `1` exhausted, `2` invalid configuration, `130` interrupted.

Live progress is a single redrawn line:

```text
[dict/MD5] ████████░░░░░░░░ 52.4%  10,480 / 20,000  54.8k h/s  ETA 00:00:09
```

Colour is enabled only when stdout is a TTY; `--no-color` is accepted before or after
the subcommand. Piped output is plain text.

**Dashboard.** Flask is imported behind a guard; the CLI never requires it. The app
holds a single job dictionary protected by a lock. Inputs are clamped defensively:
threads 1–64, minimum length 1–12, maximum length at most 10 and never below the
minimum. The background runner loads the wordlist (falling back to the bundled list),
repeats the CLI algorithm-selection policy, runs the dictionary phase and then the
brute-force phase if configured, writes the audit record unless aborted, and
publishes the final state. The browser polls `/status` and updates the progress bar,
counters and result card. The UI has no CDN dependencies and works offline.

The server binds to `127.0.0.1` by default and uses Flask's development server. It has
no authentication; binding to a routable interface exposes the cracking controls and
audit history.

![HashCrypt dashboard — target configuration and controls](dashboard_crop.png)

*Figure 1 — Dashboard target configuration and controls (repository screenshot).*

## 5.4 Phase 4 — Audit Storage

`AuditDB` creates the database directory and executes an idempotent schema. The main
table contains sixteen columns including the primary key:

```sql
CREATE TABLE IF NOT EXISTS crack_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc TEXT NOT NULL,
    hash_algo TEXT NOT NULL,
    target_hash TEXT NOT NULL,
    method TEXT NOT NULL,
    found INTEGER NOT NULL,
    plaintext TEXT,
    attempts INTEGER NOT NULL,
    total_candidates INTEGER NOT NULL,
    elapsed_sec REAL NOT NULL,
    rate_hps REAL NOT NULL,
    workers INTEGER NOT NULL,
    engine TEXT NOT NULL,
    wordlist TEXT,
    salt_used TEXT,
    user_note TEXT
);
```

Indexes cover `target_hash` and `ts_utc`. A second table, `wordlist_stats`, caches
path, entry count, byte size and last use, upserting on repeated runs.

Every completed search — successful or unsuccessful — becomes one row. Aborted
searches are deliberately not logged, because the attempt count would describe a
partial scan and the audit trail must not imply that the candidate set was exhausted.
Timestamps are stored in UTC. `history()` supports found-only, algorithm and limit
filters and returns rows newest first. `stats()` aggregates session count, cracked
count, total attempts, average elapsed time and best observed rate. The CLI `stats`
view adds success rate, total CPU time, per-algorithm counts, cracked-by-method
counts, the last session and tracked wordlists.

The database lives at `data/audit_log.db` and is ignored by Git. It contains recovered
plaintexts and is therefore sensitive; there is no automatic retention policy. A
custom path can be supplied with `--db` for both search and reporting commands.

## 5.5 Phase 5 — Visual Identity

The interface uses a unified DANGER identity across the terminal and the dashboard:
ember-red surfaces, a red gradient primary action, red progress bar, matching focus
rings, monospace technical labels and semantic green for recovered passwords. The CLI
banner is generated programmatically so its layout cannot drift, while the hex-rain
canopy and session identifier vary on each launch. Figure 1 is cropped from the
repository screenshot (`docs/dashboard.png`) and shows the target-configuration panel
and the start of the live session card; the full image also shows the recovered
result, copy control and audit table.

## 5.6 Phase 6 — Testing, CI and Packaging

`tests/run_tests.py` is a dependency-free harness with a `check(name, condition)`
helper. It exits non-zero if any check fails. The suite contains 31 checks: 11 for
identification, 16 for the engines and MD4 fallback, and 4 for storage.

GitHub Actions runs on every push to `main` or `master` and on every pull request,
using `ubuntu-24.04` and a Python 3.9–3.13 matrix. Each job runs the full suite and a
CLI smoke sequence: version output, identification of a generated MD5, a dictionary
search against the bundled list, and a one-row history query.

Packaging uses PEP 621 metadata and a setuptools backend:

| Artefact | Purpose |
|---|---|
| `pyproject.toml` | Metadata, Python ≥ 3.9, console script, optional web extra |
| `hashcrypt = "hashcrypt.cli:main"` | Native `hashcrypt` command |
| `web = ["flask>=2.3"]` | Optional dashboard dependency |
| `templates/*.html` | Packaged through `package-data` |
| `requirements.txt` | Optional Flask reference for direct installs |

## 5.7 Implementation Statistics

| File | Lines | Role |
|---|---:|---|
| `hashcrypt/identifier.py` | 199 | Identification rules and scoring |
| `hashcrypt/cracker.py` | 719 | Engines, concurrency, MD4, salts, orchestration |
| `hashcrypt/cli.py` | 575 | CLI, banner, progress, reporting |
| `hashcrypt/webapp.py` | 248 | Flask routes and job runner |
| `hashcrypt/storage.py` | 194 | SQLite schema and queries |
| `hashcrypt/templates/index.html` | 478 | Dashboard markup, CSS and JavaScript |
| `tests/run_tests.py` | 188 | Self-test harness |
| **Total** | **2,601** | Python, template and test source |

The codebase is deliberately compact: no module exceeds 750 lines, and identification,
concurrency, interfaces and storage are isolated so each can be explained separately.

---

# 6. Verification and Quality Assurance

## 6.1 Test Strategy

| Level | Method | Scope | Frequency |
|---|---|---|---|
| Static | `py_compile` | Syntax and import integrity | Every change |
| Self-test | `tests/run_tests.py` | Identification, engines, MD4, storage | Every change, CI |
| Integration | CLI smoke sequence | Version, identify, crack, history | CI |
| Manual UI | Browser walkthrough | Dashboard, stop, history | Each UI change |
| Regression | Full suite after refactoring | Whole system | Each release |

The suite is dependency-free and can run on a fresh clone without installing pytest.

## 6.2 Test Inventory

| Group | Checks | Coverage |
|---|---:|---|
| Identification | 11 | MD5, SHA-1, SHA-256, SHA-512, bcrypt, SHA-512 crypt, NTLM marker, lengths |
| Dictionary engines | 5 | MD5, SHA-256, NTLM, SHA-1, SHA-512 with four workers |
| Brute force | 2 | SHA-256 threaded; MD5 multiprocess |
| Multiprocess dictionary | 1 | NTLM word with two processes |
| Salt handling | 2 | Prepend and append constructions |
| Failure accounting | 1 | Exhausted search reports the expected attempt count |
| Ambiguity fallback | 1 | NTLM recovered through automatic MD5 → NTLM retry |
| MD4 fallback | 4 | Empty, `a`, `abc`, NTLM of `password` |
| Storage | 4 | Insert ID, found-only filter, aggregates, wordlist upsert |

## 6.3 Execution Results

Command:

```bash
python3 tests/run_tests.py
```

Reference result on 5 December 2026:

```text
31 passed, 0 failed
```

The suite exits 0 on success and 1 on any failure, so it can serve as a CI gate.

## 6.4 Continuous Integration

The CI workflow runs the full suite and the CLI smoke sequence for Python 3.9, 3.10,
3.11, 3.12 and 3.13. `fail-fast` is disabled, so one interpreter failure does not hide
the others. This is the evidence for the portability requirement.

## 6.5 Manual Verification Matrix

| Scenario | Procedure | Expected result | Observed |
|---|---|---|---|
| Identify MD5 | `identify e10adc...` | MD5 ranked first | Pass |
| Dictionary search | `crack <md5> -w wordlists/common_passwords.txt -t 4` | `123456` recovered and logged | Pass |
| Threaded brute force | `crack <sha256(xyz)> -b abcxyz -l 3 3` | `xyz` recovered | Pass |
| Multiprocess brute force | Same with `-p` | Same plaintext | Pass |
| Salted search | `--salt 2024 --salt-pos prepend` | `2024dragon` recovered | Pass |
| Cooperative abort | Start a large search, press Ctrl+C | Abort notice; no audit row | Pass |
| Web preview and stop | Paste digest, start, stop | State `aborted`; no row | Pass |
| Piped output | Redirect stdout | No ANSI escape sequences | Pass |
| TTY output | Run in a terminal | Red gradient banner and progress | Pass |
| Editable install | `pip install -e ".[web]"` | `hashcrypt` on PATH | Pass |

## 6.6 Coverage Limitations

Automated checks focus on deterministic core behaviour. Browser rendering, ANSI
appearance, process behaviour under sustained CPU saturation, concurrent SQLite
writers and very large wordlists are verified manually or reviewed by inspection.
These gaps are acceptable for a single-operator tool but should be addressed before a
multi-user deployment.

## 6.7 Requirements Traceability

| Requirement | Evidence in this repository | Reference |
|---|---|---|
| NFR-01 Portability | CI passes on Python 3.9, 3.10, 3.11, 3.12 and 3.13 | §6.4; `ci.yml` |
| NFR-02 Dependencies | CLI uses the standard library only | §5.2; isolated run |
| NFR-03 Performance | 0.8–1.3 × 10⁵ hashes/s measured on two vCPUs | §7.3 |
| NFR-04 Responsiveness | Progress callback; 250 ms process sampling | §4.6 |
| NFR-05 Reliability | 31/31 checks; aborted runs are not logged | §5.4, §6.3 |
| NFR-06 Usability | Six commands; offline dashboard; TTY-aware colour | §5.3, §8 |
| NFR-07 Maintainability | Six modules, none longer than 750 lines | §5.7 |
| NFR-08 Security | Loopback default; bound SQL; no telemetry | §9.1 |
| NFR-09 Storage | Embedded SQLite file with idempotent schema | §5.4 |
| NFR-10 Extensibility | Algorithm registry and declarative rule tables | §5.1, §5.2 |

The matrix closes the loop between the requirements in Section 3 and the evidence
presented later in the document: each non-functional requirement has at least one
concrete artefact or measurement, rather than an unsupported claim.

---

# 7. Results and Evaluation

## 7.1 Functional Evaluation

| Objective | Result | Evidence |
|---|---|---|
| O1 Identification | Achieved | 35 rules; 11 checks; correct top result on vectors |
| O2 Dictionary and brute force | Achieved | 31/31 suite; manual walkthrough |
| O3 Multi-core partitioning | Achieved | Disjoint chunks and slices; parity checks |
| O4 Salts | Achieved | Prepend and append tests |
| O5 Progress and abort | Achieved | Renderer, Ctrl+C and web Stop |
| O6 Audit persistence | Achieved | Schema, history and statistics checks |
| O7 Terminal and web interfaces | Achieved | Six commands; five functional endpoints |
| O8 Portability and packaging | Achieved | CI 3.9–3.13; editable install |

## 7.2 Benchmark Methodology

Measurements used a 100,000-entry synthetic wordlist. The target digest was
deliberately absent, forcing a complete scan. No progress callback was attached, so
the figures isolate hashing, comparison and worker bookkeeping. Each configuration
used two workers on a shared two-vCPU virtual machine. The host also ran a desktop and
other background processes, so absolute rates varied substantially between repetitions;
the table reports one representative run.

| Parameter | Value |
|---|---|
| Operating system | Kali GNU/Linux |
| Python | 3.13.12 |
| CPU allocation | 2 vCPU (shared) |
| Candidates per dictionary run | 100,000 |
| Workers | 2 |
| Salt / progress callback | None |

## 7.3 Throughput Results

| Algorithm | Mode | Elapsed (s) | Rate (hashes/s) |
|---|---|---:|---:|
| MD5 | Dictionary, sequential | 0.791 | 126,411 |
| MD5 | Dictionary, two processes | 1.119 | 89,356 |
| SHA-256 | Dictionary, sequential | 0.965 | 103,609 |
| SHA-256 | Dictionary, two processes | 0.748 | 133,722 |

A separate brute-force run over 456,976 candidates (lowercase, length 4) sustained
41,000–91,000 hashes/s across MD5 and SHA-256 in thread and process modes. In one
comparison, MD5 improved from 57,369 to 90,557 hashes/s when moving from threads to
processes; SHA-256 did not improve consistently under the same host load. Identification
completed in well under one millisecond per string.

## 7.4 Analysis

- **Process start-up matters.** On a 100,000-candidate dictionary run the process pool
  must initialise workers and share a counter; for MD5 this made the process path
  slower than the sequential path in the representative run. On larger lists, or for
  SHA-256 where hashing dominates, the process path can win.
- **The GIL limits small-input threading.** Brute force uses threads by default for
  simplicity, but Python bytecode serialises; process mode is the route to true CPU
  parallelism for CPU-bound work.
- **SHA-256 can outperform MD5.** Modern x86 processors expose SHA extensions that
  accelerate SHA-1 and SHA-256 in hardware, while MD5 is implemented in software.
  Algorithm choice affects throughput as much as digest length.
- **Absolute throughput is modest by design.** GPU tools evaluate billions of
  candidates per second. HashCrypt is a transparent CPU reference implementation, not
  a replacement for production crackers.
- **Host noise is significant.** On a shared virtual machine, repeated runs varied by
  a factor of two. The benchmark is indicative, not a guarantee.

## 7.5 Practical Search Cost

| Keyspace | Candidates | Time at 100k h/s | Time at 130k h/s |
|---|---:|---:|---:|
| Lowercase, length 4 | 456,976 | ≈ 4.6 s | ≈ 3.5 s |
| Lowercase, length 6 | 308,915,776 | ≈ 51 min | ≈ 40 min |
| Lowercase, length 8 | 2.09 × 10¹¹ | ≈ 24 days | ≈ 19 days |
| Alphanumeric, length 8 | 2.18 × 10¹⁴ | ≈ 69 years | ≈ 53 years |

The table explains why dictionary attacks dominate practice: a wordlist of millions of
entries finishes in seconds, while an eight-character exhaustive search is measured in
days or years on CPU. The audit log records attempts, elapsed time and rate for every
session, making the trade-off visible.

## 7.6 Comparison with Established Tools

| Dimension | HashCrypt | Hashcat | John the Ripper |
|---|---|---|---|
| Implementation | Python standard library | C + GPU kernels | C |
| Acceleration | CPU threads/processes | GPU (CUDA/OpenCL/HIP) and CPU | CPU; some GPU builds |
| Throughput class | 10⁵ hashes/s | 10⁹–10¹¹ hashes/s | 10⁶–10⁸ hashes/s |
| Algorithm coverage | 14 names | Hundreds of modes | Hundreds of formats |
| Attack modes | Dictionary, brute force, simple salts | Dictionary, rules, mask, hybrid, combinator | Dictionary, rules, incremental |
| Interfaces | CLI + local dashboard | CLI and third-party GUIs | CLI and third-party GUIs |
| Audit trail | Built-in SQLite | External reporting | Pot file and logs |
| Primary strength | Transparency, portability, integrated audit | Raw speed and breadth | Format breadth and rules |

The comparison is qualitative: the tools target different operating points.
HashCrypt's value is the complete, readable pipeline in a codebase small enough to
discuss line by line.

## 7.7 Strengths and Weaknesses

**Strengths**

- Dependency-free CLI; single-file SQLite storage; offline by design.
- Clear separation between identification, engine, interfaces and storage.
- Cooperative cancellation across sequential, thread and process paths.
- Constant-memory keyspace partitioning for arbitrarily large brute-force ranges.
- Integrated audit trail with success rate, throughput and per-algorithm statistics.
- Consistent visual identity across terminal and browser.
- Verified on five Python versions in CI.

**Weaknesses**

- Pure Python limits throughput relative to compiled and GPU tools.
- No adaptive-KDF cracking.
- Dictionary load is whole-file and memory-resident.
- Dictionary mode without `-p` is sequential; the `-t` value only changes chunking.
- The dashboard is single-job, unauthenticated and loopback-only.
- Identification is heuristic; ambiguous digests require trying multiple algorithms.

---

# 8. Deployment and User Guide

## 8.1 Prerequisites

| Requirement | Detail |
|---|---|
| Python | 3.9 or newer |
| Operating system | Linux, macOS or Windows; developed on Kali Linux |
| Dependencies | None for the CLI; Flask ≥ 2.3 for the dashboard |
| Storage | Write access for `data/audit_log.db` |
| Browser | Any modern browser for the dashboard |

## 8.2 Installation

**Linux / Kali**

```bash
git clone https://github.com/MuadhElsayed/Hash-Cracker.git
cd Hash-Cracker
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[web]"
hashcrypt --version
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/MuadhElsayed/Hash-Cracker.git
cd Hash-Cracker
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[web]"
hashcrypt --version
```

The core CLI can also run without installation from the repository root:

```bash
python -m hashcrypt --help
```

On PEP 668-managed distributions, use a virtual environment, `pipx`, or the explicit
`--break-system-packages` override for a system-wide install.

## 8.3 Quick Start

```bash
# Reference digests
hashcrypt gen dragon --algorithms md5 ntlm sha256

# Identify a digest
hashcrypt identify 8621ffdbc5698829397d97767ac13db3

# Dictionary search
hashcrypt crack 8621ffdbc5698829397d97767ac13db3 \
  -w wordlists/common_passwords.txt -a md5 -t 4

# Brute force (SHA-256 of "xyz")
hashcrypt crack <TARGET_SHA256> -a sha256 -b abcxyz -l 3 3 -t 4

# Multiprocess dictionary
hashcrypt crack <TARGET_MD5> -w wordlists/common_passwords.txt -a md5 -p -t 4

# Salted candidates
hashcrypt crack <TARGET> -w wordlists/common_passwords.txt -a sha256 \
  --salt 2024 --salt-pos prepend

# Audit review
hashcrypt history
hashcrypt history --found-only --limit 10
hashcrypt stats

# Dashboard
hashcrypt web --host 127.0.0.1 --port 5000
```

The ambiguous 32-hex case is handled automatically: without `-a`, the CLI tries MD5
and then NTLM, stopping at the first match.

## 8.4 CLI Reference

| Command | Key options | Purpose |
|---|---|---|
| `identify <hash>` | — | Rank candidate algorithms |
| `gen <word>` | `--algorithms` | Produce reference digests |
| `crack <hash>` | `-w`, `-a`, `-b`, `-l`, `-t`, `-p`, `--salt`, `--salt-pos`, `--db`, `--no-log`, `--note` | Run a search |
| `history` | `--found-only`, `--algo`, `--limit`, `--db` | Review audit rows |
| `stats` | `--db` | Aggregate statistics |
| `web` | `--host`, `--port` | Start the dashboard |
| Global | `--version`, `--no-color` | Version and colour control |

`crack` options in detail:

| Option | Meaning | Default |
|---|---|---|
| `-w, --wordlist PATH` | Candidate wordlist | None |
| `-a, --algo NAME` | Force an algorithm | Auto-detect |
| `-b, --brute CHARSET` | Brute-force alphabet | None |
| `-l, --lengths MIN MAX` | Brute-force length range | `1 6` |
| `-t, --threads N` | Worker count | `4` |
| `-p, --processes` | Use processes instead of threads | Off |
| `--salt TEXT` | Salt value | None |
| `--salt-pos append\|prepend` | Salt placement | `append` |
| `--db PATH` | Audit database path | `data/audit_log.db` |
| `--no-log` | Do not write an audit row | Off |
| `--note TEXT` | Note stored with the row | None |

## 8.5 Web Dashboard Walkthrough

1. Start the server: `hashcrypt web --port 5000`.
2. Open `http://127.0.0.1:5000`.
3. Paste a digest; the identification card updates as you type.
4. Choose an algorithm or leave it on auto; select a wordlist or enter a brute-force
   charset and length range; adjust the thread slider.
5. Press **Identify & Crack**. The session card shows progress, attempts, rate and
   elapsed time.
6. Press **Stop** to cancel. The state becomes `aborted` and no audit row is written.
7. On success, the plaintext appears with a **Copy** button.
8. The audit table lists recent sessions with status badges and rates.

## 8.6 Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `externally-managed-environment` | PEP 668 system Python | Use a virtual environment, `pipx`, or the override |
| `Flask is not installed` | Dashboard extra absent | `pip install flask` or `pip install -e ".[web]"` |
| `wordlist not found` | Incorrect path | Verify the path; relative paths resolve from the current directory |
| Port already in use | Another process is bound | Choose another port with `--port` |
| No colour | stdout is not a TTY or `--no-color` is set | Run directly in a terminal |
| MD4 error on OpenSSL 3 | Legacy provider disabled | NTLM uses the in-tree fallback; raw MD4 may be unavailable |
| High memory use | Large wordlist loaded into RAM | Split the wordlist or use brute force for narrow keyspaces |
| Empty history | No completed sessions | Complete a non-aborted search |

## 8.7 Maintenance

- Change `version` in `pyproject.toml` and `__version__` in `__init__.py` together.
- Run `python3 tests/run_tests.py` after every change.
- The schema script is idempotent for new tables and indexes; altering columns requires
  a migration.
- Remove `data/audit_log.db` to start a fresh audit trail.
- `pip install -e .` regenerates the console entry point; wheels include the dashboard
  template through package data.

---

# 9. Security, Legal and Limitations

## 9.1 Threat Model and Data Protection

| Asset | Location | Sensitivity |
|---|---|---|
| Recovered plaintexts | Audit database, process memory | High |
| Target digests | Audit database and command line | Medium |
| Wordlists | Filesystem | Low–medium |
| Dashboard controls | Local HTTP server | Medium |

The tool makes no outbound network requests, collects no telemetry, executes no shell
commands and does not evaluate untrusted code. Its security concerns are local data
protection and the optional web interface.

- The dashboard binds to loopback and must not be exposed to untrusted networks; it
  has no authentication.
- The audit database is excluded from Git and should be stored on an encrypted volume
  with restrictive permissions.
- Recovered plaintexts should be deleted or archived securely after an engagement.
- Command lines containing hashes or salts may be captured by shell history.
- The Flask development server is for local use only. A production deployment would
  require authentication, TLS, CSRF protection and a hardened WSGI server.

## 9.2 Legal and Compliance Statement

HashCrypt is a dual-use instrument. It may be used only where the operator has
explicit permission, a contractual mandate, or another lawful basis for testing the
credentials concerned. Computer-access, privacy and data-protection laws differ
between jurisdictions; the operator is responsible for determining which rules apply
and for complying with them. The authors provide the software under the MIT licence
without warranties and accept no liability for damage or misuse.

The project does not attack remote services, harvest credentials, bypass access
controls, provide stealth or persistence, or process third-party data without a lawful
basis. Its scope is offline analysis of digests supplied by the operator.

## 9.3 Current Limitations

| Area | Limitation | Impact |
|---|---|---|
| Throughput | Pure Python; no GPU or native extensions | 10⁵ hashes/s class versus 10⁹+ for GPU tools |
| Hash coverage | Fast hashes only | Adaptive KDFs are identified but not searched |
| Attack modes | Dictionary and brute force only | No rule mutation, masks or combinator |
| Dictionary concurrency | Non-process mode is sequential | `-t` changes chunking but not CPU utilisation |
| Dictionary memory | Whole list loaded into RAM | Very large lists need substantial memory |
| GIL | Threads do not scale for small-input hashing | Process mode is required for CPU saturation |
| Identification | Heuristic length/charset ambiguity | Multiple algorithms may need testing |
| Web | Single job, single operator, no authentication | Not suitable for shared deployment |
| Storage | No retention policy or encryption | Database must be protected externally |
| Platform | Multiprocessing is exercised mainly on Linux | Windows behaviour is less tested |

## 9.4 Future Work

1. Add a GPU backend while keeping the Python engine as the reference path.
2. Add rule-based mutation and mask attacks with the same partitioning contract.
3. Integrate bcrypt, scrypt, Argon2 and PBKDF2 through tested libraries.
4. Stream large wordlists instead of loading them fully.
5. Replace the sequential dictionary path with a thread pool where hashing releases
   the GIL, or make process mode the default for CPU-bound lists.
6. Persist resumable session state.
7. Replace the single web job with a queue, per-job identifiers and server-sent events.
8. Harden the web layer with authentication, TLS, CSRF protection and a production
   WSGI server.
9. Version the database schema and add migrations.
10. Publish wheels to PyPI, add type hints and generate API documentation.
11. Add more identification formats and automated benchmark regression tracking.

## 9.5 Pre-Engagement Checklist

| Check | Minimum evidence |
|---|---|
| Scope | Written scope names the target digests, systems and test window |
| Permission | The asset owner's written approval is filed before testing |
| Lawful basis | Applicable computer-misuse and privacy rules are identified |
| Isolation | Analysis runs on a controlled host; the dashboard binds to loopback |
| Data handling | Recovered plaintexts are classified, encrypted and access-limited |
| Retention | A retention period and secure deletion method are agreed in advance |
| Wordlists | The source and licence of every candidate list are recorded |
| Reporting | Findings use the agreed channel and redact unrelated secrets |
| Closure | Database, exports and shell history are wiped at engagement end |

The checklist is deliberately short enough to complete before a laboratory session.
It converts the legal and data-protection discussion in this section into a set of
verifiable actions, and it gives the audit database the contextual protection that
the schema itself cannot provide.

---

# 10. Conclusion

HashCrypt delivers a complete, transparent hash identification and password-recovery
workflow in a compact Python codebase. It identifies digests through 35 rules, recovers
passwords with dictionary and brute-force engines, supports thread and process
parallelism, applies simple salts, reports live progress, aborts cooperatively, and
records completed sessions in SQLite. It provides a distinctive terminal interface and
an offline dashboard.

The engineering work is visible beyond the feature list. Work is partitioned into
disjoint chunks and arithmetic slices; progress is batched to reduce contention;
cancellation is propagated through a shared event; MD4 is implemented and validated so
NTLM works on modern OpenSSL builds; and packaging plus CI let the tool install and run
across five Python versions. The repository passes 31 of 31 checks.

The results also expose useful trade-offs. Python threads do not saturate CPU for tiny
hashes because of the GIL; the current dictionary implementation is sequential without
`-p`; and host load dominates small benchmark differences. SHA-256 can outperform MD5
on processors with SHA extensions, showing that implementation and hardware matter as
much as digest size. The most important outcome is traceability: every stage can be
explained with a concrete artefact — a rule table, a partitioning formula, a probe
loop, a stop event, a schema or a test — which makes the project suitable for technical
discussion and gives future contributors a clear foundation for GPU acceleration,
richer attack modes and a hardened web deployment.

---

# 11. References

1. R. Rivest, *The MD4 Message-Digest Algorithm*, RFC 1320, 1992.
2. R. Rivest, *The MD5 Message-Digest Algorithm*, RFC 1321, 1992.
3. NIST, *Secure Hash Standard (SHS)*, FIPS PUB 180-4, 2015.
4. NIST, *SHA-3 Standard*, FIPS PUB 202, 2015.
5. M. Sääskilahti et al., *BLAKE2*, RFC 7693, 2017.
6. A. Biryukov et al., *Argon2 Memory-Hard Function*, RFC 9106, 2021.
7. N. Provos and D. Mazières, *A Future-Adaptable Password Scheme*, USENIX, 1999.
8. NIST, *Digital Identity Guidelines — Authentication and Lifecycle Management*,
   SP 800-63B, 2017 (updated 2020).
9. OWASP Foundation, *Password Storage Cheat Sheet*.
10. Microsoft, *NT LAN Manager (NTLM) Authentication Protocol*, MS-NLMP.
11. Python Software Foundation, *hashlib* documentation.
12. Python Software Foundation, *concurrent.futures* documentation.
13. Python Software Foundation, *multiprocessing* documentation.
14. SQLite Consortium, *SQLite Documentation*.
15. Pallets Projects, *Flask Documentation*.
16. Hashcat Project, *Hashcat Wiki*.
17. Openwall Project, *John the Ripper Documentation*.

---

# Appendix A — Command Reference

## A.1 Global Options

| Option | Description |
|---|---|
| `--version` | Print `HashCrypt v2.1.0` and exit |
| `--no-color` | Disable ANSI colour; accepted before or after the subcommand |
| `-h, --help` | Show help for the root command or any subcommand |

## A.2 Command Summary

```text
hashcrypt identify <hash>
hashcrypt gen <word> [--algorithms ALGO ...]
hashcrypt crack <hash> [-w PATH] [-a ALGO] [-b CHARSET] [-l MIN MAX]
                      [-t N] [-p] [--salt TEXT] [--salt-pos append|prepend]
                      [--db PATH] [--no-log] [--note TEXT]
hashcrypt history [--found-only] [--algo ALGO] [--limit N] [--db PATH]
hashcrypt stats [--db PATH]
hashcrypt web [--host HOST] [--port PORT]
```

At least one of `-w` or `-b` is required for `crack`. Dictionary runs first; brute
force runs only if the dictionary does not succeed. `gen` defaults to
`md5 ntlm sha1 sha256 sha512` and accepts any registered algorithm. `history` returns
rows newest first and prints a summary footer. `stats` aggregates up to 10,000 rows.
`web` defaults to `127.0.0.1:5000` and requires Flask.

---

# Appendix B — Database Schema

```sql
CREATE TABLE IF NOT EXISTS crack_sessions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc           TEXT    NOT NULL,
    hash_algo        TEXT    NOT NULL,
    target_hash      TEXT    NOT NULL,
    method           TEXT    NOT NULL,
    found            INTEGER NOT NULL,
    plaintext        TEXT,
    attempts         INTEGER NOT NULL,
    total_candidates INTEGER NOT NULL,
    elapsed_sec      REAL    NOT NULL,
    rate_hps         REAL    NOT NULL,
    workers          INTEGER NOT NULL,
    engine           TEXT    NOT NULL,
    wordlist         TEXT,
    salt_used        TEXT,
    user_note        TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_target ON crack_sessions(target_hash);
CREATE INDEX IF NOT EXISTS idx_sessions_ts     ON crack_sessions(ts_utc);

CREATE TABLE IF NOT EXISTS wordlist_stats (
    path      TEXT PRIMARY KEY,
    entries   INTEGER NOT NULL,
    bytes     INTEGER NOT NULL,
    last_used TEXT    NOT NULL
);
```

| Field | Meaning |
|---|---|
| `ts_utc` | UTC timestamp with `UTC` suffix |
| `hash_algo` | Algorithm used |
| `target_hash` | Lowercase digest under test |
| `method` | `dictionary` or `bruteforce` |
| `found` | 0 = exhausted, 1 = recovered |
| `plaintext` | Recovered password or NULL |
| `attempts` / `total_candidates` | Work done and work available |
| `elapsed_sec` / `rate_hps` | Duration and throughput |
| `workers` / `engine` | Requested concurrency and actual engine |
| `wordlist` / `salt_used` / `user_note` | Reproducibility and context |

---

# Appendix C — Project Structure

```text
Hash-Cracker/
├── hashcrypt/
│   ├── __init__.py             version metadata
│   ├── __main__.py             python -m hashcrypt entry point
│   ├── identifier.py           35 identification rules
│   ├── cracker.py              engines, MD4, salts, abort, orchestration
│   ├── cli.py                  arguments, banner, progress, reporting
│   ├── webapp.py               Flask routes and background runner
│   ├── storage.py              SQLite schema, audit logging, statistics
│   └── templates/
│       └── index.html          dashboard UI
├── tests/
│   └── run_tests.py            31 self-tests
├── wordlists/
│   └── common_passwords.txt    33-entry demonstration wordlist
├── docs/
│   ├── dashboard.png           dashboard screenshot
│   ├── PROJECT_DOCUMENTATION.md
│   └── HashCrypt_Project_Documentation.pdf
├── data/                       runtime directory (database is gitignored)
├── .github/workflows/ci.yml    Python 3.9–3.13 test matrix
├── pyproject.toml              metadata and console script
├── requirements.txt            optional Flask dependency
├── README.md                   repository overview
└── LICENSE                     MIT licence
```

---

# Appendix D — Full Test Log

```text
HashCrypt self-tests
- Phase 1: identification
  [ok] MD5 recognized
  [ok] MD5 length
  [ok] SHA-1 recognized
  [ok] SHA-1 length
  [ok] SHA-256 recognized
  [ok] SHA-256 length
  [ok] SHA-512 recognized
  [ok] SHA-512 length
  [ok] bcrypt recognized
  [ok] SHA-512 crypt (Unix $6$) recognized
  [ok] NTLM (hashcat $NT$ form) recognized
- Phase 2: cracking engines
  [ok] md5 dictionary
  [ok] sha256 dictionary
  [ok] ntlm dictionary
  [ok] sha1 dictionary
  [ok] sha512 dictionary
  [ok] sha256 brute (threading)
  [ok] md5 brute (multiprocessing)
  [ok] ntlm dict (multiprocessing)
  [ok] salt prepend
  [ok] salt append
  [ok] no-match counted
  [ok] auto md5->ntlm fallback
- Phase 2b: pure-python MD4 fallback
  [ok] MD4('')
  [ok] MD4('a')
  [ok] MD4('abc')
  [ok] NTLM('password')
- Phase 4: audit storage
  [ok] log_session returns id
  [ok] history only-found
  [ok] stats aggregates
  [ok] wordlist tracked

31 passed, 0 failed
```

---

# Appendix E — Discussion and Demonstration Notes

## E.1 Suggested Slide Outline

1. **Title** — HashCrypt 2.1.0, repository commit `225925d`.
2. **Problem** — credential stores contain opaque digests; recovery is a routine audit task.
3. **Objectives** — identify, recover, parallelise, report, audit.
4. **Architecture** — four functional phases plus visual identity and quality.
5. **Identification** — 35 rules; length/charset plus structural markers.
6. **Engine** — dictionary and brute force; chunks and arithmetic slices.
7. **Concurrency** — sequential, thread and process modes; cooperative abort.
8. **Interfaces** — six CLI commands; live progress; DANGER banner; dashboard.
9. **Verification** — 31/31 checks, CI matrix, benchmark table.
10. **Limitations and conclusion** — honest bounds, future work, questions.

## E.2 Ten-Minute Demonstration

| Time | Action | Talking point |
|---:|---|---|
| 0:00 | `hashcrypt --version` | Banner, session ribbon, version |
| 0:30 | `hashcrypt identify <md5>` | Candidate ranking and ambiguity |
| 1:30 | `hashcrypt identify '$2b$12$…'` | Structural marker outranks length |
| 2:30 | `hashcrypt crack <md5> -w wordlists/common_passwords.txt -t 4` | Dictionary flow, report, audit row |
| 4:00 | `hashcrypt crack <sha256> -b abcxyz -l 3 3` | Brute-force partitioning and progress |
| 5:00 | Repeat with `-p` | Process engine, identical result |
| 6:00 | Start a large search, press Ctrl+C | Cooperative abort, no audit row |
| 7:00 | `hashcrypt history` / `stats` | Audit trail and aggregates |
| 8:00 | `hashcrypt web --port 5000` | Dashboard preview, start, stop, history |
| 9:30 | `python3 tests/run_tests.py` | 31/31 verification |

## E.3 Key Numbers

| Metric | Value |
|---|---|
| Identification rules | 20 digest signatures + 15 markers = 35 |
| Engine algorithm names | 14 |
| Automated checks | 31, all passing |
| CI interpreters | Python 3.9, 3.10, 3.11, 3.12, 3.13 |
| Measured dictionary throughput | ≈ 0.9–1.3 × 10⁵ hashes/s on 2 vCPU |
| Source size | ≈ 2,600 lines |
| Audit fields | 15 plus the primary key |
| Dashboard endpoints | 5 functional endpoints plus the index |

## E.4 Short Question Bank

**Why can a hash not be identified by length alone?** MD5, NTLM, MD4, MD2 and
RIPEMD-128 all produce 32 hex characters; SHA-256, SHA3-256 and BLAKE2s-256 all produce
64. Length narrows the field but cannot prove the algorithm.

**Why are structural markers stronger?** They are part of the stored format, such as
`$2b$` for bcrypt or `$6$` for SHA-512 crypt, so a match identifies the family with
near certainty.

**How is the brute-force keyspace partitioned?** Each length has *bⁿ* candidates; the
range is divided into half-open intervals of width `ceil(bⁿ / K)`. A linear index is
converted to a candidate by repeated `divmod` in base *b*, so memory does not grow with
the keyspace.

**Why are threads and processes both provided?** Threads share memory and have low
start-up cost, but the GIL limits CPU-bound Python. Processes run in separate
interpreters and provide true parallelism.

**How does cancellation cross a process boundary?** The parent mirrors the caller's
event into an `mp.Event`; workers check it every 4,096 candidates and raise
`SearchAborted`. The parent cancels pending futures and reports the abort.

**Why is there a pure-Python MD4?** NTLM is MD4 over UTF-16LE, and some OpenSSL 3
builds omit MD4. The fallback is validated against RFC 1320 vectors.

**Why log failures but not aborts?** A failure proves the candidate set was exhausted;
an abort covers only part of the set, so logging it as a completed audit row would be
misleading.

**What limits throughput?** Pure Python execution, the GIL for small-input threads,
process start-up for short lists, and the host's CPU and load. GPU tools are orders of
magnitude faster but far larger and less transparent.

---

*End of document.*
