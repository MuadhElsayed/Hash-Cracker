# HashCrypt — Project Documentation & Discussion Guide

**Hash identification and credential-recovery toolkit**

Software version 2.1.0 · Kali GNU/Linux · Python 3.9 – 3.13

<!-- /cover -->

## Document Control

| Field | Value |
|---|---|
| Document title | HashCrypt — Project Documentation & Discussion Guide |
| Document ID | HC-DOC-2026-001 |
| Document version | 1.0 (final) |
| Software version | 2.1.0 |
| Date of issue | 5 December 2026 |
| Prepared by | HashCrypt Project Team |
| Reference environment | Kali GNU/Linux, Python 3.13.12, 2 vCPU |
| Classification | Project deliverable |
| Related artefacts | `README.md`, `LICENSE`, `pyproject.toml`, `tests/run_tests.py`, `docs/dashboard.png` |

### Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | November 2026 | Concept, phase breakdown and requirements baseline |
| 0.9 | 2026-11-06 | Phases 1–4 implemented; 32 self-tests green; initial repository commit |
| 1.0 | 2026-11-06 | v2.1.0 DANGER release: red visual identity, CLI and dashboard rebrand |
| 1.0-doc | 2026-12-05 | Consolidated project documentation, benchmarks and discussion guide |

---

## Abstract

HashCrypt is a self-contained security tool that identifies unknown cryptographic
hashes and recovers their plaintext through dictionary and brute-force attacks. It
is implemented in pure Python, runs with zero third-party dependencies in its
command-line form, and optionally exposes a browser dashboard through Flask. The
system is organised into four functional phases — identification, cracking, inter-
faces, and audit storage — surrounded by two engineering phases covering visual
identity and quality assurance.

Identification combines digest-length and character-set fingerprints with fifteen
structural markers for formats such as bcrypt, SHA-512 crypt, Argon2, PBKDF2 and
NTLM. The cracking core supports fourteen algorithms and two execution models:
worker threads and worker processes. Dictionary work is divided into contiguous
chunks; brute-force keyspaces are partitioned arithmetically by radix index, so
workers never duplicate candidates and arbitrarily large keyspaces are never
materialised in memory. Every engine honours a cooperative stop event, and every
non-aborted session is written to a local SQLite audit log.

The final build passes all 32 self-tests, is exercised on Python 3.9 through 3.13
by a GitHub Actions matrix, and reaches 145,000–200,000 candidate hashes per second
on a two-vCPU reference machine. This document records the requirements, design,
implementation, verification, measured results, operating instructions and
discussion material for the project.

---

## Table of Contents

<!-- TOC -->

---

# 1. Introduction

## 1.1 Overview

Passwords are rarely stored in plaintext. Operating systems, web applications and
network protocols normally keep a cryptographic digest of each password and compare
digests during authentication. When a credential store is inspected during a
security assessment, the defender or auditor is therefore confronted with opaque
strings such as:

```text
e10adc3949ba59abbe56e057f20f883e
8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92
$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iK8i
```

Recovering the original text is a routine part of credential-strength assessment,
digital forensics, incident response and capture-the-flag exercises. HashCrypt
automates the full workflow: it determines which algorithm most likely produced a
digest, selects a compatible attack strategy, executes the search with parallel
workers, reports live progress, and records the outcome in a queryable audit log.

The project deliberately favours transparency over raw speed. Every rule, score,
partition and comparison is written in readable Python and can be inspected during
a technical discussion. This makes the tool suitable as a reference implementation
of how password recovery actually works, while remaining useful for real audits on
small and medium wordlists.

## 1.2 Background

A cryptographic hash function maps an arbitrary-length input to a fixed-length
digest. Good password hashes are deterministic, fast to verify, and computationally
infeasible to invert by exhaustive search at realistic digest sizes. Attackers do
not invert the function mathematically; they guess candidate passwords, hash each
guess with the same algorithm, and compare. The cost of an attack is therefore the
size of the candidate space multiplied by the cost of one hash evaluation.

Two observations drive practical attacks:

1. **Humans choose predictable passwords.** Lists of previously leaked passwords,
   common words, names and keyboard patterns cover a disproportionate share of real
   credentials. A dictionary attack tests those candidates first.
2. **Short passwords have small keyspaces.** An eight-character lowercase password
   has only 26⁸ ≈ 2.09 × 10¹¹ combinations; shorter or narrower alphabets collapse
   much further. Brute force becomes practical when the keyspace is small.

Hash functions differ in output length and structure, and many digests are
ambiguous by length alone. MD5, NTLM and MD4 all produce 32 hexadecimal characters.
Identification therefore combines length, character set and format markers, and
reports a ranked candidate list rather than a single answer.

## 1.3 Problem Statement

Manual hash recovery is repetitive and error-prone. A practitioner must repeatedly
answer four questions:

- *What algorithm produced this digest?*
- *Which candidates should be tried, and in what order?*
- *How can the search use multiple CPU cores without testing the same candidate twice?*
- *What was attempted, how long it took, and what was recovered?*

HashCrypt addresses these questions in one tool with a consistent interface. It
must operate without network access, remain portable across Python versions, avoid
mandatory third-party packages, and never leave a partially written audit record
when a search is interrupted.

## 1.4 Objectives

### General objective

Design, implement and verify a portable hash identification and credential-recovery
toolkit that demonstrates the complete attack workflow — identification, search,
parallel execution, reporting and audit — through a clean command-line interface and
an optional web dashboard.

### Specific objectives

| ID | Objective | Measure of success |
|---|---|---|
| O1 | Identify common hash algorithms from length, charset and structure | 35 identification rules; correct top guess for all test vectors |
| O2 | Implement dictionary and brute-force recovery | Both engines recover known plaintexts in self-tests |
| O3 | Exploit multiple CPU cores safely | Thread and process engines produce identical results; disjoint work |
| O4 | Support salted candidate construction | Prepend and append salts verified by tests |
| O5 | Provide live progress and cooperative cancellation | Progress bar, rate, ETA; Ctrl+C and web stop abort cleanly |
| O6 | Persist every completed session for later review | SQLite audit log with 15 fields, history and aggregate statistics |
| O7 | Offer both terminal and browser interfaces | CLI with six subcommands; Flask dashboard with five routes |
| O8 | Maintain portability and packaging quality | Python 3.9–3.13 CI matrix; `pip install -e ".[web]"`; console entry point |
| O9 | Present a coherent, professional visual identity | DANGER theme shared by CLI banner and dashboard |
| O10 | Verify the system systematically | 32 automated checks, all passing; smoke tests in CI |

## 1.5 Scope

**In scope**

- Identification of 20 digest fingerprints and 15 structured hash formats.
- Recovery of MD5, MD4, NTLM, SHA-1, SHA-224/256/384/512, SHA3-224/256/384/512,
  BLAKE2b and BLAKE2s digests.
- Dictionary, brute-force and salted candidate generation.
- Threaded and multiprocess execution with cooperative abort.
- Local SQLite audit logging, history filtering and aggregate reporting.
- Command-line interface and local Flask dashboard.
- Packaging, automated tests and continuous integration.

**Out of scope**

- GPU acceleration, rule-based mutation engines and rainbow tables.
- Remote exploitation, network protocol interaction or credential harvesting.
- Cracking of adaptive KDF formats such as bcrypt, Argon2, scrypt or PBKDF2 with
  the built-in engine; these are identified structurally but require external tools.
- Multi-user authentication, role management or a hosted service.
- Distributed cracking across multiple machines.

## 1.6 Significance

The project demonstrates, end to end, how password recovery is engineered: how
digests are classified, how candidate spaces are represented, how work is divided
between workers, how cancellation is propagated safely, and how results are
recorded. These are the same concerns that appear at much larger scale in
production auditing tools. Because the implementation is compact and dependency-free,
each mechanism can be traced in the source during a technical discussion.

## 1.7 Terminology

Precise definitions used throughout this document are collected in Appendix F
(Glossary). Key terms include *digest*, *keyspace*, *candidate*, *salt*, *worker*,
*chunk* and *cooperative abort*.

---

# 2. Theoretical Background

## 2.1 Cryptographic Hash Functions

A cryptographic hash function *H* maps a message *m* of arbitrary length to a
fixed-length digest *H(m)*. For password storage and verification, the relevant
properties are:

| Property | Meaning | Relevance to this project |
|---|---|---|
| Determinism | The same input always yields the same digest | Makes verification possible |
| Fixed output size | Digest length depends only on the algorithm | Primary identification signal |
| Preimage resistance | Given *h*, finding *m* with *H(m) = h* is infeasible | Defines the attack difficulty |
| Second-preimage resistance | Given *m₁*, finding *m₂ ≠ m₁* with equal digest is infeasible | Prevents credential substitution |
| Collision resistance | Finding any pair with equal digest is infeasible | Stronger than second-preimage |
| Avalanche effect | Small input changes alter many output bits | Produces uniformly distributed digests |

Password recovery does not break these properties. It enumerates plausible
preimages and evaluates the hash function for each one. The digest size determines
the theoretical effort of a blind search; the candidate distribution determines the
practical effort of a dictionary search.

## 2.2 Digest Sizes and Encodings

| Algorithm | Digest (bits) | Hex length | Standard / origin |
|---|---:|---:|---|
| CRC32 | 32 | 8 | ISO 3309 (checksum, not cryptographic) |
| MD4 | 128 | 32 | RFC 1320 |
| MD5 | 128 | 32 | RFC 1321 |
| NTLM | 128 | 32 | MD4 over UTF-16LE password (MS-NLMP) |
| SHA-1 | 160 | 40 | FIPS 180-4 |
| SHA-224 | 224 | 56 | FIPS 180-4 |
| SHA-256 | 256 | 64 | FIPS 180-4 |
| SHA-384 | 384 | 96 | FIPS 180-4 |
| SHA-512 | 512 | 128 | FIPS 180-4 |
| SHA3-224/256/384/512 | 224–512 | 56–128 | FIPS 202 |
| BLAKE2s-256 | 256 | 64 | RFC 7693 |
| BLAKE2b-512 | 512 | 128 | RFC 7693 |

Digests are normally rendered as lowercase hexadecimal. Uppercase and Base64
representations also occur in practice, which is why identification inspects the
character set as well as the length.

## 2.3 Password Storage Evolution

| Generation | Storage form | Attack consequence |
|---|---|---|
| 1 | Plaintext | Immediate disclosure |
| 2 | Unsalted fast hash (MD5, SHA-1) | Precomputed tables and fast guessing |
| 3 | Salted fast hash | Precomputation defeated; guessing still fast |
| 4 | Adaptive KDF (bcrypt, scrypt, Argon2, PBKDF2) | Per-guess cost intentionally high; GPU/ASIC gains reduced |

HashCrypt targets generations 2 and 3: fast hashes that can be evaluated millions of
times per second by optimised tools. It identifies generation-4 formats through
structural markers so that the operator knows an external, format-aware tool is
required.

## 2.4 Hash Identification

Identification is inference, not proof. A 32-character hexadecimal string is
consistent with MD5, NTLM, MD4, MD2 and RIPEMD-128 simultaneously. The module uses
two complementary strategies:

1. **Structural markers.** Self-describing formats embed an identifier, for example
   `$2b$` for bcrypt, `$6$` for SHA-512 crypt, `$argon2id$` for Argon2, or `$NT$`
   for hashcat's NTLM notation. These matches carry near-certain confidence.
2. **Length and charset fingerprints.** For opaque hex digests, every signature with
   a matching output length is scored. Confidence reflects how unusual that length
   is: 56 hex characters strongly suggests SHA-224 (95%), while 32 characters are
   inherently ambiguous (MD5 50%, NTLM 45%, MD4 30%, and so on).

The result is a ranked list with confidence values and a `crackable` field that maps
the best candidate to an engine-compatible algorithm. When MD5 and NTLM are both
plausible, the caller attacks both rather than committing to one.

## 2.5 Credential-Recovery Strategies

| Strategy | Principle | Implemented |
|---|---|---|
| Dictionary | Try words from a curated list | Yes (`-w`) |
| Brute force | Enumerate every string over a charset and length range | Yes (`-b`, `-l`) |
| Mask attack | Brute force with per-position character classes | No (keyspace covers it manually) |
| Rule-based | Mutate dictionary words (case, suffixes, leetspeak) | No |
| Hybrid | Dictionary words plus appended masks | Partially via salt suffix only |
| Rainbow tables | Precomputed chains traded for storage | No |

Dictionary attacks exploit the non-uniform distribution of real passwords and
usually succeed first. Brute force guarantees coverage of a defined keyspace and is
appropriate for short or structured passwords. Salts change the input to the hash
function — typically `salt + word` or `word + salt` — and are handled as candidate
transformations before hashing.

## 2.6 Concurrency and Parallelism

