# Native platform verification

Verified on 2026-12-28 (America/Chicago) in [GitHub Actions run 52424989401](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401). Tested commit: `e6f2cda915b4db1d2f05bb5b0e4a196d63ba6c81`.

| Native runner | Python version | Result | Evidence |
|---|---|---|---|
| ubuntu-latest | 3.10.22 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/job/162170144220) |
| ubuntu-latest | 3.12.16 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/job/162170144705) |
| windows-latest | 3.10.11 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/job/162170144669) |
| windows-latest | 3.12.10 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/job/162170144743) |
| macos-15-intel | 3.10 requested; not executed | queued; unverified | [Job status](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/job/162170144504) |
| macos-15-intel | 3.12 requested; not executed | queued; unverified | [Job status](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/job/162170144621) |

The 4 completed combinations passed: **60 test executions, zero failures, zero errors, and zero skipped tests**. Both macOS jobs are still queued without a runner; native macOS compatibility is **not yet verified**. The test runner fails a job if IPv6 or any other test is skipped. Each completed job also passed the CLI help check. The documentation-only commit that records these results preserves the tested scanner and test source.

Evidence snapshot: 2026-12-29 01:29:51 UTC. The original [macos-latest attempt](https://github.com/starage100-lang/open-port-scanner/actions/runs/52423958272) also remained queued. The workflow now selects the documented macOS 15 Intel image to try a separate runner pool. Pending jobs are a runner scheduling limitation, not a passing test or a diagnosed scanner failure. Check the linked job pages for newer results.

## What was exercised

- Real IPv4 loopback listener detected as open, including running the CLI as a separate process and parsing its JSON report.
- Real IPv6 loopback listener detected as open.
- An OS-selected, reserved, non-listening TCP port reported closed with a 3-second connection timeout.
- Port range validation, address-family resolution and deduplication, IPv6 scope handling, status classification and cleanup, DNS errors, JSON reporting, and exit codes.

The tests use local temporary sockets and synthetic fixtures; no external systems are scanned. No scanner implementation fixes were required by the completed native platform runs. The change adds ongoing CI and a machine-readable test evidence runner rather than altering working scanner behavior.

## Reproduce

From the repository root:

```text
python tools/run_tests.py --require-no-skips
```

Use `py -3` on Windows or `python3` on Linux/macOS when appropriate. A normal local run can omit `--require-no-skips` if IPv6 is intentionally unavailable; skipped tests must then be reported as unverified. The runner writes `test-results.json`, which is ignored by Git. Each CI job uploads that file as an evidence artifact.

## Boundaries

Completed results apply only to the OS/interpreter combinations in the table, plus the earlier local Windows/Python 3.12.10 checks. They do not certify every Linux distribution, macOS/Windows release, architecture, firewall policy, or other Python version. Apple Silicon is not verified by the Intel macOS image. Loopback success does not establish reachability to a remote host, and a TCP connection result is not a vulnerability finding.

## Retrieved test evidence

```json
[
  {
    "job": "ubuntu-latest / Python 3.10",
    "id": 162170144220,
    "platform": "Linux-7.0.0-1021-aws-x86_64-with-glibc2.43",
    "python": "3.10.22",
    "tests_run": 15,
    "failures": 0,
    "errors": 0,
    "skipped": [],
    "successful": true
  },
  {
    "job": "windows-latest / Python 3.10",
    "id": 162170144669,
    "platform": "Windows-10-10.0.26100-SP0",
    "python": "3.10.11",
    "tests_run": 15,
    "failures": 0,
    "errors": 0,
    "skipped": [],
    "successful": true
  },
  {
    "job": "ubuntu-latest / Python 3.12",
    "id": 162170144705,
    "platform": "Linux-7.0.0-1024-azure-x86_64-with-glibc2.43",
    "python": "3.12.16",
    "tests_run": 15,
    "failures": 0,
    "errors": 0,
    "skipped": [],
    "successful": true
  },
  {
    "job": "windows-latest / Python 3.12",
    "id": 162170144743,
    "platform": "Windows-2025Server-10.0.26100-SP0",
    "python": "3.12.10",
    "tests_run": 15,
    "failures": 0,
    "errors": 0,
    "skipped": [],
    "successful": true
  }
]
```
