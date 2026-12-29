# Native platform verification

Verified on 2026-12-28 (America/Chicago) in [GitHub Actions run 52451339864](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864). Tested commit: `fb7b493bf6d112e18701204de00622c4fe4459a7`.

| Native runner | Python version | Result | Evidence |
|---|---|---|---|
| macos-15-intel | 3.10.22 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864/job/162257924384) |
| windows-latest | 3.10.11 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864/job/162257924636) |
| windows-latest | 3.12.10 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864/job/162257924667) |
| macos-15-intel | 3.12.10 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864/job/162257924703) |
| ubuntu-latest | 3.10.22 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864/job/162257924732) |
| ubuntu-latest | 3.12.16 | 15 passed; 0 skipped | [Job result](https://github.com/starage100-lang/open-port-scanner/actions/runs/52451339864/job/162257924744) |

All 6 combinations passed: **90 test executions, zero failures, zero errors, and zero skipped tests**. Each job also passed CLI help and uploaded its JSON evidence artifact. Documentation-only updates preserve the tested scanner, test source, and workflow.

## Original failure and correction

In the original [run 52424989401, attempt 1](https://github.com/starage100-lang/open-port-scanner/actions/runs/52424989401/attempts/1), Linux and Windows passed but the two macOS jobs were cancelled without an assigned runner or executed steps. GitHub's annotation was: “The job was not acquired by Runner of type hosted even after multiple attempts”. This was a runner acquisition failure, before Python setup. The `macos-15-intel` label remains a [supported Intel runner label](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job).

Retrying the original run obtained Intel runners and exposed a separate test fixture problem on both Python versions: `test_real_closed_port` kept a socket bound without listening, and macOS timed out rather than refusing the connection. Python setup, IPv4/IPv6 listener tests, and evidence uploads worked. The fixture now releases the OS-selected port before probing it and still requires a closed result. Another process could claim the port in that small interval; such a race would fail the assertion rather than silently pass. No scanner or JSON-export implementation change was needed.

The “#2” in the original link is the workflow run number, not a pull request number; no PR #2 existed when inspected.

## What was exercised

- Real IPv4 loopback listener detected as open, including running the CLI as a separate process and parsing its JSON report.
- Real IPv6 loopback listener detected as open.
- An OS-selected TCP port released before probing reported closed with a 3-second connection timeout.
- Port range validation, address-family resolution and deduplication, IPv6 scope handling, status classification and cleanup, DNS errors, JSON reporting, and exit codes.

The tests use local temporary sockets and synthetic fixtures; no external systems are scanned. No scanner implementation fixes were required by the completed native platform runs. The macOS correction changes the closed-port test fixture while preserving scanner behavior.

## Reproduce

From the repository root:

```text
python tools/run_tests.py --require-no-skips
```

Use `py -3` on Windows or `python3` on Linux/macOS when appropriate. A normal local run can omit `--require-no-skips` if IPv6 is intentionally unavailable; skipped tests must then be reported as unverified. The runner writes `test-results.json`, which is ignored by Git. Each CI job uploads that file as an evidence artifact.

## Boundaries

Completed results apply only to the OS/interpreter combinations in the table, plus the earlier local Windows/Python 3.12.10 checks. They do not certify every Linux distribution, macOS/Windows release, architecture, firewall policy, or other Python version. Apple Silicon is not verified by the Intel macOS image. Loopback success does not establish reachability to a remote host, and a TCP connection result is not a vulnerability finding.

## Historical Linux/Windows evidence from the original run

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
