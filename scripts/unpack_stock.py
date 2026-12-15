#!/usr/bin/env python3
"""Reconstructed version of the original zipfile/Brotli/transfer-list workflow.
Offline analysis only. Never flash the resulting raw images using this script.
Supports full block OTAs with new/zero/erase commands only.
"""
import argparse
import tempfile
import zipfile
from pathlib import Path
import brotli
from download_stock import check
BLOCK = 4096
SIZES = {'system': 1572864000, 'vendor': 157286400, 'boot': 6719488}

def ranges(token):
    nums = [int(x) for x in token.split(',')]
    if nums[0] != len(nums)-1 or nums[0] % 2:
        raise ValueError('Invalid range list')
    for a,b in zip(nums[1::2],nums[2::2]):
        if a < 0 or b <= a:
            raise ValueError('Invalid block extent')
        yield a,b

def unpack_partition(z, name, out):
    lines = z.read(name+'.transfer.list').decode('ascii').splitlines()
    version, total = int(lines[0]), int(lines[1])
    if version not in (1,2,3,4):
        raise ValueError(f'Unsupported transfer version {version}')
    if name+'.patch.dat' in z.namelist() and z.getinfo(name+'.patch.dat').file_size:
        raise ValueError('Not a patch-free full OTA')
    ops=[]
    for line in lines[4 if version>=2 else 2:]:
        if not line.strip(): continue
        op, token = line.split()
        if op not in ('new','zero','erase'): raise ValueError('Unsupported command: '+op)
        rr=list(ranges(token))
        if any(b*BLOCK>SIZES[name] for a,b in rr): raise ValueError('Range exceeds known image size')
        ops.append((op,rr))
    with tempfile.TemporaryFile() as raw:
        dec=brotli.Decompressor()
        with z.open(name+'.new.dat.br') as packed:
            for chunk in iter(lambda: packed.read(65536), b''):
                raw.write(dec.process(chunk))
        if not dec.is_finished(): raise ValueError('Truncated Brotli stream')
        raw.seek(0)
        with out.open('xb') as img:
            img.truncate(SIZES[name])
            for op,rr in ops:
                for a,b in rr:
                    img.seek(a*BLOCK)
                    left=(b-a)*BLOCK
                    while left:
                        n=min(left,1024*1024)
                        data=raw.read(n) if op=='new' else b'\0'*n
                        if len(data)!=n: raise ValueError('Truncated new.dat')
                        img.write(data);left-=n
            if raw.read(1): raise ValueError('Unused new.dat blocks')
    print(f'OK: {out} {out.stat().st_size} bytes (transfer header: {total} blocks)')

def main():
    p=argparse.ArgumentParser();p.add_argument('ota',type=Path);p.add_argument('--out',type=Path,default=Path('stock_images'));a=p.parse_args()
    check(a.ota); a.out.mkdir(exist_ok=True)
    with zipfile.ZipFile(a.ota) as z:
        for fn in ('META-INF/com/android/metadata','META-INF/com/google/android/updater-script'):
            if fn in z.namelist():
                data=z.read(fn); (a.out / fn.rsplit('/',1)[1]).write_bytes(data)
                if fn.endswith('/metadata'): print(data.decode(errors='replace'))
        for n in ('system','vendor'): unpack_partition(z,n,a.out/(n+'.img'))
        boot=z.read('boot.img')
        if len(boot)!=SIZES['boot']: raise ValueError('Unexpected boot.img size')
        with (a.out/'boot.img').open('xb') as f: f.write(boot)
        print(f'OK: {a.out / "boot.img"} {len(boot)} bytes')
if __name__=='__main__': main()