Python's Global Interpreter Lock (GIL) allows only one thread to execute Python
bytecode at a time. Threads are still useful for I/O and for libraries that release
the GIL, but CPU-bound Python loops do not scale linearly with thread count. Worker
processes bypass the GIL because each process has its own interpreter.

HashCrypt therefore provides both engines:

- **Threads** — lightweight, shared memory, simple progress counter; appropriate for
  large inputs or I/O-assisted work.
- **Processes** — true CPU parallelism; each worker receives immutable configuration
  at start-up and shares a lock-protected attempt counter and stop event.

Both models divide the candidate sequence into disjoint slices. For a wordlist of
*N* entries and *K* workers, the chunk size is:

```text
chunk = ceil(N / K)
```

For a keyspace of size *S*, the slice width is:

```text
span = ceil(S / K)
slice i = [i × span, min((i + 1) × span, S))
```

Because hashing is independent per candidate, no inter-worker synchronisation is
needed beyond progress accounting and cancellation.

## 2.7 Salted Candidates

A salt is a known value combined with each candidate before hashing. HashCrypt
supports two positions:

```text
append  : candidate = word + salt
prepend : candidate = salt + word
```

Salting does not change the search algorithm; it changes the digest input. The
audit record stores the salt and position so a run can be reproduced exactly.

## 2.8 Performance Metrics

| Metric | Definition | Use |
|---|---|---|
| Attempts | Number of candidates hashed | Progress and audit accuracy |
| Elapsed | Wall-clock seconds for the search | Throughput calculation |
| Rate | Attempts ÷ elapsed (hashes per second) | Engine comparison |
| ETA | (Total − attempts) ÷ rate | Operator feedback |
| Success rate | Cracked sessions ÷ total sessions | Aggregate reporting |

---

# 3. Requirements Analysis

## 3.1 Stakeholders

| Stakeholder | Interest |
|---|---|
| Security auditor | Recover weak passwords from an exported credential store and document results |
| Digital-forensics analyst | Classify unknown digests and test likely plaintexts offline |
| CTF participant | Quickly move from an unknown hash to a recovered flag or password |
| System administrator | Validate password policy strength against a wordlist |
| Developer / reviewer | Study a transparent, dependency-free reference implementation |

## 3.2 Functional Requirements

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-01 | Accept a hash string and report its length and character set | Must | Implemented |
| FR-02 | Rank candidate algorithms by digest length and charset | Must | Implemented |
| FR-03 | Recognise structured formats through regular-expression markers | Must | Implemented |
| FR-04 | Map the best candidate to a crackable engine algorithm | Must | Implemented |
| FR-05 | Execute dictionary attacks over a text wordlist | Must | Implemented |
| FR-06 | Execute brute-force attacks over a charset and length range | Must | Implemented |
| FR-07 | Support prepend and append salts | Should | Implemented |
| FR-08 | Divide work across configurable thread workers | Must | Implemented |
| FR-09 | Divide work across configurable process workers | Should | Implemented |
| FR-10 | Display live attempts, percentage, rate and ETA | Should | Implemented |
| FR-11 | Abort a running search cooperatively | Must | Implemented |
| FR-12 | Persist completed sessions to a local database | Must | Implemented |
| FR-13 | List and filter historical sessions | Should | Implemented |
| FR-14 | Aggregate sessions into summary statistics | Should | Implemented |
| FR-15 | Offer a browser dashboard with identification preview | Could | Implemented |
| FR-16 | Offer a web stop control | Should | Implemented |
| FR-17 | Generate reference digests for testing | Could | Implemented |
| FR-18 | Return deterministic process exit codes | Should | Implemented |
| FR-19 | Provide a native `hashcrypt` console entry point | Should | Implemented |
| FR-20 | Disable ANSI colour in pipes and on request | Should | Implemented |

## 3.3 Non-Functional Requirements

| ID | Category | Requirement | Verification |
|---|---|---|---|
| NFR-01 | Portability | Run on Python 3.9–3.13 without code changes | CI matrix |
| NFR-02 | Dependencies | CLI requires only the standard library | Isolated run |
| NFR-03 | Performance | ≥ 10⁵ hashes/s for MD5/SHA-256 on a 2-vCPU machine | Benchmark |
| NFR-04 | Responsiveness | Progress refresh ≈ 6 Hz; UI remains interactive | Manual test |
| NFR-05 | Reliability | All automated checks pass; abort leaves no partial audit row | Test suite |
| NFR-06 | Usability | One-command workflows; offline dashboard; `--no-color` | Walkthrough |
| NFR-07 | Maintainability | One responsibility per module; pure functions for core logic | Review |
| NFR-08 | Security | Dashboard binds to loopback by default; SQL uses parameters | Inspection |
| NFR-09 | Storage | Zero-administration embedded database | SQLite |
| NFR-10 | Extensibility | New algorithms register in one table | Code review |

## 3.4 Constraints and Assumptions

- The tool is CPU-bound and implemented in Python; throughput will remain orders of
  magnitude below GPU-accelerated crackers. This is an accepted trade-off for
  transparency and portability.
- The environment provides Python 3.9 or newer. Flask is optional and only required
  for the dashboard.
- Wordlists are supplied by the operator. A 33-entry demonstration list is bundled
  for immediate testing.
- NTLM computation requires MD4. Some OpenSSL 3 builds disable MD4; the bundled
  pure-Python MD4 removes that dependency.
- The audit database contains recovered plaintexts and must be protected as sensitive
  material.

## 3.5 Use Cases

```text
                         ┌──────────────┐
                         │   Operator   │
                         └──────┬───────┘
        ┌───────────────┬───────┴────────┬────────────────┐
        ▼               ▼                ▼                ▼
  ┌───────────┐  ┌─────────────┐  ┌────────────┐  ┌─────────────┐
  │ Identify  │  │ Recover a   │  │ Review     │  │ Operate the │
  │ a hash    │  │ password    │  │ audit log  │  │ dashboard   │
  └───────────┘  └─────────────┘  └────────────┘  └─────────────┘
```

| ID | Use case | Preconditions | Main flow | Postcondition |
|---|---|---|---|---|
| UC-01 | Identify an unknown hash | A digest string is available | Run `identify`; system scores signatures and markers | Ranked candidates printed |
| UC-02 | Dictionary recovery | Digest and wordlist are available | Run `crack -w`; engine hashes candidates and stops on match | Plaintext reported and logged |
| UC-03 | Brute-force recovery | Digest, charset and length range are known | Run `crack -b -l`; keyspace is partitioned and scanned | Plaintext or exhaust notice; logged |
| UC-04 | Salted recovery | Salt value and position are known | Run `crack -w --salt --salt-pos` | Salted plaintext reported and logged |
| UC-05 | Audit review | At least one session exists | Run `history` or `stats` | Filtered rows and aggregates printed |
| UC-06 | Dashboard operation | Flask installed; server started | Open page, submit digest, watch progress, optionally stop | Session result logged |
| UC-07 | Reference digest generation | A plaintext is known | Run `gen` with algorithm list | Digests printed for test fixtures |

### 3.5.1 Detailed Use Case: Dictionary Recovery (UC-02)

- **Actor:** Operator.
- **Trigger:** A digest must be tested against a candidate wordlist.
- **Preconditions:** Python environment available; wordlist readable.
- **Main flow:**
  1. Operator invokes `hashcrypt crack <hash> -w <wordlist> -t <workers>`.
  2. System analyses the digest and selects a compatible algorithm (or both MD5 and
     NTLM when the digest is 32 hex characters).
  3. Wordlist is loaded, stripped, de-duplicated and split into contiguous chunks.
  4. Workers hash each candidate and compare it with the target digest.
  5. A match is reported; the session result is written to SQLite.
- **Alternative flow:** No candidate matches; the system reports exhaustion and logs
  a failed session.
- **Exception flow:** Operator presses Ctrl+C; workers observe the stop event, exit
  between work units, and no session is logged.
- **Postconditions:** Plaintext (if found), attempt count, elapsed time, rate, engine,
  worker count and wordlist path are available in the audit log.

## 3.6 Feasibility Study

| Dimension | Assessment |
|---|---|
| Technical | Standard-library modules cover hashing (`hashlib`), concurrency (`threading`, `concurrent.futures`, `multiprocessing`) and storage (`sqlite3`); Flask is the only optional dependency |
| Economic | MIT-licensed; no licences, servers or specialised hardware required |
| Operational | Single-command installation; runs on any Python 3.9+ system; dashboard is loopback-only |
| Schedule | Six phases delivered sequentially with verification after each |
| Risk | GIL limits thread scaling; OpenSSL may omit MD4; both risks are mitigated (process engine, pure-Python MD4) |

---

# 4. System Design

## 4.1 Architectural Overview

HashCrypt follows a layered architecture. Interfaces depend on orchestration
services, which depend on the engines and the audit store. Dependencies point
downward; engines never import interface code.

```text
┌──────────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                            │
│                                                                      │
│   CLI: argparse commands            Flask dashboard                  │
│   banner, live progress, colours    HTML/CSS/JS, polling, stop       │
└───────────────────────────┬──────────────────────┬───────────────────┘
                            │                      │
┌───────────────────────────▼──────────────────────▼───────────────────┐
│                        ORCHESTRATION LAYER                           │
│                                                                      │
│  identifier.analyze_hash()      cracker.crack*()                     │
│  result formatting              storage.AuditDB                      │
└───────────────┬───────────────────────────────┬──────────────────────┘
                │                               │
┌───────────────▼─────────────────┐   ┌─────────▼────────────────────┐
│        ENGINE LAYER             │   │        DATA LAYER            │
│                                 │   │                              │
│  dictionary engine              │   │  SQLite audit database       │
│  brute-force engine             │   │  crack_sessions              │
│  threads / processes            │   │  wordlist_stats              │
│  cooperative stop event         │   │  indexes on target and time  │
└─────────────────────────────────┘   └──────────────────────────────┘
```

## 4.2 Component Responsibilities

| Component | File | Responsibility |
|---|---|---|
| Identification | `hashcrypt/identifier.py` | Signature table, structural markers, confidence ranking, engine mapping |
| Cracking core | `hashcrypt/cracker.py` | Algorithm registry, MD4/NTLM, dictionary and brute-force engines, concurrency, abort |
| CLI | `hashcrypt/cli.py` | Argument parsing, banner, live progress, command handlers, colour policy |
| Web application | `hashcrypt/webapp.py` | Flask routes, single-job state, background runner, JSON status |
| Dashboard UI | `hashcrypt/templates/index.html` | Layout, styling, identification preview, polling, history table |
| Storage | `hashcrypt/storage.py` | Schema creation, session and wordlist logging, history and aggregate queries |
| Tests | `tests/run_tests.py` | 32 checks across identification, engines, MD4 and storage |
| Packaging | `pyproject.toml` | Metadata, optional web extra, console entry point, package data |

## 4.3 Identification Pipeline

```text
 input string
      │
      ▼
 strip whitespace
      │
      ▼
 ┌─────────────────────────────┐     match      ┌──────────────────────────┐
 │ 15 structural regex markers │───────────────▶│ return format + 0.95–0.99│
 └─────────────┬───────────────┘                │ confidence; not crackable│
               │ no match                       └──────────────────────────┘
               ▼
 ┌─────────────────────────────┐
 │ charset classification      │
 │ lower/upper/mixed hex,      │
 │ base64-like, printable,     │
 │ binary                      │
 └─────────────┬───────────────┘
               ▼
 ┌─────────────────────────────┐
 │ 20 digest signatures with   │
 │ matching hex length scored  │
 │ (non-hex penalty ×0.3,      │
 │  uppercase penalty ×0.8)    │
 └─────────────┬───────────────┘
               ▼
 sort descending → best guess + crackable engine mapping
```

The analyzer returns a `HashAnalysis` dataclass containing the raw input, length,
charset label, ordered candidate list, best guess and the engine algorithm (if any).
The CLI renders the dataclass directly; the web API serialises it as JSON.

## 4.4 Cracking Pipelines

### 4.4.1 Dictionary attack

```text
 wordlist file
      │ load, strip CR/LF, de-duplicate (preserve order)
      ▼
 candidate list ──▶ chunk into ceil(N / K) contiguous blocks
      │
      ├── thread mode : ThreadPoolExecutor(K) ──▶ _probe_block per chunk
      └── process mode: ProcessPoolExecutor(K) ─▶ _mp_probe_wordlist_block
                                                     │
                                          salt transform + hash + compare
                                                     │
                                  match ──▶ set stop ──▶ return plaintext
```

### 4.4.2 Brute-force attack

```text
 charset C, lengths [min, max]
      │
      ▼
 for each length n: keyspace size = |C|^n
      │
      ▼
 arithmetic slices [start, end) per worker (no materialisation)
      │
      ▼
 worker(index) → base-|C| digits → candidate string
      │
      ▼
 salt transform → hash → compare → progress bump every 4096 candidates
```

