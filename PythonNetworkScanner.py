#!/usr/bin/env python3
# Network Discovery Scanner by Aniket Misra
# Optimized for Windows/SMB environments
#Usage: python3 network_scanner.py -i eth0 -r <TARGET SUB-NET IP RANGE> 
#Example: python3 network_scanner.py -i eth0 -r 192.168.1.0/24

from scapy.all import *
import sys
import threading
import time
import requests
from concurrent.futures import ThreadPoolExecutor
import argparse

class NetworkScanner:
    def __init__(self, interface="eth0"):
        self.interface = interface
        self.results = []
        self.mac_vendors = self.load_mac_vendors()
        self.lock = threading.Lock()
    
    def load_mac_vendors(self):
        """Basic MAC vendor lookup database"""
        return {
            '00:0c:29': 'VMware',
            '00:50:56': 'VMware',
            '08:00:27': 'VirtualBox',
            '52:54:00': 'QEMU',
            '00:15:5d': 'Microsoft',
            '00:03:ff': 'Microsoft',
            '00:1d:d8': 'Microsoft Hyper-V',
            'f0:1f:af': 'Dell',
            '00:1c:c0': 'Dell',
            '00:25:00': 'Dell'
        }
    
    def get_vendor(self, mac):
        """Get vendor from MAC address"""
        mac_prefix = mac[:8].upper()
        return self.mac_vendors.get(mac_prefix, 'Unknown')
    
    def arp_scan(self, ip_range):
        """Enhanced ARP scan with broadcast and vendor lookup"""
        print(f"[+] ARP Scanning {ip_range} on {self.interface}...")
        broadcast_mac = "ff:ff:ff:ff:ff:ff"
        
        # Send ARP request
        packet = Ether(dst=broadcast_mac) / ARP(pdst=ip_range)
        ans, unans = srp(packet, timeout=3, iface=self.interface, inter=0.1, verbose=0)
        
        hosts = []
        for sent, received in ans:
            mac = received.sprintf("%Ether.src%")
            ip = received.sprintf("%ARP.psrc%")
            vendor = self.get_vendor(mac)
            
            host = {
                'ip': ip,
                'mac': mac,
                'vendor': vendor,
                'type': 'ARP'
            }
            hosts.append(host)
            print(f"🟢 LIVE: {ip} ({mac}) - {vendor}")
        
        return hosts
    
    def quick_port_scan(self, ip, ports=[80, 443, 445, 135, 139, 3306, 8080, 22, 3389]):
        """Quick TCP SYN scan for common Windows services"""
        open_ports = []
        for port in ports:
            try:
                pkt = IP(dst=ip)/TCP(dport=port, flags="S")
                response = sr1(pkt, timeout=1, verbose=0)
                if response and response.haslayer(TCP) and response[TCP].flags == 0x12:
                    sr(IP(dst=ip)/TCP(dport=port, flags="R"), timeout=1, verbose=0)
                    open_ports.append(port)
            except:
                continue
        return open_ports
    
    def smb_check(self, ip):
        """Quick SMB version check for Windows targets"""
        try:
            response = requests.get(f"http://{ip}", timeout=2)
            server_header = response.headers.get('Server', '')
            if 'IIS' in server_header or 'Microsoft' in server_header:
                return 'Windows/IIS'
        except:
            pass
        
        # SMB port check
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, 445))
            sock.close()
            if result == 0:
                return 'SMB/Windows'
        except:
            pass
        return 'Unknown'
    
    def enhanced_scan(self, hosts):
        """Enhanced scanning with ports and SMB detection"""
        def scan_host(host):
            ip = host['ip']
            print(f"[*] Enhanced scan: {ip}")
            
            # Quick port scan
            open_ports = self.quick_port_scan(ip)
            
            # SMB/Windows check
            os_type = self.smb_check(ip)
            
            with self.lock:
                host['ports'] = open_ports
                host['os'] = os_type
                self.results.append(host)
                
                port_str = ", ".join(map(str, open_ports)) if open_ports else "none"
                print(f"📊 {ip}: {host['vendor']} | Ports: {port_str} | OS: {os_type}")
        
        with ThreadPoolExecutor(max_workers=20) as executor:
            executor.map(scan_host, hosts)
    
    def run(self, ip_range):
        """Main scanning function"""
        print("="*70)
        print("🌐 Network Discovery Scanner by Aniket Misra")
        print("🎯 Optimized for Windows/SMB (10.49.142.46 style targets)")
        print(f"🌍 Interface: {self.interface}")
        print(f"📡 Scanning: {ip_range}")
        print("="*70)
        
        start_time = time.time()
        
        # Phase 1: ARP Discovery
        live_hosts = self.arp_scan(ip_range)
        
        if not live_hosts:
            print("❌ No live hosts found!")
            return
        
        print(f"\n[+] Found {len(live_hosts)} live hosts. Enhanced scanning...")
        
        # Phase 2: Port scanning and OS detection
        self.enhanced_scan(live_hosts)
        
        elapsed = time.time() - start_time
        
        # Results summary
        print("\n" + "="*70)
        print("📋 FINAL RESULTS")
        print("="*70)
        print(f"⏱️  Scan time: {elapsed:.2f}s")
        print(f"🖥️  Live hosts: {len(self.results)}")
        
        windows_hosts = [h for h in self.results if 'Windows' in h['os'] or 'SMB' in h['os']]
        print(f"🪟 Windows/SMB targets: {len(windows_hosts)}")
        
        print("\n🎯 PRIORITY TARGETS (like your 10.49.142.46):")
        for host in sorted(self.results, key=lambda x: len(x['ports']), reverse=True):
            ports = ", ".join(map(str, host['ports'])) if host['ports'] else "none"
            marker = "🔥" if any(p in host['ports'] for p in [80,443,445,135]) else "➡️"
            print(f"  {marker} {host['ip']} | {host['mac']} | {host['vendor']} | {ports}")
        
        # Save results
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        with open(f"scan_results_{timestamp}.txt", "w") as f:
            f.write("Network Scan Results by Aniket Misra\n")
            f.write(f"Target Range: {ip_range}\n")
            f.write(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            for host in self.results:
                f.write(f"{host['ip']} | {host['mac']} | {host['vendor']} | {host['os']} | {host['ports']}\n")

def main():
    parser = argparse.ArgumentParser(description='Network Scanner by Aniket Misra')
    parser.add_argument('ip_range', help='IP range to scan (10.49.142.0/24)')
    parser.add_argument('-i', '--interface', default='eth0', help='Network interface')
    
    args = parser.parse_args()
    
    try:
        scanner = NetworkScanner(args.interface)
        scanner.run(args.ip_range)
    except KeyboardInterrupt:
        print("\n[!] Scan interrupted by user")
    except Exception as e:
        print(f"[-] Error: {e}")

if __name__ == "__main__":
    main()