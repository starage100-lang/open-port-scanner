import contextlib
import errno
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import unittest
from unittest.mock import patch

import scan


class InputTests(unittest.TestCase):
    def test_port_lists_and_ranges(self):
        self.assertEqual(scan.parse_ports('443,80,80,8000-8002'), [80,443,8000,8001,8002])

    def test_invalid_port_specs(self):
        for value in ['', '0', '65536', '90-80', '-1', '80,,443', '1-2-3', 'http', '1.5']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                scan.parse_ports(value)

    def test_invalid_settings_before_resolution(self):
        cases = [{'timeout':0}, {'timeout':float('nan')}, {'timeout':31}, {'workers':0}, {'workers':65}]
        with patch('scan.resolve_host') as resolve:
            for kwargs in cases:
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    scan.scan_host('127.0.0.1', [80], **kwargs)
            resolve.assert_not_called()

    def test_reference_api_reversed_range(self):
        with self.assertRaises(ValueError):
            scan.scan_ports('localhost', (5000,4000))

    def test_resolution_deduplicates_and_preserves_ipv6_scope(self):
        rows = [(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',0)),
                (socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',0)),
                (socket.AF_INET6,socket.SOCK_STREAM,6,'',('fe80::1',0,0,7))]
        with patch('scan.socket.getaddrinfo', return_value=rows):
            actual = scan.resolve_host('example.test')
        self.assertEqual(actual, [scan.Endpoint(socket.AF_INET,'127.0.0.1'),scan.Endpoint(socket.AF_INET6,'fe80::1',7)])


class ProbeTests(unittest.TestCase):
    def test_error_classification_and_socket_cleanup(self):
        cases = [(0,'open'),(errno.ECONNREFUSED,'closed'),(10061,'closed'),
                 (errno.ETIMEDOUT,'timed_out'),(10060,'timed_out'),
                 (errno.ENETUNREACH,'unreachable'),(10065,'unreachable'),(errno.EACCES,'error')]
        for code,status in cases:
            with self.subTest(code=code), patch('scan.socket.socket') as socket_class:
                sock = socket_class.return_value.__enter__.return_value
                sock.connect_ex.return_value = code
                result = scan.probe_port(scan.Endpoint(socket.AF_INET,'127.0.0.1'),80,0.2)
                self.assertEqual(result.status,status)
                sock.settimeout.assert_called_once_with(0.2)
                socket_class.return_value.__exit__.assert_called_once()

    def test_ipv6_connect_tuple_and_timeout(self):
        with patch('scan.socket.socket') as socket_class:
            sock = socket_class.return_value.__enter__.return_value
            sock.connect_ex.side_effect = socket.timeout()
            result = scan.probe_port(scan.Endpoint(socket.AF_INET6,'fe80::1',4),443,0.1)
            self.assertEqual(result.status,'timed_out')
            sock.connect_ex.assert_called_once_with(('fe80::1',443,0,4))

    def test_socket_resource_error(self):
        with patch('scan.socket.socket', side_effect=OSError(errno.EMFILE,'test')):
            result = scan.probe_port(scan.Endpoint(socket.AF_INET,'127.0.0.1'),80,0.1)
        self.assertEqual((result.status,result.error_code),('error',errno.EMFILE))


class IntegrationTests(unittest.TestCase):
    def test_real_closed_port(self):
        # Select an OS-assigned port, then release it before connecting. On macOS,
        # a bound, non-listening socket can drop connections instead of refusing them.
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as reserved:
            reserved.bind(('127.0.0.1',0))
            port = reserved.getsockname()[1]
        report=scan.scan_host('127.0.0.1',[port],timeout=3)
        self.assertEqual(report['summary']['closed'],1,report)

    def test_real_ipv4_listener_json_cli(self):
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as server:
            server.bind(('127.0.0.1',0))
            server.listen(2)
            port = server.getsockname()[1]
            result = subprocess.run([sys.executable,str(Path(scan.__file__)), '127.0.0.1','--ports',str(port),'--json'],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr + result.stdout)
        report=json.loads(result.stdout)
        self.assertEqual(report['summary']['open'],1, report)
        self.assertEqual(report['results'][0]['port'],port)

    def test_real_ipv6_listener(self):
        if not socket.has_ipv6:
            self.skipTest('IPv6 unavailable')
        try:
            server=socket.socket(socket.AF_INET6,socket.SOCK_STREAM)
            self.addCleanup(server.close)
            server.bind(('::1',0))
        except OSError:
            self.skipTest('IPv6 loopback unavailable')
        server.listen(2)
        report=scan.scan_host('::1',[server.getsockname()[1]],family='ipv6')
        self.assertEqual(report['summary']['open'],1)

    def test_aggregation_resolves_once(self):
        endpoints=[scan.Endpoint(socket.AF_INET,'127.0.0.1'),scan.Endpoint(socket.AF_INET6,'::1')]
        def probe(endpoint,port,timeout):
            return scan.PortResult(endpoint.address,port,'open' if port==80 else 'closed')
        with patch('scan.resolve_host',return_value=endpoints) as resolve, patch('scan.probe_port',side_effect=probe):
            report=scan.scan_host('localhost',[443,80,80],workers=2)
        resolve.assert_called_once()
        self.assertEqual(report['summary']['open'],2)
        self.assertEqual(report['summary']['closed'],2)
        self.assertEqual(len(report['results']),4)


class CliTests(unittest.TestCase):
    def test_invalid_input_exit(self):
        with contextlib.redirect_stderr(io.StringIO()) as output:
            self.assertEqual(scan.main(['127.0.0.1','--ports','65536']),2)
        self.assertIn('Input or resolution error',output.getvalue())

    def test_dns_failure_exit(self):
        with patch('scan.resolve_host',side_effect=socket.gaierror('test failure')), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(scan.main(['invalid.test']),2)

    def test_unreachable_exit_and_json(self):
        endpoint=scan.Endpoint(socket.AF_INET,'127.0.0.1')
        with patch('scan.resolve_host',return_value=[endpoint]), patch('scan.probe_port',return_value=scan.PortResult('127.0.0.1',80,'unreachable')), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(scan.main(['127.0.0.1','--ports','80','--json']),1)
        self.assertEqual(json.loads(output.getvalue())['summary']['unreachable'],1)


if __name__=='__main__':
    unittest.main()
