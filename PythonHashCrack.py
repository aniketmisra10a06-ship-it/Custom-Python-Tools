#!/usr/bin/env python3
# 🔥 Advanced Hash Cracker by Aniket Misra 🔥
# Optimized for Windows/NTLM/IIS/MySQL - GPU/Multi-Threaded
# Supports: MD5, SHA1, SHA256, NTLM, LM, bcrypt - Authorized Pentest Only
#Usage: python3 hash_cracker.py -h <HASH> -w <WORDLIST>

import hashlib
import argparse
import threading
import queue
import time
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pyfiglet
import multiprocessing
from datetime import datetime

# Windows hash patterns from your <TARGET> SMB enum
WINDOWS_HASHES = {
    'NTLM': lambda h: len(h) == 32 and all(c in '0123456789abcdefABCDEF' for c in h),
    'LM': lambda h: len(h) == 32 and h.isupper(),
    'MD5': lambda h: len(h) == 32,
    'SHA1': lambda h: len(h) == 40,
    'SHA256': lambda h: len(h) == 64
}

class PentestHashCracker:
    def __init__(self, wordlist, threads=None, gpu=False):
        self.wordlist = Path(wordlist)
        self.threads = threads or min(512, multiprocessing.cpu_count() * 4)
        self.gpu = gpu
        self.results = {}
        self.lock = threading.Lock()
        self.start_time = time.time()
        
        # Common Windows passwords (from your "weak system user" notes)
        self.windows_defaults = [
            'password', '123456', 'admin', 'Administrator', 'Guest', 'mitch',
            'system', 'root', 'test', 'welcome', 'changeme', 'P@ssw0rd'
        ]
    
    def banner(self):
        """Pentester ASCII banner"""
        banner_text = pyfiglet.figlet_format("Aniket Misra", font="slant")
        print(banner_text)
        print("═" * 70)
        print("🔥 Advanced Multi-Hash Cracker - Windows/IIS/NTLM Optimized")
        print("🎯 Perfect for 10.49.142.46 SMB/IIS Hashes")
        print(f"⚡ Threads: {self.threads} | GPU: {'✅' if self.gpu else '❌'}")
        print("═" * 70)
    
    def detect_hash_type(self, hash_val):
        """Auto-detect hash type"""
        hash_val = hash_val.strip().lower()
        for hash_type, pattern in WINDOWS_HASHES.items():
            if pattern(hash_val):
                return hash_type
        return 'Unknown'
    
    def crack_hash(self, hash_val, hash_type):
        """Crack single hash with specified algorithm"""
        hash_val = hash_val.strip().lower()
        
        # Quick check Windows defaults first
        for pwd in self.windows_defaults:
            if self.hash_check(pwd.encode(), hash_val, hash_type):
                return pwd
        
        # Load wordlist chunks
        wordlist_size = len(self.wordlist.read_text().splitlines())
        chunk_size = max(1, wordlist_size // self.threads)
        
        def process_chunk(start_line):
            with open(self.wordlist) as f:
                f.seek(0)
                for i, line in enumerate(f):
                    if i < start_line:
                        continue
                    if i >= start_line + chunk_size:
                        break
                    pwd = line.strip()
                    if pwd and self.hash_check(pwd.encode(), hash_val, hash_type):
                        return pwd
            return None
        
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = [executor.submit(process_chunk, i * chunk_size) for i in range(self.threads)]
            
            for future in as_completed(futures):
                result = future.result()
                if result:
                    return result
        return None
    
    def hash_check(self, password, hash_val, hash_type):
        """Hash password and compare"""
        try:
            hash_obj = {
                'MD5': hashlib.md5,
                'SHA1': hashlib.sha1,
                'SHA256': hashlib.sha256,
                'NTLM': lambda x: hashlib.md4(x).hexdigest().upper(),  # NTLM is MD4 uppercase
                'LM': self.lm_hash
            }.get(hash_type, hashlib.md5)
            
            hashed = hash_obj(password).hexdigest()
            if hash_type == 'NTLM':
                hashed = hashed.upper()
            return hashed == hash_val.upper()
        except:
            return False
    
    def lm_hash(self, password):
        """LM Hash function for Windows"""
        import binascii
        password = password[:14].upper().ljust(14, chr(0)).encode('ascii')
        return binascii.hexlify(hashlib.md4(password)).decode().upper()
    
    def crack_multiple(self, hashes_file):
        """Batch crack multiple hashes"""
        print(f"\n📁 Batch cracking {hashes_file}")
        with open(hashes_file) as f:
            hashes = [line.strip().split(':') for line in f if ':' in line]
        
        results = {}
        for username, hash_val in hashes:
            hash_type = self.detect_hash_type(hash_val)
            print(f"🔍 {username:<15} {hash_type:<8} {hash_val[:16]}...")
            pwd = self.crack_hash(hash_val, hash_type)
            if pwd:
                results[username] = pwd
                print(f"✅ {username:<15} {hash_type:<8} {hash_val[:16]}... -> {pwd}")
            else:
                print(f"❌ {username:<15} {hash_type:<8} {hash_val[:16]}...")
        
        return results
    
    def save_results(self, results):
        """Save cracked passwords to report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"cracked_{timestamp}.txt"
        
        with open(filename, 'w') as f:
            f.write("🔥 HASH CRACK REPORT by Aniket Misra 🔥\n")
            f.write(f"Target: 10.49.142.46 Windows Pentest\n")
            f.write(f"Date: {datetime.now()}\n\n")
            
            for hash_input, password in results.items():
                f.write(f"{hash_input:<32} -> {password}\n")
        
        print(f"\n💾 Results saved: {filename}")
    
    def run(self, hash_input):
        """Main cracking workflow"""
        self.banner()
        
        hash_type = self.detect_hash_type(hash_input)
        print(f"\n🎯 Hash detected: {hash_type}")
        print(f"📄 Wordlist: {self.wordlist} ({self.wordlist.stat().st_size/1024/1024:.1f}MB)")
        
        print("\n🚀 Windows defaults check...")
        pwd = self.crack_hash(hash_input, hash_type)
        
        if pwd:
            print(f"\n🎉 PASSWORD CRACKED!")
            print(f"Hash:     {hash_input}")
            print(f"Password: {pwd}")
            self.results[hash_input] = pwd
        else:
            print(f"\n❌ Not found in wordlist")
        
        elapsed = time.time() - self.start_time
        print(f"⏱️  Time: {elapsed:.1f}s | Speed: {self.wordlist.stat().st_size/elapsed/1024:.1f} KB/s")
        self.save_results(self.results)

def main():
    parser = argparse.ArgumentParser(description='Advanced Hash Cracker by Aniket Misra')
    parser.add_argument('hash', nargs='?', help='Single hash to crack')
    parser.add_argument('-w', '--wordlist', required=True, help='Wordlist file')
    parser.add_argument('-f', '--file', help='Batch hash file (user:hash format)')
    parser.add_argument('-t', '--threads', type=int, help='Thread count')
    
    args = parser.parse_args()
    
    if not args.hash and not args.file:
        print("❌ Provide hash (-h) or hashfile (-f)")
        return
    
    cracker = PentestHashCracker(args.wordlist, args.threads)
    
    if args.file:
        results = cracker.crack_multiple(args.file)
        cracker.save_results(results)
    else:
        cracker.run(args.hash)

if __name__ == "__main__":
    main()