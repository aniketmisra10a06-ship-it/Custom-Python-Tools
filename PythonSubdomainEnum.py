#!/usr/bin/env python3
# Subdomain Enumerator by Aniket Misra
# Enhanced version with multithreading, HTTPS support, and detailed reporting
#Usage: python3 subdomain_enum.py example.com

import requests
import sys
import threading
import queue
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

class SubdomainEnumerator:
    def __init__(self, domain, subdomains_file, threads=50, timeout=5):
        self.domain = domain
        self.subdomains_file = subdomains_file
        self.threads = threads
        self.timeout = timeout
        self.valid_subdomains = []
        self.lock = threading.Lock()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def load_subdomains(self):
        """Load subdomains from file"""
        try:
            with open(self.subdomains_file, 'r') as f:
                return [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"[-] Error: {self.subdomains_file} not found!")
            sys.exit(1)
    
    def check_subdomain(self, sub):
        """Check if subdomain is valid (both HTTP and HTTPS)"""
        protocols = ['http', 'https']
        subdomain_info = None
        
        for protocol in protocols:
            url = f"{protocol}://{sub}.{self.domain}"
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True, verify=False)
                if response.status_code == 200:
                    subdomain_info = {
                        'subdomain': f"{sub}.{self.domain}",
                        'url': url,
                        'status_code': response.status_code,
                        'title': self.extract_title(response.text),
                        'server': response.headers.get('Server', 'Unknown'),
                        'content_length': len(response.content)
                    }
                    return subdomain_info
                elif response.status_code in [301, 302, 307, 308]:
                    # Redirects are also valid
                    subdomain_info = {
                        'subdomain': f"{sub}.{self.domain}",
                        'url': url,
                        'status_code': response.status_code,
                        'title': 'Redirect',
                        'server': response.headers.get('Server', 'Unknown'),
                        'content_length': 0
                    }
                    return subdomain_info
            except:
                continue
        
        return None
    
    def extract_title(self, html):
        """Extract page title"""
        if not html:
            return 'No Title'
        start = html.find('<title')
        if start == -1:
            return 'No Title'
        start = html.find('>', start) + 1
        end = html.find('</title>', start)
        if end == -1:
            return 'No Title'
        title = html[start:end].strip()
        return title[:50] + '...' if len(title) > 50 else title
    
    def worker(self, subdomains_queue):
        """Worker thread function"""
        while True:
            try:
                sub = subdomains_queue.get(timeout=1)
            except:
                break
                
            result = self.check_subdomain(sub)
            if result:
                with self.lock:
                    self.valid_subdomains.append(result)
                    print(f"[+] VALID: {result['url']} | {result['status_code']} | {result['title'][:60]}")
            
            subdomains_queue.task_done()
    
    def run(self):
        """Main enumeration function"""
        print(f"🔍 Subdomain Enumerator by Aniket Misra")
        print(f"🎯 Target: {self.domain}")
        print(f"📁 Wordlist: {self.subdomains_file}")
        print(f"⚡ Threads: {self.threads}")
        print("-" * 80)
        
        subdomains = self.load_subdomains()
        total = len(subdomains)
        print(f"📊 Total subdomains to test: {total}")
        
        subdomains_queue = queue.Queue()
        for sub in subdomains:
            subdomains_queue.put(sub)
        
        start_time = time.time()
        
        # Use ThreadPoolExecutor for better performance
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = [executor.submit(self.worker, subdomains_queue) for _ in range(self.threads)]
        
        elapsed = time.time() - start_time
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"valid_subdomains_{self.domain}_{timestamp}.txt"
        
        with open(output_file, 'w') as f:
            f.write(f"Subdomain Enumeration Results by Aniket Misra\n")
            f.write(f"Target: {self.domain}\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Valid: {len(self.valid_subdomains)}\n")
            f.write("="*80 + "\n\n")
            
            for result in sorted(self.valid_subdomains, key=lambda x: x['status_code']):
                f.write(f"{result['url']} | {result['status_code']} | {result['server']} | {result['title']}\n")
        
        print("\n" + "="*80)
        print(f"✅ Scan completed in {elapsed:.2f}s")
        print(f"📈 Found {len(self.valid_subdomains)} valid subdomains")
        print(f"💾 Results saved to: {output_file}")
        print("\nTop findings:")
        for result in self.valid_subdomains[:5]:  # Show top 5
            print(f"   {result['url']} ({result['status_code']})")

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 subdomain_enum.py <domain.com>")
        print("Example: python3 subdomain_enum.py example.com")
        sys.exit(1)
    
    domain = sys.argv[1].strip()
    if not domain:
        print("[-] Domain cannot be empty!")
        sys.exit(1)
    
    enumerator = SubdomainEnumerator(domain, "subdomains.txt", threads=50, timeout=5)
    enumerator.run()

if __name__ == "__main__":
    main()