Worked example: charset `abc`, length 3. The index-to-candidate mapping is:

| Index | Base-3 digits | Candidate |
|---:|---|---|
| 0 | 0,0,0 | `aaa` |
| 1 | 0,0,1 | `aab` |
| 2 | 0,0,2 | `aac` |
| 3 | 0,1,0 | `aba` |
| … | … | … |
| 26 | 2,2,2 | `ccc` |

The keyspace size is 3³ = 27. Two workers receive `[0,14)` and `[14,27)`. No index
appears in both slices, so no candidate is tested twice.

### 4.4.3 Cancellation propagation

```text
 Ctrl+C (CLI)                       Stop button (web)
      │                                  │
      ▼                                  ▼
 threading.Event.set()  ◀───────────────┘
      │
      ├── thread workers: _STOP_HIT() checked every 4096 candidates
      │        └── raise SearchAborted → engine marks aborted
      │
      └── process workers: parent watcher mirrors the event into mp.Event
               └── worker _STOP_HIT() checks the shared event
                        └── raise SearchAborted inside the worker
```

The parent cancels pending futures, waits for running workers to exit, and reports
an aborted result. The CLI prints a partial-scan notice and skips audit logging;
the web dashboard marks the job `aborted`.

## 4.5 Concurrency Design

| Aspect | Thread engine | Process engine |
|---|---|---|
| Isolation | Shared memory | Separate interpreters |
| GIL impact | CPU-bound work serialises | True parallel execution |
| Progress | Lock-protected integer, callback every 20,000 | Shared `mp.Value` sampled by parent every 250 ms |
| Stop signal | Direct `threading.Event` | `mp.Event` mirrored by a watcher thread |
| Start-up cost | Low | Higher (worker initialisation) |
| Best use | I/O-assisted or large-input hashing | Small-input CPU-bound search |

Attempt counters are updated in batches of 4096 candidates rather than per
candidate. This reduces lock traffic by three orders of magnitude while keeping
progress visually smooth. The live renderer samples the counter at approximately six
frames per second.

## 4.6 Data Design

```text
 ┌──────────────────────────────┐          ┌───────────────────────────┐
 │        crack_sessions        │          │      wordlist_stats       │
 ├──────────────────────────────┤          ├───────────────────────────┤
 │ id            INTEGER PK     │          │ path          TEXT PK     │
 │ ts_utc        TEXT           │          │ entries       INTEGER     │
 │ hash_algo     TEXT           │          │ bytes         INTEGER     │
 │ target_hash   TEXT           │          │ last_used     TEXT        │
 │ method        TEXT           │          └───────────────────────────┘
 │ found         INTEGER        │
 │ plaintext     TEXT NULL      │   logical relation: each session records
 │ attempts      INTEGER        │   the wordlist path it used (no FK, so
 │ total_candidates INTEGER     │   historical rows survive file removal)
 │ elapsed_sec   REAL           │
 │ rate_hps      REAL           │
 │ workers       INTEGER        │
 │ engine        TEXT           │
 │ wordlist      TEXT NULL      │
 │ salt_used     TEXT NULL      │
 │ user_note     TEXT NULL      │
 └──────────────────────────────┘
        ▲                    ▲
        │ idx_sessions_target│ idx_sessions_ts
        └────────────────────┘
```

| Table | Purpose | Key columns |
|---|---|---|
| `crack_sessions` | One row per completed (successful or failed) search | `target_hash`, `hash_algo`, `found`, `attempts`, `rate_hps` |
| `wordlist_stats` | Cached metadata about wordlists used | `path`, `entries`, `bytes`, `last_used` |

Indexes on `target_hash` and `ts_utc` support repeated-hash lookups and chronological
filtering. All SQL uses parameter binding. The database is created on first use under
`data/audit_log.db`; the directory is created automatically.

## 4.7 Interface Design

### 4.7.1 CLI grammar

```text
hashcrypt [--version] [--no-color] <command> [options]

commands:
  identify <hash>
  gen <word> [--algorithms ALGO ...]
  crack <hash> [-w WORDLIST] [-a ALGO] [-b CHARSET] [-l MIN MAX]
               [-t WORKERS] [-p] [--salt SALT] [--salt-pos append|prepend]
               [--db PATH] [--no-log] [--note TEXT]
  history [--found-only] [--algo ALGO] [--limit N] [--db PATH]
  stats [--db PATH]
  web [--host HOST] [--port PORT]
```

| Exit code | Meaning |
|---:|---|
| 0 | Command completed successfully; password recovered |
| 1 | Search exhausted without a match |
| 2 | Invalid input, unsupported algorithm or missing attack mode |
| 130 | Interrupted by the operator (Ctrl+C) |

### 4.7.2 Web API

| Method | Route | Purpose | Response |
|---|---|---|---|
| GET | `/` | Dashboard page | HTML |
| POST | `/identify` | Analyse a hash as the operator types | JSON: length, charset, best, candidates |
| POST | `/crack` | Start a background cracking job | JSON: state |
| GET | `/status` | Poll the active/last job | JSON: state, progress, rate, result |
| POST | `/stop` | Request cooperative cancellation | JSON: acknowledgement |
| GET | `/history` | Retrieve the latest 25 audit rows | JSON: history array |

Only one job may run at a time. A second submission receives HTTP 409 while a job is
active. Job state transitions are:

```text
 idle ──▶ starting ──▶ running ──▶ done
                           │  │
                           │  └──▶ error
                           └─────▶ stopping ──▶ aborted
```

### 4.7.3 Visual identity

The DANGER identity is shared across interfaces. Red communicates the offensive
nature of the tool while semantic colours remain readable.

| Token | Value | Usage |
|---|---|---|
| Accent | `#ff4d4d` | Primary actions, headings, focus |
| Accent 2 | `#ff7a45` | Gradients, secondary highlights |
| Background | `#0f0708` | Page background |
| Panel | `#170d0f` | Cards and surfaces |
| Success | `#34d399` | Recovered password |
| Warning | `#fbbf24` | Caution text |
| Terminal gradient | 256-colour 196 → 160 → 124 | Banner decks |
| Design width | 78 columns | Banner alignment |

The CLI banner is generated programmatically rather than stored as art. It combines
a double-width pixel logotype (`HASH` over `CRYPT`), a per-session hex-rain canopy,
command chips, rail-style information lines and a live ribbon containing the session
identifier, process ID, core count and version. Because every line is composed at
runtime, the banner cannot drift out of alignment.

## 4.8 Design Decisions and Trade-offs

| Decision | Rationale | Trade-off |
|---|---|---|
| Pure Python + standard library | Portable, inspectable, zero setup | Lower throughput than C/GPU tools |
| Hashlib as the digest backend | Hardware acceleration where available; correctness | MD4 may be absent in OpenSSL 3, requiring fallback |
| Two execution engines | Teaches and demonstrates GIL behaviour | More code paths to test |
| Arithmetic keyspace partitioning | Constant memory for huge keyspaces | Slightly more complex index logic |
| Chunked dictionary blocks | Fewer synchronisation points | Coarse load balancing |
| Cooperative stop event | Safe shutdown without killing workers mid-write | Stop latency up to one 4096-candidate batch |
| Embedded SQLite | No server, single file, transactional | Not suitable for concurrent multi-user writes |
| Optional Flask | Keeps the CLI dependency-free | Dashboard requires an extra install |
| Single active web job | Simple, predictable state machine | No parallel web sessions |
| Programmatic banner | Perfect alignment and per-session variation | More code than a static string |

---

# 5. Implementation by Phase

The project was delivered in six phases. Phases 1–4 implement the functional
pipeline; phases 5–6 add the visual identity and the quality infrastructure that
make the tool presentable and reproducible.

| Phase | Name | Primary output | Verification |
|---|---|---|---|
| 1 | Identification | `identifier.py` — 35 rules, ranked analysis | 11 automated checks |
| 2 | Cracking engine | `cracker.py` — dictionary and brute force, threads/processes | 17 automated checks |
| 3 | Interfaces | `cli.py`, `webapp.py`, dashboard template | Smoke tests, manual walkthrough |
| 4 | Audit storage | `storage.py` — SQLite schema and reporting | 4 automated checks |
| 5 | Visual identity | DANGER theme, v3 banner, screenshot | TTY and pipe inspection |
| 6 | Quality and packaging | Tests, CI matrix, `pyproject.toml`, repository | 32/32 green; CI configuration |

## 5.1 Phase 1 — Hash Identification

### 5.1.1 Rule base

Identification is driven by two declarative tables. The digest table contains 20
signatures keyed by output length and character set:

```python
HASH_TABLE = [
    {"name": "CRC32",   "length": 8,   "confidence": 0.60, "charset": HEX, "algorithm": "crc32"},
    {"name": "MD5",     "length": 32,  "confidence": 0.50, "charset": HEX, "algorithm": "md5"},
    {"name": "NTLM",    "length": 32,  "confidence": 0.45, "charset": HEX, "algorithm": "ntlm"},
    {"name": "MD4",     "length": 32,  "confidence": 0.30, "charset": HEX, "algorithm": "md4"},
    {"name": "SHA-1",   "length": 40,  "confidence": 0.90, "charset": HEX, "algorithm": "sha1"},
    {"name": "SHA-256", "length": 64,  "confidence": 0.92, "charset": HEX, "algorithm": "sha256"},
    # ... SHA-224/384/512, SHA3 family, BLAKE2, RIPEMD, WHIRLPOOL, MD2
]
```

The structural table contains 15 regular expressions for self-describing formats:

| Family | Example prefix | Confidence |
|---|---|---:|
| md5crypt / APR1 | `$1$`, `$apr1$` | 0.99 |
| SHA-256 crypt | `$5$`, `$5$rounds=` | 0.98–0.99 |
| SHA-512 crypt | `$6$`, `$6$rounds=` | 0.98–0.99 |
| bcrypt | `$2a$`, `$2b$`, `$2y$` | 0.99 |
| Argon2 | `$argon2id$`, `$argon2i$`, `$argon2d$` | 0.99 |
| PBKDF2 | `$pbkdf2$`, `$pbkdf2-sha256$` | 0.99 |
| SCRAM | `$scram$` | 0.95 |
| NTLM / LM | `$NT$`, `$lm$` | 0.99 |
| NTLM pair | `hash:hash` | 0.95 |
| MySQL / Blowfish | `$mysql…$`, `$blowfish$` | 0.99 |

### 5.1.2 Scoring algorithm

The analyzer executes the following steps:

1. Trim the input.
2. Test the 15 structural markers in order. A match returns immediately with the
   marker's high confidence and `crackable = None`, because the built-in engine does
   not implement adaptive KDFs.
3. Otherwise classify the character set: lowercase hex, uppercase hex, mixed-case
   hex, Base64-like, printable ASCII or binary.
4. Select every digest signature whose length equals the input length. Apply two
   penalties:
   - non-hex input for a hex signature: confidence × 0.3;
   - uppercase hex: confidence × 0.8.
5. Sort the scored candidates in descending order.
6. Map the best candidate to an engine algorithm through `_pick_engine`. A 32-hex
   digest remains ambiguous; the CLI and web layers decide to try both MD5 and NTLM.

The confidence formula is therefore:

```text
score = base_confidence × hex_penalty × case_penalty
```

This is a heuristic ranking, not a probability. It encodes how distinctive a given
length is: 56 hex characters almost always mean SHA-224, while 32 hex characters
could be MD5, NTLM, MD4, MD2 or RIPEMD-128.

### 5.1.3 Output contract

`analyze_hash()` returns a `HashAnalysis` dataclass:

```python
@dataclass
class HashAnalysis:
    raw: str
    length: int
    charset: str
    candidates: list[tuple[str, float]]
    best: str | None
    crackable: str | None
```

The CLI prints the dataclass fields and renders a 20-cell confidence bar per
candidate. The web layer serialises the same object to JSON, so both interfaces show
identical conclusions.

### 5.1.4 Example

```text
$ hashcrypt identify 8621ffdbc5698829397d97767ac13db3

Input           : 8621ffdbc5698829397d97767ac13db3
Length          : 32
Character set   : lowercase hex
Best guess      : MD5
Candidates      :
    MD5                            50%  |##########          |
    NTLM                           45%  |#########           |
    MD4                            30%  |######              |
    ...
Crackable via   : `md5`
```

### 5.1.5 Phase 1 verification

Eleven checks cover MD5, SHA-1, SHA-256, SHA-512, bcrypt, SHA-512 crypt and the
hashcat NTLM form, including explicit digest-length assertions. The tests confirm
that structured formats outrank generic length matching, and that the best guess is
stable.

## 5.2 Phase 2 — Cracking Engine

### 5.2.1 Algorithm registry

Fourteen algorithms are available to the engines:

```text
MD5 · MD4 · NTLM · SHA-1 · SHA-224 · SHA-256 · SHA-384 · SHA-512
SHA3-224 · SHA3-256 · SHA3-384 · SHA3-512 · BLAKE2b-512 · BLAKE2s-256
```

`resolve_algorithm()` normalises user input by lowercasing, replacing hyphens,
spaces and slashes, and then validating against the registry. Friendly spellings
such as `SHA-256`, `sha3_256` and `NTLM` are accepted. Salted `sha512crypt` is
explicitly rejected with a clear message because the built-in engine does not
implement it.

### 5.2.2 NTLM and the MD4 fallback

NTLM is defined as MD4 over the UTF-16LE encoding of the password. Modern OpenSSL 3
builds frequently omit MD4 from the default provider, which would make NTLM
unavailable on otherwise healthy systems. HashCrypt therefore includes a compact,
validated pure-Python MD4 implementation:

```python
def _md4(data: bytes) -> bytes:
    try:
        return hashlib.new("md4", data).digest()
    except (ValueError, TypeError, AttributeError):
        return _pure_md4(data)
```

The fallback implements all three MD4 rounds, little-endian word loading, 64-byte
block padding and the RFC 1320 initial state. It is validated against five standard
vectors, including the empty string, single characters, the canonical `abc` vector,
the NTLM hash of `password`, and a 144-byte multi-block message. Raw MD4 and NTLM
both route through this function, so the engine behaves identically whether or not
the platform provides MD4 natively.

### 5.2.3 Wordlist loading and chunking

`load_wordlist()` reads UTF-8 text with replacement for undecodable bytes, strips
CR/LF from each line, skips empty lines and removes duplicates while preserving the
original order. The implementation uses a set for membership tests and a list for
iteration, giving O(N) time and memory.

Work is divided by `_chunkify()`:

```python
def _chunkify(seq, n_chunks):
    n_chunks = max(1, min(n_chunks, len(seq)))
    size = (len(seq) + n_chunks - 1) // n_chunks
    return [seq[i:i + size] for i in range(0, len(seq), size)]
```

Chunks are contiguous, non-overlapping and cover the entire list. With more workers
than words, the chunk count is reduced to the number of words.

### 5.2.4 Dictionary engine

The dictionary engine accepts a preloaded list or a path, a worker count, an engine
choice, an optional salt, a progress callback and an optional stop event. Its
execution model is:

- **Thread mode:** a `ThreadPoolExecutor` launches one future per chunk. The first
  completed match sets a local stop event, which releases the remaining workers.
  This gives responsive early termination even when the matching word is early in
  the list.
- **Process mode:** a `ProcessPoolExecutor` runs one future per chunk. Each worker is
  initialised with the target digest, algorithm, salt configuration, a shared
  counter, a lock and a shared stop event. The parent samples progress every 250 ms
  and sets the shared stop event when a worker reports a match.

The result dictionary is uniform across engines:

```text
found, plaintext, attempts, elapsed, rate, workers,
engine, total_candidates, aborted
```

### 5.2.5 Brute-force engine

The keyspace for charset size *b* and lengths *min…max* is:

```text
|K| = Σ (b^n) for n = min … max
```

Each length is partitioned independently into contiguous arithmetic slices:

```python
def _index_slices(size, n_chunks):
    n_chunks = max(1, min(n_chunks, size))
    span = (size + n_chunks - 1) // n_chunks
    return [(i, min(i + span, size)) for i in range(0, size, span)]
```

A linear index is converted to a candidate without iterating over the keyspace:

```python
def _word_at_index(index, charset, length):
    base = len(charset)
    chars = []
    for _ in range(length):
        index, remainder = divmod(index, base)
        chars.append(charset[remainder])
    return "".join(reversed(chars))
```

This is a base-*b* decomposition. The first index produces the leftmost candidate
(`aaa`), the last produces the rightmost (`ccc`). Because each worker receives a
disjoint half-open interval, all candidates are covered exactly once and memory usage
is independent of keyspace size. A 10¹²-candidate search uses the same memory as a
10³-candidate search.

### 5.2.6 The probe loop

Both engines share the same inner loop structure:

```python
def _probe_block(words, target_hash, algorithm, salt, position, progress):
    new_hash = hashlib.new
    bump_every = 4096
    since = 0
    for word in words:
        candidate = _salted(word, salt, position)
        computed = new_hash(HASHLIB_ALGOS[algorithm], candidate.encode()).hexdigest()
        if computed == target_hash:
            progress.bump(since + 1)
            return candidate
        since += 1
        if since >= bump_every:
            progress.bump(since)
            since = 0
            if _STOP_HIT():
                raise SearchAborted()
    if since:
        progress.bump(since)
    return None
```

Three optimisations matter:

1. **Local bindings** for `hashlib.new` and the salt transform avoid repeated global
   lookups in the hot loop.
2. **Batched progress** updates once per 4096 candidates reduce lock acquisitions;
   the final partial batch is flushed before returning.
3. **Early return on match** avoids scanning the remainder of the chunk.

The actual implementation additionally special-cases NTLM (UTF-16LE) and raw MD4
(the pure-Python fallback), and uses `surrogatepass` encoding so that unusual
candidate strings do not crash a worker.

### 5.2.7 Salt handling

The salt transform is applied to every candidate before hashing:

```python
def _salted(word, salt, position):
    if not salt:
        return word
    return salt + word if position == "prepend" else word + salt
```

The CLI exposes `--salt` and `--salt-pos {append,prepend}`. The audit record stores
both values. Tests verify `2024 + dragon` and `dragon + 2024` against MD5 and
SHA-256 targets.

### 5.2.8 Progress accounting

| Engine | Object | Update path | Callback cadence |
|---|---|---|---|
| Threads | `_ThreadProgress` | In-process lock-protected integer | Every 20,000 attempts |
| Processes | `_MultiprocessProgress` | Shared `mp.Value` with lock | Sampled every 250 ms by parent |
| CLI renderer | `LiveProgress` | Daemon thread reads the counter | ≈ 6 frames per second |

The parent-side progress callback is deliberately decoupled from the hashing loop;
workers only update a counter, and the renderer decides when to repaint.

### 5.2.9 Unified entry point

`cracker.crack()` provides a single call for both interfaces:

1. Resolve the algorithm; if absent, analyse the digest and use its `crackable`
   engine.
2. If a wordlist is provided, run the dictionary engine.
3. If the dictionary found the plaintext or was aborted, return immediately.
4. If a brute-force charset is provided, run the brute-force engine.
5. Return the last result with `method`, `algorithm` and `target` annotations.

`universal_crack()` implements the ambiguity path for 32-hex digests: it tries MD5
first, then NTLM, returning the first successful result. This is the mechanism
behind the automatic MD5 → NTLM fallback exercised by the tests.

### 5.2.10 Correctness argument

- **Coverage:** chunks partition the wordlist; length slices partition each
  keyspace. The union of slices equals the full keyspace.
- **Disjointness:** half-open intervals `[start, end)` never overlap; contiguous
  chunks never share an index.
- **Termination:** every loop advances a finite iterator or integer range; a match
  returns immediately; a stop request raises an exception within one batch.
- **Isolation:** workers only share a counter and a stop flag; target and
  configuration are immutable.
- **Determinism:** the reported plaintext depends only on the target and candidate
  set, not on worker scheduling. Only attempts and elapsed time vary, because a
  match stops the search at a nondeterministic point.

### 5.2.11 Phase 2 verification

Seventeen checks cover five algorithms in dictionary mode, threaded and
multiprocess brute force, multiprocess dictionary mode, prepend and append salts,
failure attempt counts, the MD5 → NTLM fallback, and five MD4 reference vectors.
The cooperative-abort path was additionally exercised manually: a two-worker
brute-force run stopped 0.61 s after launch — about 0.21 s after the 0.4 s stop
timer fired — reporting `aborted = true` and no false match.

## 5.3 Phase 3 — Command-Line Interface

### 5.3.1 Entry points

The CLI is reachable in three equivalent ways:

| Invocation | Mechanism |
|---|---|
| `hashcrypt <command>` | Console script generated from `pyproject.toml` |
| `python3 -m hashcrypt <command>` | `hashcrypt/__main__.py` delegates to `cli.main()` |
| `python3 hashcrypt/cli.py <command>` | Direct script execution with path bootstrap |

The argument parser uses subcommands, `argparse.ArgumentDefaultsHelpFormatter`, and a
`--version` action. `--no-color` is accepted both before and after the subcommand by
registering it twice, with the second registration suppressed from help output.

### 5.3.2 Banner

The startup banner is composed at runtime. Its components are:

1. **Hex-rain canopy** — decorative hexadecimal chunks derived from
   `os.urandom(4).hex()`, regenerated on every launch, trimmed to whole chunks.
2. **Two-deck logotype** — `HASH` and `CRYPT` rendered from a 5×7 pixel font at ×2
   scale, with a 256-colour red gradient flowing bright → deep across each deck.
3. **Divider** — spaced `DANGER ZONE` lettering between glow rules.
4. **Command chips** — `[ identify ]  [ crack ]  [ history ]  [ stats ]  [ web ]`.
5. **Information rails** — engine, wordlist and session lines with side rails,
   session identifier, process ID and CPU count.
6. **Ribbon and footer canopy** — `DANGER MODE ACTIVE`, version and a closing
   hex-rain strip.

The design width is 78 columns so the banner fits an 80-column terminal. All width
calculations strip ANSI sequences before padding, which keeps coloured and
uncoloured output aligned identically. Colour is enabled only when stdout is a TTY;
piped output is plain text by construction.

### 5.3.3 Command behaviour

| Command | Internal flow |
|---|---|
| `identify` | Analyze, print dataclass, exit 0 |
| `gen` | Resolve each algorithm, compute digest through the shared helper, print |
| `crack` | Analyze → choose algorithms → load wordlist → dictionary passes → brute pass → report → audit |
| `history` | Open database if present, print filtered rows and summary |
| `stats` | Aggregate up to 10,000 rows into policy-style statistics |
| `web` | Import Flask lazily and start the development server |

`crack` is the most complex handler. When the digest is 32 hex characters and no
algorithm is forced, it runs the dictionary first with MD5 and then with NTLM,
stopping at the first hit. When a brute-force charset is also supplied, it runs only
if the dictionary did not succeed. A successful run prints a framed report containing
the password, algorithm, target hash, attempts, elapsed time, rate and engine.
Failures print the attempted count, elapsed time and suggestions (larger wordlist,
salt, alternate algorithm, brute force).

### 5.3.4 Live progress

`LiveProgress` renders a single line that is redrawn approximately six times per
second by a daemon thread:

```text
[dict/MD5] ████████░░░░░░░░ 52.4%  10,480 / 20,000  54.8k h/s  ETA 00:00:09
```

It displays the phase label, percentage bar, completed and total counts, current
rate and estimated remaining time. The final frame is flushed on completion. When
output is not a TTY, the renderer stays silent and the command prints only its final
report, which keeps logs clean.

### 5.3.5 Colour policy and wording

The module defines semantic constants (`GREEN`, `RED`, `DIM`, `BOLD`, plus the
256-colour gradient). When `--no-color` is passed or stdout is not a TTY, all
constants are blanked at runtime. Success remains green for readability; the danger
red is used for chrome, accents, rails and the banner. Runtime text avoids
informational disclaimers and keeps the operator focused on the task.

### 5.3.6 Exit codes

Exit codes are stable and suitable for scripting: `0` for a recovered password, `1`
for an exhausted search, `2` for invalid input or configuration, and `130` for an
operator interrupt. The CLI catches `KeyboardInterrupt`, sets the cooperative stop
event, pauses briefly for workers to exit, and re-raises so the interpreter returns
130.

## 5.4 Phase 3b — Web Dashboard

### 5.4.1 Flask integration

Flask is imported inside a guarded block. If it is missing, `webapp.run()` raises a
clear instruction to install Flask or the `web` extra; the CLI itself never imports
Flask unless the `web` command is used. The application is a standard Flask app with
a single in-memory job dictionary protected by a lock.

### 5.4.2 Routes and behaviour

| Route | Behaviour |
|---|---|
| `GET /` | Renders the dashboard with the current version |
| `POST /identify` | Returns length, charset, best guess and candidate list as JSON |
| `POST /crack` | Validates parameters, creates a stop event, starts a daemon runner |
| `POST /stop` | Sets the stop event and moves the state to `stopping` |
| `GET /status` | Returns the job snapshot plus a computed percentage |
| `GET /history` | Returns the latest 25 audit rows |

Inputs are clamped defensively: threads to 1–64, minimum length to 1–12, maximum
length to at most 10 and never below the minimum. A second concurrent submission is
rejected with HTTP 409. The in-memory snapshot never exposes the stop event object.

### 5.4.3 Background runner

The runner executes in a daemon thread so the request returns immediately. It:

1. Loads the wordlist (falling back to the bundled demonstration list when the
   supplied path is missing).
2. Repeats the CLI algorithm-selection policy, including MD5/NTLM ambiguity.
3. Runs the dictionary phase and, if configured and still needed, the brute-force
   phase.
4. Writes the audit record unless the job was aborted.
5. Publishes the final state, plaintext, attempts, rate, method and engine.

Live progress is delivered by the engine callback, which updates the shared job
dictionary under the lock. The browser polls `/status` on a short interval and
updates the progress bar, counters and result card.

### 5.4.4 User interface

The dashboard is a single HTML document with embedded CSS and JavaScript. It has no
CDN dependencies and works offline. Its main areas are:

- identification preview that updates as the operator pastes a digest;
- target configuration (threads, algorithm, wordlist or brute-force fields);
- live session card with progress bar, rate, elapsed time and a stop button;
- result card with the recovered plaintext and a copy button;
- audit-history table with CRACKED/FAILED badges and a rate column.

The visual language matches the CLI: ember-red background gradients, red accent
tokens, monospace technical labels, and a compact DANGER ribbon in the header.

### 5.4.5 Deployment posture

The server binds to `127.0.0.1` by default and uses Flask's development server. It
has no authentication and is intended for a single local operator. Binding to a
routable interface exposes both the cracking controls and the audit history; this
must only be done inside a controlled environment with appropriate network
restrictions.

## 5.5 Phase 4 — Audit Storage and Reporting

### 5.5.1 Schema creation

`AuditDB` creates the database directory, connects to SQLite, and executes the schema
script idempotently. Two tables and two indexes are created:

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
CREATE INDEX IF NOT EXISTS idx_sessions_target ON crack_sessions(target_hash);
CREATE INDEX IF NOT EXISTS idx_sessions_ts ON crack_sessions(ts_utc);

CREATE TABLE IF NOT EXISTS wordlist_stats (
    path TEXT PRIMARY KEY,
    entries INTEGER NOT NULL,
    bytes INTEGER NOT NULL,
    last_used TEXT NOT NULL
);
```

### 5.5.2 Logging semantics

Every completed search — successful or unsuccessful — becomes one row. Aborted
searches are deliberately not logged: the attempt count and elapsed time would
describe a partial scan, and the audit trail must not imply that the candidate set
was exhausted. Timestamps are stored in UTC with a human-readable suffix. Wordlist
metadata is upserted so repeated runs update `last_used` rather than creating
duplicates.

### 5.5.3 History and statistics

`history()` supports three filters (found-only, algorithm, result limit) and returns
rows in reverse chronological order. `print_history()` renders a fixed-width table
with session ID, status, timestamp, algorithm, truncated target, plaintext,
attempts, elapsed time, rate, worker/engine, method and wordlist basename.

`stats()` aggregates the entire table: session count, cracked count, total attempts,
average elapsed time and best observed rate. The CLI `stats` command adds success
rate, total CPU time in `HH:MM:SS`, per-algorithm counts, cracked-by-method counts,
last-session summary and tracked wordlists. This view is designed for a concise
policy report rather than forensic detail.

### 5.5.4 Data lifecycle

The database lives at `data/audit_log.db` relative to the project root and is
ignored by Git. It contains recovered plaintexts and is therefore sensitive. There
is no automatic retention policy; operators should delete or archive the file
according to their engagement rules. A custom path can be supplied with `--db` for
both `crack` and the reporting commands.

## 5.6 Phase 5 — Visual Identity

Version 2.1.0 introduced a unified DANGER identity. The change covered three areas:

1. **CLI chrome** — red gradient logotype, DANGER ZONE divider, command chips, rail
   information, session ribbon, red progress accents.
2. **Web dashboard** — ember-red background, red gradient primary button, red
   progress bar, DANGER header tag and footer statement, matching focus rings.
3. **Documentation and packaging** — README banner sample, danger framing,
   consistent package description and screenshot.

The third-generation banner replaced a static pixel string with a generated
composition. Each launch varies the canopy while the layout remains deterministic.
The 256-colour palette produces a smooth gradient on terminals that support it and
degrades to plain text automatically elsewhere.

A fresh dashboard screenshot is stored at `docs/dashboard.png` and embedded in the
README. The banner sample in the README is generated from an actual run, not drawn
by hand, so documentation and product stay aligned.

## 5.7 Phase 6 — Testing, CI and Packaging

### 5.7.1 Automated tests

`tests/run_tests.py` is a dependency-free harness with a `check(name, condition)`
helper. It exits non-zero if any check fails. The 32 checks are grouped as follows:

| Group | Checks | Coverage |
|---|---:|---|
| Phase 1 — identification | 11 | MD5, SHA-1, SHA-256, SHA-512, bcrypt, SHA-512 crypt, NTLM marker, lengths |
| Phase 2 — engines | 17 | Five algorithms in dictionary mode; threaded and multiprocess brute force; multiprocess dictionary; two salts; failure counting; MD5→NTLM fallback; five MD4 vectors |
| Phase 4 — storage | 4 | Insert ID, found-only history, aggregate statistics, wordlist upsert |

### 5.7.2 Continuous integration

The GitHub Actions workflow runs on every push to `main` or `master` and on every
pull request. It uses a matrix of Python 3.9, 3.10, 3.11, 3.12 and 3.13 on
`ubuntu-latest`. Each job runs the full self-test suite and a CLI smoke sequence:
version output, identification of a generated MD5, a dictionary crack against the
bundled list, and a one-row history query. This catches syntax changes, API drift
and packaging regressions across all supported interpreters.

### 5.7.3 Packaging

| Artefact | Purpose |
|---|---|
| `pyproject.toml` | PEP 621 metadata, setuptools backend, Python ≥ 3.9 |
| Console script | `hashcrypt = "hashcrypt.cli:main"` |
| Optional extra | `web = ["flask>=2.3"]` |
| Package data | `templates/*.html` included in wheels |
| `requirements.txt` | Optional dashboard dependency for direct installs |
| `hashcrypt.egg-info/` | Created by editable installation; not hand-maintained |

Installation paths:

```bash
# Dependency-free CLI
git clone <repository>
cd Project-03-Hash-Cracker
python3 -m hashcrypt --version

# Editable install with the dashboard
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[web]"
hashcrypt --version
```

On PEP 668-managed distributions such as recent Kali and Debian, a virtual
environment, `pipx`, or an explicit `--break-system-packages` flag is required for
system-wide installation.

### 5.7.4 Repository history

| Commit | Content |
|---|---|
| `309e9e7` | v2.0.0 — identification, engines, CLI, dashboard, audit storage |
| `48cce16` | v2.1.0 DANGER — red CLI and web theme, wording revision, screenshot |
| `80a5d47` | Metadata version 2.1.0 |
| `071c6c7` | Package `__version__` synchronised to 2.1.0 |
| `db02245` | v3 banner — two-deck logotype, hex-rain canopy, rails, live ribbon |

## 5.8 Implementation Statistics

| File | Lines | Role |
|---|---:|---|
| `hashcrypt/identifier.py` | 199 | Identification rules and scoring |
| `hashcrypt/cracker.py` | 746 | Engines, concurrency, MD4, salt, orchestration |
| `hashcrypt/cli.py` | 570 | CLI, banner, progress, reporting |
| `hashcrypt/webapp.py` | 248 | Flask routes and job runner |
| `hashcrypt/storage.py` | 194 | SQLite schema and queries |
| `hashcrypt/templates/index.html` | 478 | Dashboard markup, CSS and JavaScript |
| `tests/run_tests.py` | 134 | Self-test harness |
| **Total** | **2,569** | Python + template source |

The codebase is deliberately compact: no module exceeds 750 lines, and the two
largest concerns (concurrency and identification) are isolated so they can be
explained independently.

### 5.8.1 Requirements traceability

| Requirement | Implementation | Verification |
|---|---|---|
| FR-01–FR-04 | `identifier.analyze_hash`, `_pick_engine` | 11 identification checks |
| FR-05, FR-07 | `crack_dictionary`, `_salted` | Dictionary and salt checks |
| FR-06 | `crack_bruteforce`, `_word_at_index` | Threaded and process brute-force checks |
| FR-08, FR-09 | `ThreadPoolExecutor`, `ProcessPoolExecutor`, `_mp_init` | Engine checks, manual parity |
| FR-10, FR-11 | `LiveProgress`, `_STOP_HIT`, `SearchAborted` | Abort test, web stop |
| FR-12–FR-14 | `AuditDB`, `history`, `stats` | 4 storage checks |
| FR-15–FR-16 | Flask routes, dashboard runner | Manual walkthrough |
| FR-17 | `gen` command, `compute_digest` | CLI smoke test |
| FR-18 | Stable exit codes | Manual and CI |
| FR-19 | Console script entry point | `pip install -e`, CI |
| FR-20 | `_USE_COLOR`, `--no-color` | Piped-output inspection |

---

# 6. Verification and Quality Assurance

## 6.1 Test Strategy

Verification is layered from cheapest to most realistic:

| Level | Method | Scope | Frequency |
|---|---|---|---|
| Static | `py_compile` on every module | Syntax and import integrity | Every change |
| Unit / self-test | `tests/run_tests.py` | Identification, engines, MD4, storage | Every change, CI |
| Integration | CLI smoke sequence | Version, identify, crack, history | CI |
| Manual UI | Browser walkthrough | Dashboard preview, cracking, stop, history | Each UI change |
| Regression | Git history plus full suite | Whole system after refactoring | Each release |

The suite is intentionally dependency-free. It can run on a fresh clone without
installing pytest, which matters for a tool whose selling point is zero setup.

## 6.2 Test Inventory

The 32 checks are distributed as follows:

| Group | Count | Representative assertions |
|---|---:|---|
| Identification | 11 | MD5, SHA-1, SHA-256, SHA-512 recognised; bcrypt, SHA-512 crypt and `$NT$` markers recognised; digest lengths correct |
| Dictionary engines | 5 | MD5, SHA-256, NTLM, SHA-1 and SHA-512 recover known words with four workers |
| Brute force | 2 | SHA-256 over `abcxyz` (threads); MD5 over `act` (processes) |
| Multiprocess dictionary | 1 | NTLM word recovered with two processes |
| Salt handling | 2 | Prepend and append constructions match reference digests |
| Failure accounting | 1 | Exhausted search reports correct attempt count |
| Ambiguity fallback | 1 | NTLM digest recovered through automatic MD5 → NTLM retry |
| MD4 fallback | 5 | RFC 1320 vectors: empty, `a`, `abc`, NTLM of `password`, multi-block input |
| Storage | 4 | Insert returns ID; found-only filter; aggregate stats; wordlist upsert |

## 6.3 Execution Results

Command:

```bash
python3 tests/run_tests.py
```

Result on the reference environment (5 December 2026):

```text
HashCrypt self-tests
  ... 32 checks ...
32 passed, 0 failed
```

The suite exits with status 0 on success and status 1 on any failure, so it can be
used directly as a CI gate. The complete check log is reproduced in Appendix D.

## 6.4 Continuous Integration

The workflow `.github/workflows/ci.yml` runs two steps for each Python version in the
matrix:

1. `python tests/run_tests.py` — the full self-test suite.
2. A CLI smoke sequence:
   - `python -m hashcrypt --version`
   - identify the MD5 of `dragon`
   - crack that digest against `wordlists/common_passwords.txt`
   - query one history row

The matrix covers Python 3.9, 3.10, 3.11, 3.12 and 3.13 on Ubuntu. `fail-fast` is
disabled, so a failure on one interpreter does not hide results from the others.
This is the mechanism that supports the portability requirement NFR-01.

## 6.5 Manual Verification Matrix

| Scenario | Procedure | Expected result | Observed |
|---|---|---|---|
| Identify MD5 | `identify e10adc...` | MD5 ranked first | Pass |
| Dictionary crack | `crack <md5> -w wordlists/common_passwords.txt -t 4` | `123456` recovered and logged | Pass |
| Threaded brute force | `crack <sha256(xyz)> -b abcxyz -l 3 3` | `xyz` recovered | Pass |
| Multiprocess brute force | Same with `-p` | Identical plaintext and attempt count | Pass |
| Salted crack | `--salt 2024 --salt-pos prepend` | `2024dragon` recovered | Pass |
| Cooperative abort | Start a large brute force, press Ctrl+C | Abort message; no session row | Pass |
| Web identify preview | Paste a digest in the dashboard | Candidates update without submission | Pass |
| Web crack and stop | Start a job, press Stop | State becomes `aborted`; no audit row | Pass |
| Piped output | Redirect stdout to a file | No ANSI escape sequences | Pass |
| TTY output | Run in a terminal | Red gradient banner and progress bar | Pass |
| Editable install | `pip install -e ".[web]"` | `hashcrypt` resolves on PATH | Pass |

## 6.6 Coverage Limitations

The automated suite focuses on deterministic core behaviour. The following areas are
verified manually rather than automatically:

- browser rendering and JavaScript polling;
- ANSI colour correctness across terminal emulators;
- process-engine behaviour under CPU saturation;
- SQLite behaviour under concurrent writers (the design assumes one operator);
- very large wordlists (memory usage grows with the list size).

These gaps are acceptable for the project's scope but should be addressed before any
multi-user deployment.

## 6.7 Defect Found and Corrected During Documentation

While reviewing the implementation for this document, two issues were identified and
corrected before the final verification run:

1. **Dictionary thread mode was sequential.** The original branch iterated over
   chunks in one thread, so `-t` affected chunk granularity but not parallel
   execution. It now uses a `ThreadPoolExecutor` with a local stop event, matching
   the documented worker semantics. Early termination releases the remaining
   workers as soon as a match is found.
2. **Raw MD4 did not use the fallback.** `compute_digest("md4")` and the probe loops
   called `hashlib.new("md4")` directly, which fails on OpenSSL 3 builds without the
   legacy provider. MD4 now routes through `_md4()`, and `gen` uses the shared
   digest helper for every algorithm.

Both corrections were followed by the full test suite (32/32) and by a fresh
benchmark run. This is recorded here because traceability of defects is part of a
professional verification record.

---

# 7. Results and Evaluation

## 7.1 Functional Evaluation

| Objective | Result | Evidence |
|---|---|---|
| O1 — Identification | Achieved | 35 rules; 11 checks; correct top guess on all vectors |
| O2 — Recovery strategies | Achieved | Dictionary and brute force verified for multiple algorithms |
| O3 — Multi-core execution | Achieved | Thread and process engines; disjoint partitions; parity checks |
| O4 — Salted candidates | Achieved | Prepend and append tests green |
| O5 — Live progress and abort | Achieved | Renderer, Ctrl+C and web stop verified |
| O6 — Audit persistence | Achieved | 15-field schema; history and statistics verified |
| O7 — Two interfaces | Achieved | Six CLI commands; five dashboard routes |
| O8 — Portability and packaging | Achieved | CI matrix 3.9–3.13; editable install and entry point |
| O9 — Visual identity | Achieved | Red theme in CLI and dashboard; v3 banner |
| O10 — Systematic verification | Achieved | 32/32 checks; CI smoke tests |

## 7.2 Benchmark Methodology

The engine was benchmarked with a 200,000-entry synthetic wordlist. The target digest
was deliberately absent, forcing every run to scan the complete list. No progress
callback was attached, so the measurements isolate hashing and comparison work.
Each configuration used two workers, matching the reference machine's two vCPUs.

| Parameter | Value |
|---|---|
| Operating system | Kali GNU/Linux |
| Python | 3.13.12 |
| CPU allocation | 2 vCPU (shared virtual machine) |
| Candidates per run | 200,000 |
| Workers | 2 |
| Salt | None |
| Progress callback | None |
| Wordlist | Unique `pw000000` … `pw199999` strings |

## 7.3 Throughput Results

| Algorithm | Engine | Attempts | Elapsed (s) | Rate (hashes/s) |
|---|---|---:|---:|---:|
| MD5 | Threading | 200,000 | 1.376 | 145,365 |
| MD5 | Multiprocessing | 200,000 | 1.273 | 157,168 |
| SHA-256 | Threading | 200,000 | 1.279 | 156,397 |
| SHA-256 | Multiprocessing | 200,000 | 0.998 | 200,425 |

Additional micro-benchmarks:

| Operation | Mean latency | Implied rate |
|---|---:|---:|
| Identification (`analyze_hash`) | 72.6 µs | ≈ 13,800 analyses/s |
| Raw MD5 digest of a 12-byte candidate | 3.4 µs | ≈ 294,000 hashes/s |

### 7.3.1 Analysis

- **Process mode wins on CPU-bound work.** MD5 improved by 8% and SHA-256 by 28%
  when moving from threads to processes. The smaller MD5 gain reflects the shared
  2-vCPU budget, process start-up amortised over only 200,000 candidates, and
  background load from the desktop environment.
- **SHA-256 outperforms MD5 on this CPU.** Modern x86 processors expose SHA
  extensions that accelerate SHA-1 and SHA-256 in hardware, while MD5 remains a
  software implementation. This is a useful counter-intuitive result for the
  discussion: algorithm choice affects throughput as much as digest length.
- **The dictionary loop adds overhead.** Raw MD5 hashing reaches roughly 294,000
  hashes/s, while the full dictionary pipeline reaches 145,000–157,000 hashes/s.
  The difference is the Python candidate loop, salt check, byte encoding, digest
  comparison and counter updates.
- **Threading remains relevant.** For larger inputs, hashlib releases the GIL and
  threads can overlap hashing; the thread engine also avoids process start-up cost
  and is the default execution path for small jobs.
- **Absolute throughput is modest by design.** A GPU-accelerated tool can evaluate
  billions of candidates per second. HashCrypt is a transparent CPU reference
  implementation, not a replacement for production crackers.

## 7.4 Practical Search Cost

With the measured rates, the time to exhaust a keyspace can be estimated:

| Keyspace | Candidates | Time at 150k h/s | Time at 200k h/s |
|---|---:|---:|---:|
| Lowercase, length 4 | 456,976 | ≈ 3.0 s | ≈ 2.3 s |
| Lowercase, length 6 | 308,915,776 | ≈ 34 min | ≈ 26 min |
| Lowercase, length 8 | 2.09 × 10¹¹ | ≈ 16 days | ≈ 12 days |
| Alphanumeric, length 8 | 2.18 × 10¹⁴ | ≈ 46 years | ≈ 35 years |

The table demonstrates why dictionary attacks dominate practice: a single wordlist
of millions of entries finishes in seconds, while an eight-character exhaustive
search is measured in days or weeks on CPU. The audit log makes this trade-off
visible by recording attempts, elapsed time and rate for every session.

## 7.5 Usability Evaluation

| Criterion | Observation |
|---|---|
| Setup effort | Zero package installation for the CLI; one optional command for the dashboard |
| Time to first result | Under one minute on a fresh clone using the bundled wordlist |
| Discoverability | `--help` on the root and every subcommand; examples in README |
| Feedback | Live percentage, rate and ETA; framed final report |
| Error handling | Explicit messages for missing wordlists, unsupported algorithms and empty attack configurations |
| Interruption | Ctrl+C and web stop both leave consistent state |
| Accessibility | `--no-color`, plain output when piped, readable semantic colours |
| Persistence | Automatic audit rows; history and statistics without external tooling |

## 7.6 Comparison with Established Tools

| Dimension | HashCrypt | Hashcat | John the Ripper |
|---|---|---|---|
| Implementation | Python, standard library | C + GPU kernels | C |
| Acceleration | CPU threads/processes | GPU (CUDA/OpenCL/HIP), CPU | CPU, some GPU builds |
| Throughput class | 10⁵ hashes/s | 10⁹–10¹¹ hashes/s on GPUs | 10⁶–10⁸ hashes/s |
| Algorithm coverage | 14 core algorithms | Hundreds of modes | Hundreds of formats |
| Attack modes | Dictionary, brute force, salts | Dictionary, rules, mask, hybrid, combinator | Dictionary, rules, incremental, external modes |
| Interfaces | CLI + local web dashboard | CLI (+ third-party GUIs) | CLI (+ third-party GUIs) |
| Audit trail | Built-in SQLite history and statistics | External reporting | Pot file and logs |
| Installation | Python only | Compiled binaries | Compiled binaries |
| Primary strength | Transparency, portability, integrated audit | Raw speed and breadth | Format breadth and rule engine |

The comparison is intentionally qualitative: the tools target different operating
points. HashCrypt's value is the complete, readable pipeline — identification,
parallel search, progress, cancellation and audit — in a codebase small enough to
discuss line by line.

## 7.7 Strengths and Weaknesses

**Strengths**

- Dependency-free CLI; single-file SQLite storage; offline by design.
- Clear separation between identification, engines, interfaces and storage.
- Real cooperative cancellation across thread and process boundaries.
- Constant-memory keyspace partitioning for arbitrarily large brute-force ranges.
- Integrated audit trail with success rate, throughput and per-algorithm statistics.
- Professional, consistent visual identity across terminal and browser.
- Portable across five Python minor versions and verified in CI.

**Weaknesses**

- Pure Python limits throughput relative to compiled and GPU tools.
- No adaptive-KDF cracking (bcrypt, Argon2, scrypt, PBKDF2).
- Dictionary load is whole-file and memory-resident.
- Threaded dictionary work is GIL-bound for tiny inputs.
- The dashboard is single-job, unauthenticated and bound to loopback.
- Identification is heuristic; ambiguous digests require trying multiple algorithms.

---

# 8. Deployment and User Guide

## 8.1 Prerequisites

| Requirement | Detail |
|---|---|
| Python | 3.9 or newer |
| Operating system | Linux, macOS or Windows (developed and tested on Kali Linux) |
| Dependencies | None for the CLI; Flask ≥ 2.3 for the dashboard |
| Storage | Write access to the project directory for `data/audit_log.db` |
| Browser | Any modern browser for the optional dashboard |

## 8.2 Installation

### Option A — run from the repository (no installation)

```bash
git clone <repository-url> hashcrypt
cd hashcrypt
python3 -m hashcrypt --version
```

### Option B — editable install with the `hashcrypt` command

```bash
cd hashcrypt
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[web]"
hashcrypt --version
```

### Option C — system installation on Kali/Debian

PEP 668 may block system-wide pip writes. Use a virtual environment, `pipx`, or the
explicit override:

```bash
pip install --break-system-packages -e ".[web]"
```

## 8.3 Quick Start

### Identify a hash

```bash
hashcrypt identify 8621ffdbc5698829397d97767ac13db3
```

### Dictionary attack

```bash
hashcrypt crack 8621ffdbc5698829397d97767ac13db3 \
         -w /usr/share/wordlists/rockyou.txt -t 8
```

### Brute force

```bash
hashcrypt crack <sha256-of-xyz> -b "abcxyz" -l 3 3 -t 6
```

### Multiprocess brute force

```bash
hashcrypt crack <md5> -b "abcdefgh" -l 6 6 -p -t 4
```

### Salted candidates

```bash
hashcrypt crack 92ed27fdbab41578a1d7d43fc1e61d8a \
         -w wordlists/common_passwords.txt --salt 2024 --salt-pos prepend
```

### Ambiguous MD5/NTLM digest

```bash
hashcrypt crack f7eb9c06fafaa23c4bcf22ba6781c1e2 \
         -w wordlists/common_passwords.txt
```

When no algorithm is forced and the digest is 32 hex characters, the CLI attempts
MD5 and then NTLM automatically.

### Audit review

```bash
hashcrypt history
hashcrypt history --found-only --limit 10
hashcrypt stats
```

### Generate reference digests

```bash
hashcrypt gen dragon --algorithms md5 ntlm sha256
```

### Web dashboard

```bash
hashcrypt web --port 5000
# open http://127.0.0.1:5000
```

## 8.4 Command Reference

| Command | Key options | Purpose |
|---|---|---|
| `identify <hash>` | — | Rank algorithms for a digest |
| `gen <word>` | `--algorithms` | Produce reference digests |
| `crack <hash>` | `-w`, `-a`, `-b`, `-l`, `-t`, `-p`, `--salt`, `--salt-pos`, `--db`, `--no-log`, `--note` | Run a recovery session |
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
| `--salt-pos append\|prepend` | Where to apply the salt | `append` |
| `--db PATH` | Audit database path | `data/audit_log.db` |
| `--no-log` | Do not write an audit row | Off |
| `--note TEXT` | Free-text note stored with the row | None |

## 8.5 Web Dashboard Walkthrough

1. Start the server: `hashcrypt web --port 5000`.
2. Open `http://127.0.0.1:5000`.
3. Paste a digest. The identification card updates as you type and shows candidates
   with confidence bars.
4. Select an algorithm or leave it on auto. Choose a wordlist path or enter a
   brute-force charset and length range. Adjust the thread slider.
5. Press **Identify & Crack**. The session card shows a live progress bar, attempts,
   rate and elapsed time.
6. Press **Stop** to abort cooperatively. The state changes to `aborted` and no audit
   row is written.
7. On success, the recovered plaintext appears with a **Copy** button.
8. The audit-history table at the bottom lists recent sessions with status badges and
   rates.

## 8.6 Data and Configuration Files

| Path | Purpose | Tracked by Git |
|---|---|---|
| `data/audit_log.db` | Runtime audit database | No |
| `wordlists/common_passwords.txt` | Bundled 33-entry demonstration list | Yes |
| `hashcrypt/templates/index.html` | Dashboard template | Yes |
| `pyproject.toml` | Package metadata and entry point | Yes |
| `requirements.txt` | Optional Flask dependency | Yes |

## 8.7 Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `externally-managed-environment` on pip | PEP 668 system Python | Use a virtual environment, `pipx`, or `--break-system-packages` |
| `Flask is not installed` | Dashboard extra absent | `pip install flask` or `pip install -e ".[web]"` |
| `wordlist not found` | Incorrect path | Verify the path; a relative path is resolved from the current directory |
| Port already in use | Another process is bound | Choose another port with `--port` |
| No colour in output | stdout is not a TTY or `--no-color` is set | Run directly in a terminal |
| MD4 errors on OpenSSL 3 | Legacy provider disabled | The pure-Python fallback handles it automatically |
| Very high memory use | Large wordlist loaded into RAM | Split the wordlist or use brute force for narrow keyspaces |
| Database permission error | Directory is read-only | Run from a writable directory or pass `--db` |
| Empty history | No completed sessions yet | Complete a non-aborted search first |

## 8.8 Maintenance

- **Version updates:** change `version` in `pyproject.toml` and `__version__` in
  `hashcrypt/__init__.py` together; the banner and dashboard read the latter.
- **Regression testing:** run `python3 tests/run_tests.py` after every change.
- **Schema changes:** the schema script is idempotent for new tables and indexes;
  altering existing columns requires a migration step.
- **Database cleanup:** remove `data/audit_log.db` to start a fresh audit trail.
- **Packaging:** `pip install -e .` regenerates the console entry point; wheels
  include the dashboard template through `package-data`.

---

# 9. Security, Legal and Responsible Use

## 9.1 Threat Model

| Asset | Location | Sensitivity |
|---|---|---|
| Recovered plaintexts | Audit database, process memory | High |
| Target digests | Audit database, command line | Medium |
| Wordlists | Filesystem | Low–medium |
| Dashboard controls | Local HTTP server | Medium |

The tool performs no outbound network requests, collects no telemetry, executes no
shell commands and does not evaluate untrusted code. Its primary security concerns
are local data protection and the exposure of the optional web interface.

## 9.2 Data Protection Controls

- The dashboard binds to `127.0.0.1` by default and must not be exposed to untrusted
  networks; it has no authentication layer.
- The audit database is excluded from version control. It should be stored on an
  encrypted volume with restrictive filesystem permissions.
- Recovered plaintexts should be deleted or archived securely after an engagement.
- Command lines containing target hashes or salts may be captured by shell history;
  clear history or use a protected session where this matters.
- The Flask development server is suitable for local use only. A production
  deployment would require authentication, TLS, CSRF protection and a hardened WSGI
  server.

## 9.3 Legal and Compliance Statement

HashCrypt is a dual-use instrument. It may be used only where the operator holds
explicit permission, a contractual mandate, or another lawful basis for testing the
credentials concerned. Computer-access, privacy and data-protection laws differ
between jurisdictions; the operator is responsible for determining which rules apply
and for complying with them.

The authors provide the software under the MIT licence without warranties and accept
no liability for damage or misuse. Responsibility for every execution rests with the
operator.

## 9.4 Non-Goals

The project does not:

- attack remote services, protocols or authentication endpoints;
- harvest credentials from systems;
- bypass access controls;
- provide stealth, persistence or exfiltration features;
- process data belonging to third parties without a lawful basis.

Its scope is limited to offline analysis of digests supplied by the operator.

---

# 10. Limitations and Future Work

## 10.1 Current Limitations

| Area | Limitation | Impact |
|---|---|---|
| Throughput | Pure Python; no GPU or native extensions | 10⁵ hashes/s versus 10⁹+ for GPU tools |
| Hash coverage | Fast hashes only | bcrypt, Argon2, scrypt and PBKDF2 are identified but not cracked |
| Attack modes | Dictionary and brute force only | No rule mutation, masks, combinator or hybrid attacks |
| Dictionary memory | Whole wordlist loaded into RAM | Very large lists require substantial memory |
| GIL | Small-input hashing does not scale linearly with threads | Process mode is required for CPU saturation |
| Identification | Heuristic, length/charset ambiguity | Multiple algorithms must sometimes be attempted |
| Web | Single job, single operator, no authentication | Not suitable for shared or remote deployment |
| Storage | No retention policy or encryption | The database must be protected externally |
| Auditing | No signed or tamper-evident records | Suitable for reporting, not for chain of custody |
| Platform | Multiprocessing requires a POSIX-like fork model in practice | Windows behaviour is less exercised |

## 10.2 Future Work

1. **GPU backend.** Add an optional CUDA/OpenCL kernel backend while keeping the
   Python engine as the reference path.
2. **Rule-based mutation engine.** Apply case transforms, suffixes, leetspeak and
   year patterns to dictionary words before hashing.
3. **Mask attacks.** Per-position character classes (`?l?l?d?d`) with the same
   arithmetic slicing used by the brute-force engine.
4. **Adaptive-KDF modules.** Integrate bcrypt, scrypt, Argon2 and PBKDF2 through
   well-tested libraries, exposing them behind the same result and audit contract.
5. **Streaming wordlists.** Process files in bounded-memory windows instead of
   loading them fully.
6. **Resumable sessions.** Persist the last completed slice so interrupted work can
   continue without rescanning.
7. **Multi-job web queue.** Replace the single global job with a queue, per-job
   identifiers and server-sent events for progress.
8. **Web hardening.** Authentication, TLS, CSRF protection and a production WSGI
   server for any non-local deployment.
9. **Database migrations.** Version the schema and support upgrades without manual
   intervention.
10. **Packaging and distribution.** Publish wheels to PyPI, add type hints and
    generate API documentation automatically.
11. **Broader identification.** Add more structured formats and optional online
    lookup adapters, with explicit privacy controls.
12. **Benchmark harness.** Automate throughput measurements across algorithms,
    engines and worker counts for regression tracking.

---

# 11. Conclusion

HashCrypt delivers a complete, transparent hash identification and credential-
recovery workflow in a compact Python codebase. The project met its functional
objectives: it identifies digests through 35 rules, recovers passwords with
dictionary and brute-force engines, supports thread and process parallelism, applies
salts, reports live progress, aborts safely, and records every completed session in
SQLite. It provides both a terminal interface with a distinctive DANGER identity and
an optional offline dashboard.

The engineering work extended beyond feature delivery. Work partitioning was made
arithmetic and disjoint; progress accounting was batched to reduce contention;
cancellation was propagated across process boundaries through a shared event; MD4
was implemented and validated so NTLM works on modern OpenSSL builds; packaging and
CI were added so the tool installs and runs across five Python versions. The final
suite passes 32 of 32 checks, and the benchmark records 145,000–200,000 hashes per
second on a two-vCPU reference machine.

The project also produced a useful negative result and a positive one. On the
negative side, Python threads do not saturate CPU for tiny hashes because of the GIL;
the process engine is necessary for that workload. On the positive side, SHA-256
outperformed MD5 on the test CPU thanks to hardware SHA extensions — a reminder that
throughput depends on implementation and hardware as much as on digest size.

The most important outcome is traceability. Every stage can be explained with a
concrete artefact: a rule table, a partitioning formula, a probe loop, a stop event,
a schema or a test. That makes the project suitable for technical discussion and gives
future contributors a clear foundation for GPU acceleration, richer attack modes and
hardened web deployment.

---

# 12. References

1. R. Rivest, *The MD4 Message-Digest Algorithm*, RFC 1320, April 1992.
2. R. Rivest, *The MD5 Message-Digest Algorithm*, RFC 1321, April 1992.
3. National Institute of Standards and Technology, *Secure Hash Standard (SHS)*,
   FIPS PUB 180-4, August 2015.
4. National Institute of Standards and Technology, *SHA-3 Standard: Permutation-
   Based Hash and Extendable-Output Functions*, FIPS PUB 202, August 2015.
5. M. Sääskilahti et al., *BLAKE2: simpler, smaller, fast as MD5*, RFC 7693,
   January 2017.
6. A. Biryukov, D. Dinu, D. Khovratovich, S. Josefsson, *Argon2 Memory-Hard Function
   for Password Hashing and Proof-of-Work Applications*, RFC 9106, September 2021.
7. N. Provos and D. Mazières, *A Future-Adaptable Password Scheme*, USENIX Annual
   Technical Conference, 1999 (bcrypt).
8. National Institute of Standards and Technology, *Digital Identity Guidelines —
   Authentication and Lifecycle Management*, NIST SP 800-63B, 2017 (updated 2020).
9. OWASP Foundation, *Password Storage Cheat Sheet*, OWASP Cheat Sheet Series.
10. Microsoft, *NT LAN Manager (NTLM) Authentication Protocol*, MS-NLMP.
11. Python Software Foundation, *hashlib — Secure hashes and message digests*,
    Python 3 documentation.
12. Python Software Foundation, *concurrent.futures — Launching parallel tasks*,
    Python 3 documentation.
13. Python Software Foundation, *multiprocessing — Process-based parallelism*,
    Python 3 documentation.
14. SQLite Consortium, *SQLite Documentation*.
15. Pallets Projects, *Flask Documentation*.
16. Hashcat Project, *Hashcat Wiki — Modes, Attack Types and Performance*.
17. Openwall Project, *John the Ripper Documentation*.
18. Offensive Security, *Kali Linux Documentation*.

---

# Appendix A — Command-Line Reference

## A.1 Global Options

| Option | Description |
|---|---|
| `--version` | Print `HashCrypt v2.1.0` and exit |
| `--no-color` | Disable ANSI colour; accepted before or after the subcommand |
| `-h, --help` | Show help for the root command or any subcommand |

## A.2 `identify`

```text
hashcrypt identify <hash>
```

Prints length, character set, best guess, ranked candidates with confidence bars and
the engine-compatible algorithm (if any).

## A.3 `gen`

```text
hashcrypt gen <word> [--algorithms ALGO [ALGO ...]]
```

Default algorithm list: `md5 ntlm sha1 sha256 sha512`. Any registered algorithm is
accepted, including SHA-3, BLAKE2, MD4 and SHA-224/384.

## A.4 `crack`

```text
hashcrypt crack <hash>
                 [-w PATH] [-a ALGO] [-b CHARSET] [-l MIN MAX]
                 [-t N] [-p] [--salt TEXT] [--salt-pos append|prepend]
                 [--db PATH] [--no-log] [--note TEXT]
```

At least one of `-w` or `-b` is required. Dictionary runs first; brute force runs only
if the dictionary does not succeed. Exit codes: 0 cracked, 1 exhausted, 2 invalid
input, 130 interrupted.

## A.5 `history`

```text
hashcrypt history [--found-only] [--algo ALGO] [--limit N] [--db PATH]
```

Rows are ordered newest first. The footer summarises sessions, cracked count, total
attempts, average time, best rate and tracked wordlists.

## A.6 `stats`

```text
hashcrypt stats [--db PATH]
```

Aggregates up to 10,000 sessions: success rate, failed count, total attempts, CPU
time, best rate, per-algorithm counts, cracked-by-method counts and the last session.

## A.7 `web`

```text
hashcrypt web [--host HOST] [--port PORT]
```

Defaults: `127.0.0.1:5000`. Requires Flask.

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

Field semantics:

| Field | Type | Meaning |
|---|---|---|
| `ts_utc` | TEXT | UTC timestamp with `UTC` suffix |
| `hash_algo` | TEXT | Engine algorithm used (`md5`, `ntlm`, `sha256`, …) |
| `target_hash` | TEXT | Lowercase digest being attacked |
| `method` | TEXT | `dictionary` or `bruteforce` |
| `found` | INTEGER | 0 = exhausted, 1 = recovered |
| `plaintext` | TEXT | Recovered password or NULL |
| `attempts` | INTEGER | Candidates hashed |
| `total_candidates` | INTEGER | Wordlist size or keyspace size |
| `elapsed_sec` | REAL | Wall-clock duration |
| `rate_hps` | REAL | Attempts ÷ elapsed |
| `workers` | INTEGER | Requested worker count |
| `engine` | TEXT | `threading` or `multiprocessing` |
| `wordlist` | TEXT | Wordlist path (dictionary runs) |
| `salt_used` | TEXT | Salt value, if any |
| `user_note` | TEXT | Operator note |

---

# Appendix C — Project Structure

```text
Project-03-Hash-Cracker/
├── hashcrypt/
│   ├── __init__.py             package metadata and version
│   ├── __main__.py             python -m hashcrypt entry point
│   ├── identifier.py           35 identification rules and scoring
│   ├── cracker.py              engines, MD4, salts, abort, orchestration
│   ├── cli.py                  argument parsing, banner, progress, reporting
│   ├── webapp.py               Flask routes and background job runner
│   ├── storage.py              SQLite schema, audit logging, statistics
│   └── templates/
│       └── index.html          dashboard markup, CSS and JavaScript
├── tests/
│   └── run_tests.py            32 self-tests
├── wordlists/
│   └── common_passwords.txt    33-entry demonstration wordlist
├── docs/
│   ├── dashboard.png           dashboard screenshot
│   └── PROJECT_DOCUMENTATION.md  this document
├── data/                       runtime directory (database, gitignored)
├── .github/workflows/ci.yml    Python 3.9–3.13 test matrix
├── pyproject.toml              package metadata and console script
├── requirements.txt            optional Flask dependency
├── README.md                   quick-start and feature overview
├── LICENSE                     MIT licence
└── .gitignore                  excludes data, caches and build artefacts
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
  [ok] MD4 multi-block
- Phase 4: audit storage
  [ok] log_session returns id
  [ok] history only-found
  [ok] stats aggregates
  [ok] wordlist tracked

32 passed, 0 failed
```

---

# Appendix E — Discussion and Viva Preparation

The following questions are representative of a technical discussion. Answers are
written to be delivered aloud or expanded with the corresponding artefact.

### E.1 Identification

**Q1. Why can't a hash be identified by length alone?**
Because digests of the same size are indistinguishable without context. MD5, NTLM,
MD4, MD2 and RIPEMD-128 all output 32 hexadecimal characters; SHA-256, SHA3-256 and
BLAKE2s-256 all output 64. Length narrows the field but cannot prove an algorithm.
HashCrypt therefore ranks candidates and uses structural markers where available.

**Q2. What are structural markers and why are they stronger?**
They are format-defined prefixes or patterns such as `$2b$` for bcrypt, `$6$` for
SHA-512 crypt, `$argon2id$` for Argon2 and `$NT$` for hashcat's NTLM notation. They
are part of the stored format, so a match identifies the family with near certainty,
unlike a length heuristic.

**Q3. Why is MD5 scored at 50% and NTLM at 45%?**
The values express how distinctive the fingerprint is, not a calibrated probability.
A 32-hex digest is inherently ambiguous; MD5 is the most common source, NTLM is the
next most likely in Windows environments, and MD4/MD2 are less frequent. The numbers
encode that ordering.

**Q4. What happens when identification finds a salted KDF format?**
The structural match returns the format name and sets `crackable = None`, because the
built-in engine does not implement adaptive KDFs. The operator is told to use a
format-aware tool. This prevents a misleading attempt against the wrong algorithm.

### E.2 Cracking

**Q5. Dictionary versus brute force — when do you use each?**
Dictionary first: real passwords follow predictable patterns, so a good wordlist
recovers many credentials in seconds. Brute force is a completeness strategy for
short or constrained passwords where the keyspace is measurable. HashCrypt runs the
dictionary first and only starts brute force if needed.

**Q6. How is the brute-force keyspace partitioned?**
Each length *n* has *bⁿ* candidates. The range `[0, bⁿ)` is divided into contiguous
half-open intervals of width `ceil(bⁿ / K)`, one per worker. A linear index is mapped
to a candidate by repeated `divmod` in base *b*. The intervals never overlap, so no
candidate is tested twice, and memory does not grow with the keyspace.

**Q7. Why compute the candidate from an index instead of generating all strings?**
Generating and storing all candidates would require memory proportional to the
keyspace — impossible for large ranges. Index arithmetic is constant-memory and lets
any worker start anywhere in the keyspace independently.

**Q8. Threads versus processes — what is the difference here?**
Threads share one interpreter and are constrained by the GIL for Python bytecode.
Processes have separate interpreters and run truly in parallel. The thread engine has
lower start-up cost and is the default; the process engine is preferred for
CPU-bound small-input hashing. Both produce identical plaintext results.

**Q9. Why does the process engine need a lock and a shared value?**
The attempt counter must be updated by multiple processes. `mp.Value` provides shared
memory and `mp.Lock` serialises updates. Updates are batched every 4096 candidates,
which reduces lock traffic dramatically.

**Q10. How does cancellation cross the process boundary?**
The caller's `threading.Event` cannot be shared directly with processes. The parent
starts a watcher thread that copies the flag into an `mp.Event`; workers check that
shared event every 4096 candidates and raise `SearchAborted`. The parent cancels
pending futures and marks the session aborted.

**Q11. Why is there a pure-Python MD4?**
NTLM is MD4 over UTF-16LE. OpenSSL 3 commonly ships without MD4 in the default
provider, so `hashlib.new("md4")` can fail. The fallback implements MD4 directly and
is validated against RFC 1320 vectors, keeping NTLM dependable on modern systems.

**Q12. How is the MD5/NTLM ambiguity resolved?**
For a 32-hex digest without a forced algorithm, the dictionary engine runs MD5 first
and then NTLM. The first match wins. The audit row records which algorithm succeeded.

**Q13. How do salts change the search?**
The salt is concatenated before hashing — `salt + word` or `word + salt`. The
candidate set is unchanged; only the digest input changes. The audit row stores the
salt and position so the run can be reproduced.

**Q14. How do you know the work partitioning is correct?**
By construction: chunks are contiguous slices of the list, and length slices are
half-open intervals whose union is the full range. Tests verify that known words are
found in both engines. The invariant is coverage without overlap.

### E.3 Interfaces and Storage

**Q15. Why SQLite instead of a server database?**
The tool is a local single-operator utility. SQLite requires no service, no
configuration and no network; it stores the audit trail in one file and supports the
required queries and indexes. A server database would add operational overhead with
no benefit at this scale.

**Q16. Why log failed sessions but not aborted ones?**
A failed session proves that the entire candidate set was evaluated without a match.
An aborted session covers only part of the set, so logging it as a completed audit
row would be misleading. The distinction preserves the meaning of the record.

**Q17. Why are there indexes on `target_hash` and `ts_utc`?**
`target_hash` supports repeated lookups for the same digest, and `ts_utc` supports
chronological listing and filtering. Both are inexpensive and keep the history view
responsive as the table grows.

**Q18. Why is only one web job allowed at a time?**
It keeps the state model simple and predictable: one global job dictionary, one stop
event, one progress stream. A queue would require per-job isolation, identifiers and
additional synchronisation. The limitation is documented and is a clear extension
point.

**Q19. What protects the dashboard?**
It binds to loopback by default, has no outbound network behaviour, uses parameterised
SQL and exposes no file-writing controls beyond the configured wordlist path. It has
no authentication and must not be exposed to untrusted networks. A production
deployment would add authentication, TLS and a hardened WSGI server.

**Q20. How is portability achieved?**
The CLI uses only the standard library and avoids platform-specific APIs; the CI
matrix runs the suite on Python 3.9 through 3.13. Flask is an optional extra, so the
core tool never depends on it.

### E.4 Performance and Verification

**Q21. What performance did you measure, and is it good?**
On a two-vCPU reference machine, the dictionary engine sustained 145,000–200,000
hashes per second over 200,000 candidates. That is appropriate for a pure-Python CPU
tool but far below GPU crackers, which reach billions per second. The project
optimises transparency and portability, not raw throughput.

**Q22. Why was SHA-256 faster than MD5 in your benchmark?**
The x86 CPU exposes SHA extensions that accelerate SHA-1/SHA-256 in hardware, while
MD5 is implemented in software. The result shows that algorithm and hardware
acceleration matter as much as digest length.

**Q23. How do you know the implementation is correct?**
Three layers: 32 automated checks, RFC 1320 vectors for MD4, and structural invariants
(disjoint coverage, deterministic plaintext). CI repeats the checks on five Python
versions. Abort behaviour and the dashboard were verified manually.

**Q24. What was the hardest engineering problem?**
Coordinating cancellation across two concurrency models without corrupting progress
or audit state. Threads can share an event directly; processes require a mirrored
event, a shared counter and a parent watcher. Batching updates and defining a single
`SearchAborted` contract made both engines behave uniformly.

**Q25. What would you do with more time?**
Add GPU acceleration, rule-based mutation and mask attacks; support adaptive KDFs
through tested libraries; stream large wordlists; add resumable sessions; harden the
web interface; and publish wheels with automated benchmarks.

---

# Appendix F — Glossary

| Term | Definition |
|---|---|
| Adaptive KDF | Key-derivation function whose cost is tunable (bcrypt, scrypt, Argon2, PBKDF2) |
| Attempt | One candidate hashed and compared |
| Brute force | Exhaustive enumeration of a charset and length range |
| Candidate | A guessed plaintext tested against the target digest |
| Charset | Set of characters used to build brute-force candidates |
| Chunk | Contiguous slice of a wordlist assigned to a worker |
| Cooperative abort | Cancellation requested through a shared flag; workers exit between work units |
| Digest | Fixed-length output of a hash function |
| Dictionary attack | Testing words from a curated list |
| GIL | Global Interpreter Lock; serialises Python bytecode across threads |
| Hash function | Deterministic mapping from arbitrary input to a fixed-size digest |
| Hex digest | Digest rendered as hexadecimal characters |
| Keyspace | Set of all candidates for a given charset and length range |
| NTLM | Windows challenge-response protocol; its stored hash is MD4 over UTF-16LE |
| Radix indexing | Mapping a linear index to a candidate through base-*b* digits |
| Rainbow table | Precomputed time-memory trade-off for hash inversion |
| Rate | Attempts per second |
| Salt | Known value combined with a candidate before hashing |
| Structural marker | Format-defined prefix or pattern that identifies a hash family |
| Worker | Thread or process executing a slice of the search |
| Wordlist | File of candidate plaintexts, one per line |

---

# Appendix G — Project Discussion: Presentation and Demonstration Plan

## G.1 Suggested Slide Outline (12 slides)

1. **Title** — HashCrypt, version 2.1.0, project discussion.
2. **Problem** — credential stores contain opaque digests; recovery is a routine audit task.
3. **Objectives** — identify, recover, parallelise, report, audit.
4. **Architecture** — four phases and two engineering phases; layered diagram.
5. **Identification** — 35 rules; length/charset plus structural markers; confidence ranking.
6. **Cracking engine** — dictionary and brute force; arithmetic partitioning; threads and processes.
7. **Safety and control** — cooperative abort across threads and processes; salts.
8. **Interfaces** — CLI commands and live progress; danger banner.
9. **Dashboard** — identification preview, live job, stop, audit table.
10. **Verification** — 32/32 tests, CI matrix, benchmark table.
11. **Results and limits** — throughput, comparison with GPU tools, limitations.
12. **Conclusion and future work** — achievements, next steps, questions.

## G.2 Ten-Minute Live Demonstration

| Time | Action | Talking point |
|---:|---|---|
| 0:00 | `hashcrypt --version` | Startup banner, session ribbon, version |
| 0:30 | `hashcrypt identify <md5>` | Candidate ranking and ambiguity |
| 1:30 | `hashcrypt identify '$2b$12$…'` | Structural marker outranks length |
| 2:30 | `hashcrypt crack <md5> -w wordlists/common_passwords.txt -t 4` | Dictionary workflow, framed report, audit row |
| 4:00 | `hashcrypt crack <sha256> -b abcxyz -l 3 3 -t 4` | Brute-force partitioning and progress |
| 5:00 | Repeat with `-p` | Process engine, identical result |
| 6:00 | Start a large brute force, press Ctrl+C | Cooperative abort, no audit row |
| 7:00 | `hashcrypt history` and `hashcrypt stats` | Audit trail and aggregates |
| 8:00 | `hashcrypt web --port 5000` | Dashboard preview, start, stop, history |
| 9:30 | `python3 tests/run_tests.py` | 32/32 verification |

## G.3 Demonstration Tips

- Use `--no-color` when projecting through a tool that strips ANSI, or run in a
  terminal with 256-colour support for the full banner.
- Precompute target digests before the session to avoid typing long hashes live.
- Use the bundled wordlist for deterministic results; avoid live wordlists whose
  contents may change between runs.
- Keep the audit database from a previous run for the history demonstration, then
  delete it if a clean state is required.
- If the dashboard is used, verify the port is free and Flask is installed in the
  active environment.
- For a short discussion, prioritise identification, partitioning, abort and the
  test results; these are the strongest technical points.

## G.4 Key Numbers to Remember

| Metric | Value |
|---|---|
| Identification rules | 20 digest signatures + 15 structural markers = 35 |
| Crackable algorithms | 14 |
| Automated checks | 32, all passing |
| CI interpreters | Python 3.9, 3.10, 3.11, 3.12, 3.13 |
| Measured throughput | 145k–200k hashes/s on 2 vCPU |
| Identification latency | ≈ 73 µs per analysis |
| Code size | ≈ 2,570 lines including template |
| Audit fields | 15 |
| Dashboard routes | 5 functional endpoints plus the index |

---

# Appendix H — Visual Appendix

The dashboard uses the same DANGER identity as the terminal: ember-red surfaces, red
gradient actions, monospace technical labels and semantic green for recovered
passwords.

![HashCrypt dashboard](dashboard.png)

The CLI banner is generated at runtime and therefore varies between sessions; a
representative render is included in the project README. Its layout is deterministic
at 78 columns, while the hex-rain canopies and session identifier change on every
launch.

---

*End of document.*



