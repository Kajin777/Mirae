"""Read-only, verified extraction of local stock body HSL inputs from GTA VI.

Never writes to the Game folder. Uses SixNG as a *separate* GPL-3 texture
decoder; a SHA-pinned official executable is downloaded on first use, never
distributed inside Jasonifier. The output ZIPs contain game-derived data
and are cached locally only, not copied into public releases.

The supported build has known RDS5 chunk/header and full DDS fingerprints.
Unsupported builds and edited chunks without an authenticated stock backup
fail closed instead of making incorrect body patches.
"""

import ctypes
import hashlib
import json
import os
import subprocess
import tempfile
import urllib.request
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
_DECODER_VERSION = 'v0.44.0'
_DECODER_URL = ('https://github.com/holdmysocks/SixNG/releases/download/'
                'v0.44.0/SixNG-v0.44.0-windows-x64.zip')
# Compared against the official v0.44.0 Windows release asset, not a custom
# recompilation. Pin both the package and the extracted CLI executable.
_DECODER_ZIP_SHA = '51b0947c70199fa8b2236438827868786d6ff66477565c7494eb85789c9e2941'
_DECODER_EXE_SHA = '4a705ab2258b28892bcd3fe559c2bf43021840c5b2da012befe06d30c1d2fc46'
_MAX_DECODER_ZIP = 64 * 1024 * 1024
_STOCK_DDS_SIZE = 699028  # DX10 BC7, 512x1024, six mips including header.
_DEFAULT_CACHE = ROOT / 'work' / 'body_skin_cache'


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _check(condition, message):
    if not condition:
        raise RuntimeError(message)


def _required(character):
    from body_hsl import TARGETS
    _check(character in ('jason', 'lucia'), 'Unknown body-skin character')
    return [t for t in TARGETS if t['label'].startswith(character + '_')]


def _archive_ok(targets_zip, chunks_zip, specs):
    if not targets_zip.is_file() or not chunks_zip.is_file():
        return False
    try:
        with zipfile.ZipFile(targets_zip) as dz, zipfile.ZipFile(chunks_zip) as cz:
            for t in specs:
                if dz.getinfo(t['dds']).file_size != _STOCK_DDS_SIZE:
                    return False
                if _sha(dz.read(t['dds'])) != t['dds_sha']:
                    return False
                for c in t['chunks']:
                    if cz.getinfo(c['member']).file_size != c['slot']:
                        return False
                    if _sha(cz.read(c['member'])) != c['sha256']:
                        return False
        return True
    except (OSError, ValueError, RuntimeError, KeyError, EOFError,
            zipfile.BadZipFile, zlib.error):
        return False


def _stock_backup_index(game):
    backup = game / 'Jasonifier_Backup'
    manifest = backup / 'manifest.json'
    if not manifest.is_file():
        return backup, {}
    try:
        doc = json.loads(manifest.read_text('utf-8'))
        entries = doc['slices']
        if not isinstance(entries, list):
            raise ValueError('slices must be a list')
        index = {}
        for e in entries:
            key = (e['rel'], int(e['off']), int(e['length']))
            if key in index:
                raise ValueError('duplicate backup slice')
            index[key] = e
        return backup, index
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise RuntimeError(f'Cannot read the existing game stock-backup manifest: {exc}') from exc


def _read_verified_original(game, backup, entries, f, t, c):
    """Read original stock chunk, preferring a validated backup if modified."""
    f.seek(c['physical'])
    raw = f.read(c['slot'])
    _check(len(raw) == c['slot'], 'Short body texture read')
    if _sha(raw) == c['sha256']:
        return raw
    record = entries.get((t['rel'], c['physical'], c['slot']))
    if record is None:
        raise RuntimeError(
            f"{t['label']} chunk {c['index']} was changed, and its verified "
            'stock bytes were not found in Game/Jasonifier_Backup. '
            'Restore from your original game backup before injecting body tint.')
    # Backup manifests are untrusted local data. Do not follow file paths out
    # of their directory, or accept a corrupt/incorrect stock backup.
    path = (backup / record['file']).resolve()
    _check(path.is_relative_to(backup.resolve()),
           'Invalid body-backup filename in manifest')
    data = path.read_bytes()
    _check(len(data) == c['slot'] and
           _sha(data) == c['sha256'] == record['sha256'],
           f'Game body backup mismatch for {t["label"]} chunk {c["index"]}')
    return data


def _read_store_metadata(f, size):
    f.seek(0)
    head = f.read(32)
    _check(len(head) == 32 and head[:4] == b'RDS5',
           'Body texture store is not RDS5')
    start = int.from_bytes(head[24:32], 'little')
    bound = (start & 0xffffff) << 8
    _check(32 <= bound <= min(size, 64*1024*1024),
           'Unsupported body RDS5 chunk-table boundary')
    f.seek(0)
    meta = f.read(bound)
    _check(len(meta) == bound and b'ETPF' in meta[256:],
           'Missing RDS5 texture descriptor table')
    return bytearray(meta)


