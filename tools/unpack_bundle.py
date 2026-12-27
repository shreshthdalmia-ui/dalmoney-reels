#!/usr/bin/env python3
# Dalmoney video engine: unpack the engine bundle from the exported engine doc.
# Usage: python3 unpack_bundle.py engine_doc.md engine.tar.gz
import sys, re, base64, hashlib
src, out = sys.argv[1], sys.argv[2]
txt = open(src, encoding='utf-8').read().replace('\\', '')
m = re.search(r'ENGINE-BUNDLE (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)', txt)
lines = sorted((int(a), b) for a, b in re.findall(r'E(\d{5}):([A-Za-z0-9+/=]+)', txt))
assert [n for n, _ in lines] == list(range(len(lines))), 'missing or repeated lines'
data = base64.b64decode(''.join(b for _, b in lines))
assert hashlib.sha256(data).hexdigest() == m.group(2) and len(data) == int(m.group(3)), 'checksum mismatch'
open(out, 'wb').write(data); print('bundle ok', m.group(1), len(data))
