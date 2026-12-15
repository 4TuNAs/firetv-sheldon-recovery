#!/usr/bin/env python3
"""Download the exact historical stock OTA and verify size and MD5.
Reconstructed helper, not the original terminal command.
"""
import hashlib
from pathlib import Path
from urllib.request import urlopen
import sys
URL = 'https://d1s31zyz7dcc2d.cloudfront.net/2026/11/17/b10f32b3-a3b5-4b4e-8b78-1495d7f2ff8b/update-kindle-sheldon-PS7718_user_5828_0036609377412.bin'
SIZE = 715307362
MD5 = '3552309b55c6532ee42b1e527d7b9986'

def check(path):
    h = hashlib.md5()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    if path.stat().st_size != SIZE or h.hexdigest() != MD5:
        raise ValueError(f'Unexpected file: {path.stat().st_size} bytes, MD5 {h.hexdigest()}')
    print(f'OK: {path} — {SIZE} bytes, MD5 {MD5}')

if __name__ == '__main__':
    dest = Path(sys.argv[1] if len(sys.argv)>1 else 'sheldon-stock.bin')
    if dest.exists():
        check(dest)
    else:
        part = dest.with_name(dest.name + '.part')
        with urlopen(URL, timeout=60) as response, part.open('wb') as out:
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
        check(part)
        part.replace(dest)