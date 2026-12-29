import unittest
import socket
from typing import List, Tuple
from scan import scan_ports

class TestPortScanner(unittest.TestCase):
    """Unit tests for the local port scanner."""

    def test_scan_known_open_ports(self) -> None:
        """Test scanning ports when some are guaranteed to be listening."""
        start_port: int = 50000
        end_port: int = 50002
        
        # Open dummy sockets locally to simulate open ports
        socks: List[socket.socket] = []
        for port in range(start_port, end_port + 1):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(('localhost', port))
            s.listen(1)
            socks.append(s)

        try:
            open_ports: List[int] = scan_ports('localhost', (start_port, end_port))
            # Verify all bound ports were reported as open
            self.assertEqual(len(open_ports), 3)
            self.assertListEqual(open_ports, list(range(start_port, end_port + 1)))
        finally:
            # Clean up sockets immediately
            for s in socks:
                s.close()

    def test_scan_range_no_open_ports(self) -> None:
        """Test scanning a range where no ports are open (unbound sockets)."""
        # Pick high ports unlikely to be used
        start_port: int = 50100
        end_port: int = 50102

        open_ports: List[int] = scan_ports('localhost', (start_port, end_port))
        
        # Verify no ports reported open
        self.assertEqual(len(open_ports), 0)

    def test_scan_invalid_range_order(self) -> None:
        """Test handling when start port is greater than end port."""
        open_ports: List[int] = scan_ports('localhost', (5000, 4000))
        self.assertEqual(len(open_ports), 0)

if __name__ == '__main__':
    unittest.main()