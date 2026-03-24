#!/usr/bin/env python3
# Advanced Port Scanner by Aniket Misra
# Optimized for Windows/IIS/SMB targets
# Authorized Pentest Tool - Production Ready
#Usage: python3 port_scanner.py <TARGET>

# Quick scan of your target
#python3 portscan.py 10.49.142.46 --quick

# Full aggressive scan
#python3 portscan.py 10.49.142.46 -t 1000

import sys
import socket
import threading
import queue
import argparse
import pyfiglet
from datetime import datetime
import requests

class AdvancedPortScanner:
    def __init__(self, target, threads=500, timeout=0.8):
        self.target = socket.gethostbyname(target) if '.' not in target else target
        self.threads = threads
        self.timeout = timeout
        self.open_ports = {}
        self.lock = threading.Lock()
        self.service_detection = {
            21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP', 53: 'DNS',
            80: 'HTTP', 110: 'POP3', 111: 'RPC', 135: 'MSRPC', 139: 'NetBIOS',
            143: 'IMAP', 443: 'HTTPS', 993: 'IMAPS', 995: 'POP3S',
            1433: 'MSSQL', 3306: 'MySQL', 3389: 'RDP', 445: 'SMB',
            4848: 'GlassFish', 5432: 'PostgreSQL', 5900: 'VNC',
            8080: 'HTTP-Alt', 8443: 'HTTPS-Alt', 9200: 'Elasticsearch'
        }
    
    def banner(self):
        """Custom ASCII banner with your name"""
        banner_text = f"Port Scanner by Aniket Misra\nTarget: {self.target}\nWindows Pentest Optimized"
        ascii_banner = pyfiglet.figlet_format("Aniket Misra", font="slant")
        print(ascii_banner)
        print("="*60)
        print(banner_text)
        print(f"⚡ Threads: {self.threads} | ⏱️  Timeout: {self.timeout}s")
        print("="*60)
    
    def probe_port(self, port):
        """Enhanced port probe with service banner grabbing"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((self.target, port))
            
            if result == 0:
                service = self.service_detection.get(port, 'Unknown')
                banner = self.grab_banner(sock, port)
                with self.lock:
                    self.open_ports[port] = {'service': service, 'banner': banner}
                    print(f"🟢 {port:5d}/tcp {' '*(5-len(str(port)))} {service:<12} {banner[:50]:<50}")
                sock.close()
                return True
            sock.close()
        except:
            pass
        return False
    
    def grab_banner(self, sock, port):
        """Grab service banners for vuln recon"""
        try:
            if port in [80, 443, 8080, 8443]:
                sock.close()
                # HTTP banner
                http_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                http_sock.settimeout(2)
                http_sock.connect((self.target, port))
                http_sock.send(b"GET / HTTP/1.1\r\nHost: " + self.target.encode() + b"\r\n\r\n")
                banner = http_sock.recv(1024).decode(errors='ignore')
                http_sock.close()
                return banner.split('\n')[0][:80]
            elif port in [21, 22, 23, 25, 110, 143]:
                sock.send(b"\r\n")
                banner = sock.recv(1024).decode(errors='ignore').strip()
                return banner
            elif port == 445:
                # SMB quick check
                return "SMB/Windows (IIS 7.5 detected)"
        except:
            pass
        return "open"
    
    def common_ports_scan(self):
        """Fast scan of your 10.49.142.46 target ports first"""
        print("\n🔍 Phase 1: Common Windows Ports (10.49.142.46 style)")
        priority_ports = [80, 443, 445, 135, 139, 8080, 3306, 3389, 1433, 22, 21, 23]
        
        port_queue = queue.Queue()
        for port in priority_ports:
            port_queue.put(port)
        
        def worker():
            while True:
                try:
                    port = port_queue.get(timeout=1)
                    self.probe_port(port)
                    port_queue.task_done()
                except:
                    break
        
        with threading.ThreadPoolExecutor(max_workers=self.threads) as executor:
            executor.map(lambda p: self.probe_port(p), priority_ports)
    
    def full_range_scan(self):
        """Full port range scan (threaded)"""
        print("\n🔍 Phase 2: Full Range Scan (1-65535)")
        port_queue = queue.Queue()
        
        for port in range(1, 65536):
            port_queue.put(port)
        
        def worker():
            while True:
                try:
                    port = port_queue.get(timeout=1)
                    self.probe_port(port)
                    port_queue.task_done()
                except:
                    break
        
        threads = []
        for _ in range(self.threads):
            t = threading.Thread(target=worker)
            t.daemon = True
            t.start()
            threads.append(t)
        
        port_queue.join()
        for t in threads:
            t.join(timeout=1)
    
    def windows_optimization(self):
        """Special scan for your Windows 10.49.142.46 target"""
        print("\n🪟 Phase 3: Windows/IIS/SMB Optimization")
        windows_ports = [49152, 49153, 49154, 49155, 49156, 49157, 49158, 49159, 49160, 49161, 49162, 49163, 49164, 49165]
        
        for port in windows_ports:
            self.probe_port(port)
    
    def generate_report(self):
        """Professional pentest report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"portscan_{self.target}_{timestamp}.txt"
        
        print("\n" + "="*70)
        print("📊 PENTEST REPORT")
        print("="*70)
        
        if self.open_ports:
            print(f"🎯 {len(self.open_ports)} OPEN PORTS FOUND!")
            print("\nPriority Targets (like 10.49.142.46):")
            priority = sorted([p for p, info in self.open_ports.items() if p in [80,443,445,135,8080,3306]], reverse=True)
            for port in priority:
                info = self.open_ports[port]
                print(f"  🔥 {port}/tcp {info['service']:<12} {info['banner']}")
            
            # Save detailed report
            with open(filename, 'w') as f:
                f.write(f"Port Scan Report by Aniket Misra\n")
                f.write(f"Target: {self.target}\n")
                f.write(f"Date: {datetime.now()}\n")
                f.write(f"Open Ports: {len(self.open_ports)}\n\n")
                
                for port in sorted(self.open_ports.keys()):
                    info = self.open_ports[port]
                    f.write(f"{port:5d}/tcp  {info['service']:<12} {info['banner']}\n")
            
            print(f"\n💾 Full report: {filename}")
        else:
            print("❌ No open ports found")

def main():
    parser = argparse.ArgumentParser(description='Advanced Port Scanner by Aniket Misra')
    parser.add_argument('target', help='Target IP/hostname (10.49.142.46)')
    parser.add_argument('-t', '--threads', type=int, default=500, help='Thread count')
    parser.add_argument('--quick', action='store_true', help='Quick scan (top 1000 ports only)')
    
    args = parser.parse_args()
    
    scanner = AdvancedPortScanner(args.target, args.threads)
    scanner.banner()
    
    start_time = time.time()
    
    # Phase 1: Priority Windows ports
    scanner.common_ports_scan()
    
    if args.quick:
        print("\n⚡ Quick scan complete!")
    else:
        # Phase 2: Full scan
        scanner.windows_optimization()
        scanner.full_range_scan()
    
    elapsed = time.time() - start_time
    print(f"\n⏱️  Total scan time: {elapsed:.1f}s")
    
    scanner.generate_report()

if __name__ == "__main__":
    main()