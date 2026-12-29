"""TCP connect scanner for authorized diagnostics. Python 3.10+, no dependencies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
import errno
import ipaddress
import json
import math
import socket
import sys
import time


@dataclass(frozen=True)
class Endpoint:
    family: int
    address: str
    scope_id: int = 0


@dataclass(frozen=True)
class PortResult:
    address: str
    port: int
    status: str
    scope_id: int = 0
    error_code: int | None = None


def parse_ports(spec):
    """Parse comma-separated ports and inclusive ranges, deduplicated and sorted."""
    ports = set()
    for item in spec.split(','):
        parts = item.strip().split('-')
        if len(parts) not in (1, 2) or any(not p.strip().isascii() or not p.strip().isdigit() for p in parts):
            raise ValueError('Use ports like 22,80,443 or ranges like 8000-8010')
        start, end = int(parts[0]), int(parts[-1])
        if not 1 <= start <= end <= 65535:
            raise ValueError('Port ranges must be ascending and within 1–65535')
        ports.update(range(start, end + 1))
    return sorted(ports)


def resolve_host(host, family='auto'):
    """Resolve once and pin every unique address for the duration of this scan."""
    families = {'auto': socket.AF_UNSPEC, 'ipv4': socket.AF_INET, 'ipv6': socket.AF_INET6}
    if family not in families:
        raise ValueError('Family must be auto, ipv4, or ipv6')
    if not host or not host.strip() or any(c.isspace() for c in host):
        raise ValueError('Enter a hostname or IP address, without a URL or whitespace')
    # A literal target needs no DNS lookup. getaddrinfo also handles IPv6 scope IDs.
    try:
        ipaddress.ip_address(host.split('%', 1)[0])
        flags = socket.AI_NUMERICHOST
    except ValueError:
        flags = 0
    endpoints, seen = [], set()
    for af, _, _, _, address in socket.getaddrinfo(host, None, families[family], socket.SOCK_STREAM, 0, flags):
        if af not in (socket.AF_INET, socket.AF_INET6):
            continue
        endpoint = Endpoint(af, address[0], address[3] if af == socket.AF_INET6 else 0)
        if endpoint not in seen:
            endpoints.append(endpoint)
            seen.add(endpoint)
    if not endpoints:
        raise ValueError('No usable addresses resolved for the requested address family')
    return endpoints


def probe_port(endpoint, port, timeout):
    address = (endpoint.address, port, 0, endpoint.scope_id) if endpoint.family == socket.AF_INET6 else (endpoint.address, port)
    try:
        with socket.socket(endpoint.family, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            code = sock.connect_ex(address)
    except (socket.timeout, TimeoutError):
        return PortResult(endpoint.address, port, 'timed_out', endpoint.scope_id)
    except OSError as exc:
        return PortResult(endpoint.address, port, 'error', endpoint.scope_id, exc.errno)
    if code == 0:
        status = 'open'
    elif code in {errno.ECONNREFUSED, 10061}:
        status = 'closed'
    elif code in {errno.ETIMEDOUT, errno.EAGAIN, errno.EWOULDBLOCK, 10060, 10035}:
        status = 'timed_out'
    elif code in {errno.EHOSTUNREACH, errno.ENETUNREACH, 10065, 10051}:
        status = 'unreachable'
    else:
        status = 'error'
    return PortResult(endpoint.address, port, status, endpoint.scope_id, code or None)


def scan_host(host, ports, *, timeout=0.5, workers=16, family='auto'):
    ports = sorted(set(ports))
    if not ports or any(type(p) is not int or not 1 <= p <= 65535 for p in ports):
        raise ValueError('Choose at least one integer port within 1–65535')
    if not math.isfinite(timeout) or not 0 < timeout <= 30:
        raise ValueError('Timeout must be greater than 0 and at most 30 seconds')
    if type(workers) is not int or not 1 <= workers <= 64:
        raise ValueError('Workers must be within 1–64')
    endpoints = resolve_host(host, family)
    started = time.monotonic()
    tasks = ((endpoint, port) for endpoint in endpoints for port in ports)
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        results = list(pool.map(lambda item: probe_port(item[0], item[1], timeout), tasks))
    except BaseException:
        pool.shutdown(wait=True, cancel_futures=True)
        raise
    else:
        pool.shutdown(wait=True)
    counts = {status: sum(row.status == status for row in results)
              for status in ('open', 'closed', 'timed_out', 'unreachable', 'error')}
    return {'host': host, 'protocol': 'TCP', 'addresses': [asdict(e) for e in endpoints],
            'ports': ports, 'timeout_seconds': timeout, 'workers': workers,
            'elapsed_seconds': round(time.monotonic() - started, 3),
            'summary': counts, 'results': [asdict(row) for row in results]}


def scan_ports(host, port_range):
    """Reference-compatible function returning the union of open TCP ports."""
    start, end = port_range
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= 65535:
        raise ValueError('Range must be ascending and within 1–65535')
    report = scan_host(host, range(start, end + 1))
    return sorted({row['port'] for row in report['results'] if row['status'] == 'open'})


def main(argv=None):
    parser = argparse.ArgumentParser(description='TCP connect scanner for systems you own or have permission to test.')
    parser.add_argument('host', nargs='?', default='127.0.0.1', help='One hostname or IP; default: 127.0.0.1')
    parser.add_argument('--ports', default='1-1024', help='Ports/ranges, e.g. 22,80,443,8000-8010; default: 1-1024')
    parser.add_argument('--timeout', type=float, default=0.5, help='Connection timeout in seconds; default: 0.5')
    parser.add_argument('--workers', type=int, default=16, help='Concurrent connections, 1–64; default: 16')
    parser.add_argument('--family', choices=['auto', 'ipv4', 'ipv6'], default='auto')
    parser.add_argument('--json', action='store_true', help='Print all results as JSON')
    args = parser.parse_args(argv)
    try:
        report = scan_host(args.host, parse_ports(args.ports), timeout=args.timeout, workers=args.workers, family=args.family)
    except (ValueError, socket.gaierror) as exc:
        print(f'Input or resolution error: {exc}', file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('Scan interrupted. No complete report produced.', file=sys.stderr)
        return 130
    except OSError as exc:
        print(f'Scan error: {exc}', file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f'TCP results for {report["host"]} ({len(report["ports"])} selected ports per address)')
        for endpoint in report['addresses']:
            print(f'Address: {endpoint["address"]}' + (f'%{endpoint["scope_id"]}' if endpoint['scope_id'] else ''))
        for row in report['results']:
            if row['status'] == 'open':
                address = row['address'] + (f'%{row["scope_id"]}' if row['scope_id'] else '')
                print(f'OPEN  [{address}]:{row["port"]}')
        print('Summary: ' + ', '.join(f'{key}={value}' for key, value in report['summary'].items()))
        print('An open port means a TCP connection succeeded; it does not establish a vulnerability.')
    return 1 if report['summary']['error'] or report['summary']['unreachable'] else 0


if __name__ == '__main__':
    sys.exit(main())
