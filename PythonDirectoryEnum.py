#!/usr/bin/env python3
# Directory/File Enumerator by Aniket Misra
# Production-ready with multithreading, recursion, and web server optimization
#Usage: python3 dir_enum.py http://<TARGET>

import requests
import sys
import threading
import queue
import time
import argparse
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse
from datetime import datetime

class DirectoryEnumerator:
    def __init__(self, target, wordlist_file, threads=100, timeout=6, extensions=None):
        self.target = target.rstrip('/')
        self.parsed_target = urlparse(self.target)
        self.wordlist_file = wordlist_file
        self.threads = threads
        self.timeout = timeout
        self.extensions = extensions or ['.html', '.php', '.asp', '.aspx', '.jsp', '.bak', '']
        self.results = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.lock = threading.Lock()
        
    def load_wordlist(self):
        """Load wordlist from file"""
        try:
            with open(self.wordlist_file, 'r') as f:
                return [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"[-] Error: {self.wordlist_file} not found!")
            sys.exit(1)
    
    def is_interesting(self, status_code, content_length, response_text):
        """Determine if response is interesting for enumeration"""
        interesting_codes = [200, 301, 302, 307, 308, 403, 401]
        
        # Large files/content might be interesting
        if content_length > 10000:
            return True
            
        # Forbidden might indicate protected directories
        if status_code == 403:
            return True
            
        # Unauthorized might indicate login pages
        if status_code == 401:
            return True
            
        # Check for directory listings, backups, config files
        interesting_keywords = ['index of', '.bak', '.old', 'config', 'backup', 'db.', 'sql', 'admin']
        if any(keyword in response_text.lower() for keyword in interesting_keywords):
            return True
            
        return status_code in interesting_codes
    
    def check_path(self, path):
        """Check a single path with all extensions"""
        results = []
        
        for ext in self.extensions:
            test_path = f"{path}{ext}" if ext else path
            url = urljoin(self.target, test_path.lstrip('/'))
            
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True, verify=False)
                status = response.status_code
                content_len = len(response.content)
                
                if self.is_interesting(status, content_len, response.text):
                    result = {
                        'url': url,
                        'status': status,
                        'length': content_len,
                        'server': response.headers.get('Server', 'Unknown'),
                        'title': self.extract_title(response.text),
                        'path': test_path
                    }
                    
                    with self.lock:
                        self.results.append(result)
                        priority = "🔴 HIGH" if status == 200 and content_len > 0 else "🟡"
                        print(f"{priority} [{status}] {content_len}B {url}")
                    
                    # Recursive discovery for interesting directories
                    if status in [200, 301, 302] and '/' in test_path and content_len < 50000:
                        self.discover_common_dirs(url)
            
            except requests.exceptions.RequestException:
                continue
        
        return results
    
    def discover_common_dirs(self, base_url):
        """Quick check for common admin/upload directories"""
        common_dirs = ['admin/', 'administrator/', 'upload/', 'uploads/', 'backup/', 'config/', 'db/']
        for dir_path in common_dirs:
            url = urljoin(base_url, dir_path)
            try:
                response = self.session.head(url, timeout=self.timeout, verify=False)
                if response.status_code in [200, 301, 302]:
                    result = {
                        'url': url,
                        'status': response.status_code,
                        'length': len(response.content),
                        'server': response.headers.get('Server', 'Unknown'),
                        'title': 'Auto-discovered',
                        'path': dir_path
                    }
                    with self.lock:
                        self.results.append(result)
                        print(f"🔍 AUTO [ {response.status_code} ] {url}")
            except:
                continue
    
    def extract_title(self, html):
        """Extract page title"""
        if len(html) < 100:
            return 'No Title'
        start = html.find('<title')
        if start == -1:
            return 'No Title'
        start = html.find('>', start) + 1
        end = html.find('</title>', start)
        if end == -1:
            return 'No Title'
        title = html[start:end].strip()
        return title[:60] + '...' if len(title) > 60 else title
    
    def worker(self, paths_queue):
        """Worker thread"""
        while True:
            try:
                path = paths_queue.get(timeout=1)
            except:
                break
            self.check_path(path)
            paths_queue.task_done()
    
    def save_results(self):
        """Save results to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"dirs_{self.parsed_target.netloc}_{timestamp}.txt"
        
        with open(output_file, 'w') as f:
            f.write(f"Directory Enumeration Results by Aniket Misra\n")
            f.write(f"Target: {self.target}\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Findings: {len(self.results)}\n")
            f.write("="*100 + "\n\n")
            
            # Sort by status code and size
            for result in sorted(self.results, key=lambda x: (-x['status'], -x['length'])):
                f.write(f"[{result['status']}] {result['length']:>8,}B | {result['server']:<20} | {result['url']}\n")
                f.write(f"    Title: {result['title']}\n\n")
        
        return output_file
    
    def run(self):
        """Main execution"""
        print(f"🔍 Directory Enumerator by Aniket Misra")
        print(f"🎯 Target: {self.target}")
        print(f"📁 Wordlist: {self.wordlist_file}")
        print(f"⚡ Threads: {self.threads} | Extensions: {self.extensions}")
        print("-" * 100)
        
        paths = self.load_wordlist()
        print(f"📊 Total paths to test: {len(paths):,}")
        
        paths_queue = queue.Queue()
        for path in paths:
            paths_queue.put(path)
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = [executor.submit(self.worker, paths_queue) for _ in range(self.threads)]
        
        elapsed = time.time() - start_time
        output_file = self.save_results()
        
        print("\n" + "="*100)
        print(f"✅ Scan completed in {elapsed:.2f}s")
        print(f"📈 Found {len(self.results)} interesting paths")
        print(f"💾 Results saved: {output_file}")
        
        # Summary by status code
        status_summary = {}
        for result in self.results:
            status_summary[result['status']] = status_summary.get(result['status'], 0) + 1
        
        print("\nStatus Code Summary:")
        for code in sorted(status_summary):
            print(f"  {code}: {status_summary[code]}")

def main():
    parser = argparse.ArgumentParser(description='Directory Enumerator by Aniket Misra')
    parser.add_argument('target', help='Target URL (http://example.com)')
    parser.add_argument('-w', '--wordlist', default='wordlist.txt', help='Wordlist file')
    parser.add_argument('-t', '--threads', type=int, default=100, help='Number of threads')
    parser.add_argument('-e', '--extensions', nargs='*', default=['.html','.php','.asp','.aspx','.jsp','.bak',''],
                       help='File extensions to test')
    
    args = parser.parse_args()
    
    enumerator = DirectoryEnumerator(args.target, args.wordlist, args.threads, extensions=args.extensions)
    enumerator.run()

if __name__ == "__main__":
    main()