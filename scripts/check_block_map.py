#!/usr/bin/env python3
"""Read-only validation of the AOSP-style OTA block map. Does not verify payload signature."""
import sys
from pathlib import Path
SIZE=715307362
lines=Path(sys.argv[1]).read_text().splitlines()
assert len(lines)>=3,'Incomplete map'
device=lines[0].strip();size,bs=map(int,lines[1].split()); count=int(lines[2]); rr=[tuple(map(int,l.split())) for l in lines[3:] if l.strip()]
assert device.startswith('/dev/block/'),'Unexpected block device'
assert size==SIZE and bs==4096,'Unexpected size/block size'
assert count==len(rr) and count>0,'Range count mismatch'
assert all(0<=a<b for a,b in rr),'Invalid ranges'
ordered=sorted(rr)
assert all(b<=c for (a,b),(c,d) in zip(ordered,ordered[1:])),'Overlapping ranges'
blocks=sum(b-a for a,b in rr)
assert blocks==(size+bs-1)//bs,'Mapped block count mismatch'
print(f'OK: {device}; {size} bytes; {bs} bytes/block; {count} ranges; {blocks} blocks')