def _groups(specs):
    groups = {}
    for t in specs:
        groups.setdefault(t['rel'], []).append(t)
    return groups


def _store_path(game, rel, size):
    file = game / rel
    _check(file.is_file() and file.stat().st_size == size,
           f'Unsupported or missing game body texture store: {rel}')
    return file


def _verified_layout(f, size, targets):
    meta = _read_store_metadata(f, size)
    for t in targets:
        hash64 = int(Path(t['dds']).stem, 16).to_bytes(8, 'little')
        _check(hash64 in meta, f"Missing body texture hash for {t['label']}")
        for c in t['chunks']:
            hoff = 24 + c['index'] * 8
            header = meta[hoff:hoff+8]
            _check(len(header) == 8 and header[:3] == bytes.fromhex(c['header'])[:3],
                   f"Unsupported body chunk layout for {t['label']} index {c['index']}")
            next_header = meta[hoff+8:hoff+16]
            _check(len(next_header) == 8 and next_header[:3] == bytes.fromhex(c['next_header'])[:3],
                   f"Unsupported body chunk boundary for {t['label']} index {c['index']}")
    return meta


def _validate_cached_game(game, specs):
    # Stock fingerprints establish the source bytes, not the identity of the
    # currently selected game. Check layout even when decoding is unnecessary.
    for rel, targets in _groups(specs).items():
        size = targets[0]['size']
        with _store_path(game, rel, size).open('rb') as f:
            _verified_layout(f, size, targets)


def _collect_stock(game, specs):
    """Read only metadata and verified target chunks. Never open game for write."""
    backup, entries = _stock_backup_index(game)
    stores = {}
    all_stock = True
    for rel, targets in _groups(specs).items():
        expected_size = targets[0]['size']
        file = _store_path(game, rel, expected_size)
        with file.open('rb') as f:
            meta = _verified_layout(f, expected_size, targets)
            payloads = {}
            for t in targets:
                for c in t['chunks']:
                    hoff = 24 + c['index'] * 8
                    header = meta[hoff:hoff+8]
                    if header != bytes.fromhex(c['header']):
                        all_stock = False
                    original = _read_verified_original(game, backup, entries, f, t, c)
                    payloads[c['physical']] = original
                    f.seek(c['physical'])
                    if f.read(c['slot']) != original:
                        all_stock = False
                    # Reconstruct *only in memory* a metadata table describing
                    # the authenticated original chunk headers.
                    meta[hoff:hoff+8] = bytes.fromhex(c['header'])
            stores[rel] = (expected_size, bytes(meta), payloads)
    return stores, all_stock


def _set_sparse(f):
    if os.name != 'nt':
        return False
    import msvcrt
    returned = ctypes.c_ulong()
    handle = msvcrt.get_osfhandle(f.fileno())
    return bool(ctypes.windll.kernel32.DeviceIoControl(
        ctypes.c_void_p(handle), 0x900c4, None, 0, None, 0,
        ctypes.byref(returned), None))


def _make_stock_view(root, stores):
    """Build sparse ephemeral RDS5 pools with stock bytes only.

    Logical sizes match the exact game files; sparse gaps allocate no
    physical data. This handles already-tinted live archives without writing
    a single byte to them, and without copying several gigabytes of data.
    """
    for rel, (size, meta, payloads) in stores.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w+b') as f:
            _check(_set_sparse(f),
                   'The file system must support NTFS sparse files to extract '
                   'body textures from an already-modified game.')
            f.truncate(size)
            f.seek(0)
            f.write(meta)
            for off, data in payloads.items():
                f.seek(off)
                f.write(data)


def _decoder(cache_root, *, explicit=None, download=True, log=lambda m: None):
    if explicit is not None:
        path = Path(explicit).resolve()
        _check(path.is_file(), f'Missing texture decoder: {path}')
        _check(_sha(path.read_bytes()) == _DECODER_EXE_SHA,
               'The selected SixNG texture decoder does not match the validated version.')
        return path
    candidates = [
        cache_root / 'sixng-v0.44.0' / 'sixng.exe',
        ROOT / 'tools' / 'SixNG-v0.44.0' / 'sixng.exe',
    ]
    for exe in candidates:
        if exe.is_file() and _sha(exe.read_bytes()) == _DECODER_EXE_SHA:
            return exe
    _check(download, 'A verified SixNG texture decoder is required for local '
           'BCPack decoding, but downloading is disabled.')
    log('Downloading verified SixNG v0.44.0 texture decoder (one-time, ~26 MB)…')
    cache_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sixng_download_', dir=cache_root) as temp:
        temp = Path(temp)
        archive = temp / 'sixng.zip'
        request = urllib.request.Request(
            _DECODER_URL, headers={'User-Agent': 'Jasonifier-BodyTextureExtractor'})
        try:
            with urllib.request.urlopen(request, timeout=45) as response, archive.open('wb') as out:
                total = 0
                while True:
                    data = response.read(1024*1024)
                    if not data:
                        break
                    total += len(data)
                    _check(total <= _MAX_DECODER_ZIP,
                           'SixNG download unexpectedly exceeded size limit')
                    out.write(data)
        except (OSError, TimeoutError) as exc:
            raise RuntimeError('Could not download the texture decoder from its '
                               f'official release: {exc}') from exc
        _check(_sha(archive.read_bytes()) == _DECODER_ZIP_SHA,
               'Downloaded texture decoder SHA-256 differs from verified official release')
        with zipfile.ZipFile(archive) as z:
            raw = z.read('sixng.exe')
        _check(_sha(raw) == _DECODER_EXE_SHA,
               'Downloaded decoder executable SHA-256 validation failed')
        folder = cache_root / 'sixng-v0.44.0'
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / 'sixng.exe'
        new = temp / 'sixng.exe'
        new.write_bytes(raw)
        new.replace(target)
    return target


