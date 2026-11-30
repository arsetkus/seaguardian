"""Fetch the pinned Windows QEMU package in bounded, verified ranges."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from pathlib import Path
import urllib.request

URL = 'https://qemu.weilnetz.de/w64/2026/qemu-w64-setup-20260422.exe'
SIZE = 185604552
CHUNK = 4 * 1024 * 1024
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.tools' / 'downloads'


def fetch(index):
    begin = index * CHUNK
    end = min(SIZE - 1, begin + CHUNK - 1)
    path = DEST / f'qemu-part-{index:03}'
    if path.exists() and path.stat().st_size == end - begin + 1:
        return path
    request = urllib.request.Request(URL, headers={'Range': f'bytes={begin}-{end}'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                if response.status != 206 or response.headers.get('Content-Range') != f'bytes {begin}-{end}/{SIZE}':
                    raise RuntimeError('Unexpected range response')
                data = response.read(CHUNK + 1)
            if len(data) != end - begin + 1:
                raise RuntimeError('Incomplete download range')
            path.write_bytes(data)
            return path
        except Exception:
            if attempt == 2:
                raise


if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
    count = (SIZE + CHUNK - 1) // CHUNK
    with ThreadPoolExecutor(max_workers=6) as executor:
        for done, future in enumerate(as_completed([executor.submit(fetch, i) for i in range(count)]), 1):
            future.result()
            if done % 8 == 0 or done == count:
                print(f'QEMU download: {done}/{count} ranges', flush=True)
    output = DEST / 'qemu-verified.exe'
    digest = hashlib.sha512()
    with output.open('wb') as stream:
        for i in range(count):
            data = (DEST / f'qemu-part-{i:03}').read_bytes()
            stream.write(data)
            digest.update(data)
    with urllib.request.urlopen(URL.replace('.exe', '.sha512'), timeout=30) as response:
        expected = response.read().decode().split()[0]
    if digest.hexdigest().lower() != expected.lower():
        raise RuntimeError('QEMU SHA512 mismatch')
    (DEST / 'qemu-verified.sha512').write_text(digest.hexdigest())
    print('Verified QEMU installer SHA512:', digest.hexdigest(), flush=True)
