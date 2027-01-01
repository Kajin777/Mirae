"""Private, content-addressed cache for Blender-converted donor models.

Only derivative files produced from a user's local donor source are stored,
under work/import_cache. Nothing from this cache is distributed with the app.
Source contents, converter version, Blender executable and reported external
image/library dependencies must all still match before a cached GLB is used.
"""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

_VERSION = 1
_MAX_ITEM = 256 * 1024 * 1024
_MAX_CACHE = 768 * 1024 * 1024
_MAX_COUNT = 24


def _sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for buf in iter(lambda: f.read(1024 * 1024), b''):
            h.update(buf)
    return h.hexdigest()


def _fingerprint(path):
    """A missing dependency stays invalidatable when it later appears."""
    try:
        p = Path(path)
        stat = p.stat()
        if not p.is_file():
            return {'missing': True}
        return {'size': stat.st_size, 'mtime_ns': stat.st_mtime_ns}
    except (OSError, ValueError):
        return {'missing': True}


def _entry(source, blender, script, cache_dir):
    source = Path(source).resolve()
    blender = Path(blender).resolve()
    # Hash the original FBX/BLEND/etc. A timestamp alone misses replaced files.
    source_hash = _sha(source)
    script_hash = hashlib.sha256(script.encode('utf-8')).hexdigest()
    blender_stat = _fingerprint(blender)
    key = hashlib.sha256(json.dumps({
        'version': _VERSION, 'source': str(source), 'data': source_hash,
        'converter': script_hash, 'blender': str(blender),
        'blender_stat': blender_stat,
    }, sort_keys=True).encode('utf-8')).hexdigest()
    root = Path(cache_dir)
    return root / (key + '.glb'), root / (key + '.json')


def get_cached(source, blender, script, cache_dir):
    """Return a verified cached GLB or None (never trust missing/stale data)."""
    try:
        glb, manifest = _entry(source, blender, script, cache_dir)
        if not glb.is_file() or not manifest.is_file():
            return None
        meta = json.loads(manifest.read_text('utf-8'))
        if meta.get('version') != _VERSION or meta.get('sha256') != _sha(glb):
            return None
        deps = meta.get('dependencies')
        if not isinstance(deps, dict) or any(
            not isinstance(path, str) or _fingerprint(path) != expected
            for path, expected in deps.items()
        ):
            return None
        os.utime(manifest, None)
        return glb
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        # An inaccessible/corrupt cache must not stop the normal Blender path.
        return None


def _prune(cache_dir):
    """Best-effort bounded cache. Failures cannot affect source imports."""
    try:
        metas = sorted(Path(cache_dir).glob('*.json'),
                       key=lambda p: p.stat().st_mtime_ns, reverse=True)
        used = 0
        for i, m in enumerate(metas):
            g = m.with_suffix('.glb')
            size = g.stat().st_size if g.is_file() else 0
            if i < _MAX_COUNT and used + size <= _MAX_CACHE:
                used += size
                continue
            for p in (m, g):
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
    except OSError:
        pass


def store_cached(source, blender, script, glb_source, dependencies, cache_dir):
    """Atomically save a validated Blender output. Best effort, no source edits."""
    pending = []
    try:
        source_glb = Path(glb_source)
        if source_glb.stat().st_size > _MAX_ITEM:
            return
        glb, manifest = _entry(source, blender, script, cache_dir)
        glb.parent.mkdir(parents=True, exist_ok=True)
        deps = {
            str(Path(p).resolve()): _fingerprint(p)
            for p in dependencies if isinstance(p, str) and p
        }
        # Make the GLB visible before its manifest. Readers verify the hash;
        # two simultaneous imports cannot serve a half-written cached file.
        with tempfile.NamedTemporaryFile(dir=glb.parent,suffix='.glb',delete=False) as f:
            pending.append(Path(f.name))
            with source_glb.open('rb') as src:
                shutil.copyfileobj(src, f, 1024 * 1024)
        digest = _sha(pending[-1])
        os.replace(pending.pop(), glb)
        meta = {'version': _VERSION, 'sha256': digest, 'dependencies': deps}
        with tempfile.NamedTemporaryFile(dir=glb.parent,suffix='.json',mode='w',
                                         encoding='utf-8',delete=False) as f:
            pending.append(Path(f.name))
            json.dump(meta, f, sort_keys=True)
        os.replace(pending.pop(), manifest)
        _prune(glb.parent)
    except (OSError, ValueError, TypeError):
        pass
    finally:
        for p in pending:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass
