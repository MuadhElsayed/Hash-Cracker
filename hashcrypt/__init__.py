"""
HashCrypt — Educational hash identification & cracking toolkit.

Modules:
    identifier  : Phase 1 - hash algorithm identification & structure analysis
    cracker     : Phase 2 - multi-threaded / multi-process dictionary + brute-force engine
    storage     : Phase 4 - SQLite result storage & audit history
    cli         : Phase 3 - command line interface
    webapp      : Phase 3 (optional) - Flask live-progress dashboard

Intended for legitimate credential-strength auditing in controlled, authorized
environments (labs, CTFs, your own accounts). Do not use against systems or
hashes you do not own or have written permission to test.
"""

__version__ = "2.0.0"