def _decode_dds(exe, game, scratch, specs, log):
    dds_dir = scratch / 'dds'
    dds_dir.mkdir(parents=True, exist_ok=True)
    work_dir = scratch / 'decoder_work'
    data = {}
    for t in specs:
        hash_str = Path(t['dds']).stem
        log(f"Reading stock body albedo {t['label']}…")
        cmd = [
            str(exe), 'ttpf', '--game', str(game), '--work', str(work_dir),
            '--hash', hash_str, '--tex', 'dds', '--quiet',
            '--out', str(dds_dir), t['rel'],
        ]
        try:
            p = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f'SixNG could not decode {t["label"]}: {exc}') from exc
        _check(p.returncode == 0,
               f'SixNG failed to decode {t["label"]}: {(p.stderr or p.stdout)[-450:]}')
        path = dds_dir / Path(t['dds']).name
        _check(path.is_file(), f'SixNG produced no DDS for {t["label"]}')
        raw = path.read_bytes()
        _check(_sha(raw) == t['dds_sha'],
               f'Extracted {t["label"]} DDS does not match the verified stock '
               'game version. The installed game may be modified/unsupported.')
        data[t['dds']] = raw
    return data


def ensure_body_assets(game, character, log=lambda m: None, *,
                       cache_root=None, decoder=None, download=True,
                       prefer_existing=True):
    """Return (stock_DDS_zip, original_chunk_zip) extracted locally from Game.

    A cached pair is reused only after checking every expected stock SHA.
    This function is read-only relative to *game*. Any changed body slices
    must be backed up as authenticated originals before reconstruction.
    """
    game = Path(game).resolve()
    specs = _required(character)
    if prefer_existing:
        legacy_t = ROOT/'body_targets.zip'
        legacy_c = ROOT/'body_chunk_capture.zip'
        if _archive_ok(legacy_t, legacy_c, specs):
            _validate_cached_game(game, specs)
            return legacy_t, legacy_c

    cache_root = Path(cache_root or _DEFAULT_CACHE).resolve()
    game_tag = _sha(str(game).casefold().encode('utf-8'))[:16]
    cache = cache_root / game_tag / character
    _check(not cache_root.is_relative_to(game) and
           not cache.resolve().is_relative_to(game) and
           not (cache_root / 'sixng-v0.44.0').resolve().is_relative_to(game),
           'Body extraction cache must be outside the Game folder')
    targets_zip = cache/'body_targets.zip'
    chunks_zip = cache/'body_chunk_capture.zip'
    if _archive_ok(targets_zip, chunks_zip, specs):
        _validate_cached_game(game, specs)
        return targets_zip, chunks_zip

    log('Locating verified original body textures in the game installation…')
    stores, all_stock = _collect_stock(game, specs)
    exe = _decoder(cache_root, explicit=decoder, download=download, log=log)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='body_extract_', dir=cache) as temp:
        temp = Path(temp)
        # If all target slices are still verified stock, SixNG can read the
        # original installation directly (read-only). Sparse temporary RDS5
        # views are necessary only for previously tinted stock recovery.
        if all_stock:
            virtual_game = game
        elif os.name == 'nt':
            virtual_game = temp/'stock_game'
            _make_stock_view(virtual_game, stores)
        else:
            raise RuntimeError('Recovering already-modified body textures requires Windows NTFS.')
        dds = _decode_dds(exe, virtual_game, temp, specs, log)
        t_zip = temp/'body_targets.zip'
        c_zip = temp/'body_chunk_capture.zip'
        with zipfile.ZipFile(t_zip, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name, raw in dds.items():
                z.writestr(name, raw)
        with zipfile.ZipFile(c_zip, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for t in specs:
                for c in t['chunks']:
                    z.writestr(c['member'], stores[t['rel']][2][c['physical']])
        _check(_archive_ok(t_zip, c_zip, specs),
               'Locally reconstructed body inputs failed post-extraction checks')
        t_zip.replace(targets_zip)
        c_zip.replace(chunks_zip)
    log(f'Body albedos extracted and verified for {character.title()} (local cache).')
    return targets_zip, chunks_zip
