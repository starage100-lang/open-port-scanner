import socket
import argparse
from typing import List, Tuple

def scan_ports(host: str, port_range: Tuple[int, int]) -> List[int]:
    """
    Scans a range of ports on a specified host to see which are open.

    Args:
        host: The target hostname or IP address (e.g., 'localhost').
        port_range: A tuple containing the start port and end port (inclusive).

    Returns:
        A list of open port numbers.
    """
    open_ports = []
    start_port, end_port = port_range
    
    for port in range(start_port, end_port + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.1)  # Brief timeout for localhost scanning
            result = sock.connect_ex((host, port))
            if result == 0:
                open_ports.append(port)
                
    return open_ports

def main() -> None:
    """
    Main entry point for the port scanner tool.
    Parses command-line arguments and runs the scan.
    """
    parser = argparse.ArgumentParser(description="Simple localhost port scanner.")
    parser.add_argument(
        "host",
        nargs="?",
        default="localhost",
        help="The target host to scan (default: localhost). Can also use --host."
    )
    parser.add_argument(
        "start_port", 
        type=int, 
        help="The starting port number of the scan range."
    )
    parser.add_argument(
        "end_port", 
        type=int, 
        help="The ending port number of the scan range (inclusive)."
    )
    parser.add_argument(
        "--host",
        dest="host_flag",
        help="Alternative way to specify the target host."
    )

    args = parser.parse_args()

    # Determine which host variable to use, prioritizing the flag.
    target_host: str = args.host_flag if args.host_flag is not None else args.host

    print(f"Scanning {target_host} for open ports in range {args.start_port}-{args.end_port}...")
    
    try:
        open_ports = scan_ports(target_host, (args.start_port, args.end_port))
        
        if open_ports:
            print("\nFound open ports:")
            for port in open_ports:
                print(f"  - Port {port} is open")
        else:
            print("\nNo open ports found in specified range.")
            
    except ConnectionRefusedError:
        print(f"Error: Connection refused to {target_host}.")
    except socket.gaierror:
        print(f"Error: Could not resolve host {target_host}.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
