# Open Port Scanner

A dependency-free Python TCP connect scanner for Windows, Linux, and macOS. It tests selected ports on one host, supports IPv4 and IPv6, and can export a JSON report. Use only on systems you own or have explicit permission to test.

## Run

Open a terminal in this folder. Python 3.15.3 is the recommended interpreter; the code remains compatible with Python 3.10 or newer. No pip installation or administrator privileges are needed to run the scanner.

The recommended version is recorded in `.python-version`. On Windows, install it with `winget install --id Python.Python.3.15 --exact --source winget --scope user` and run the scanner with `py -3.15 scan.py --help`. On macOS, use the [official Python 3.15.3 installer](https://www.python.org/downloads/release/python-3153/) and check `python3.15 --version`. For Linux, follow the [official Unix installation guide](https://docs.python.org/3.15/using/unix.html) for a separate Python 3.15 installation; keep the operating system's Python intact. Use `python3.15 scan.py --help` on macOS or Linux.

GitHub Actions installs Python 3.15 on its Windows, Linux, and macOS Intel runners and runs the full suite alongside the existing Python 3.10/3.12 checks. This does not install Python on other personal computers. Historical test results below apply to their recorded versions; newer results are available in the workflow runs.

```powershell
# Windows: check selected local ports
py -3 scan.py 127.0.0.1 --ports 22,80,443,8000-8010
```

```sh
# Linux/macOS
python3 scan.py 127.0.0.1 --ports 22,80,443,8000-8010
```

With no arguments, the target is `127.0.0.1` and the port range is `1-1024`. To use a hostname, replace the address with a host within your authorized scope. Every unique address resolved for the hostname is tested; use an explicit IP or `--family ipv4` / `--family ipv6` to restrict it. DNS resolution occurs once before connections begin; OS DNS timing is outside the per-connection timeout.

```text
python scan.py --help
python scan.py ::1 --family ipv6 --ports 8000-8010
python scan.py 127.0.0.1 --ports 8000-8010 --timeout 1 --workers 8
python scan.py 127.0.0.1 --ports 8000-8010 --json > report.json
```

Replace `python` with `py -3` or `python3` as appropriate. The timeout applies to each connection; concurrency defaults to 16 and is limited to 64. Press Ctrl+C to interrupt; in-flight connections may finish before the program exits. Only a completed scan produces a report.

## Understand results

| Status | Meaning |
|---|---|
| open | A TCP connection succeeded from this computer. |
| closed | The connection was explicitly refused. |
| timed_out | No timely answer; filtering, loss, latency, or host state may explain it. |
| unreachable | The OS reported a host/network routing failure. |
| error | Another socket or local resource error occurred; JSON includes its error code when available. |

Text output lists open ports and counts all statuses. JSON includes every tested address/port pair, the resolved addresses, timeout, and summary. An open port does not identify the service or prove a vulnerability. A timeout does not prove that a port is closed. This tool makes normal TCP connections, which may be logged or trigger service activity. It does not perform UDP scans, stealth probes, exploits, credential tests, service fingerprinting, or vulnerability assessment.

Exit codes: `0` completed without unreachable/error results (timeouts can still be present); `1` scan/socket errors or unreachable results; `2` invalid input or DNS failure; `130` interruption. Check JSON status counts even when the process exits 0. Keep reports private when they identify internal systems.

## Test with a temporary local service

In one terminal:

```text
python -m http.server 8765 --bind 127.0.0.1
```

In another terminal, from this scanner's folder:

```text
python scan.py 127.0.0.1 --ports 8765
```

Expect `OPEN [127.0.0.1]:8765`. Stop the temporary service with Ctrl+C. If 8765 is already occupied, choose another available port for both commands.

## Automated checks and reference

```text
python -m unittest discover -s tests -v
```

All **15 tests passed** on Windows / Python 3.12.10 on 2026-12-28, including actual IPv4 and IPv6 loopback listeners, CLI JSON output, and an OS-selected port released before probing. Tests use mocks and temporary loopback sockets, not external hosts. The live checks required permission for localhost connections in the execution environment. The closed-port test uses a 3-second timeout because Windows can take longer than the default 0.5 seconds to return refusal; shorter waits may correctly produce a timed_out result.

Native GitHub Actions verification now passes on **Linux, Windows, and macOS 15 Intel with Python 3.10 and 3.12**: 15 tests per completed combination, with **zero skipped tests**, including real IPv4 and IPv6 listeners and closed-port detection. The original macOS runner acquisition failure was resolved by retrying; a subsequent macOS closed-port fixture failure was fixed by releasing the test socket before probing. No scanner implementation fixes were needed. See the [platform verification report](VERIFICATION.md) for job links, exact versions, the original failure diagnosis, and testing limits. Other OS releases, distributions, architectures, and Python versions have not been verified.

For repeatable verification and a JSON evidence file:

```text
python tools/run_tests.py --require-no-skips
```

The [compatibility workflow](.github/workflows/compatibility.yml) runs these checks on future code changes. The workflow intentionally ignores documentation-only commits.

The reference files from `C:/Users/stara/Desktop/UltronProjects/Python/OpenPortScanner/` are preserved in `originals/`; the Desktop folder was not changed. The research JSON and backups were not used as instructions or verification evidence. The new CLI uses `--ports` rather than the reference's positional start/end arguments. The callable `scan_ports(host, (start, end))` is retained, but invalid/reversed ranges now raise `ValueError` rather than silently returning an empty list. No license is assigned to the reference material.
