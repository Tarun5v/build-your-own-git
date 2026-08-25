"""
Utility functions for YourGit.

Handles SHA-1 hashing, object compression, and other helpers.
"""

import hashlib
import zlib
import os
from pathlib import Path


def sha1_hash(data: bytes) -> str:
    """Compute SHA-1 hash of data and return hex string."""
    return hashlib.sha1(data).hexdigest()


def compress_data(data: bytes) -> bytes:
    """Compress data using zlib (same as Git uses)."""
    return zlib.compress(data)


def decompress_data(data: bytes) -> bytes:
    """Decompress zlib-compressed data."""
    return zlib.decompress(data)


def hash_and_compress(data: bytes) -> tuple:
    """Hash data with SHA-1 and compress it. Returns (hash_hex, compressed_data)."""
    return sha1_hash(data), compress_data(data)


def get_object_path(objects_dir: str, sha: str) -> Path:
    """Get the file path for an object given its SHA hash.
    
    Objects are stored in two-character directories: ab/cdef123...
    """
    return Path(objects_dir) / sha[:2] / sha[2:]


def read_file(path: str) -> bytes:
    """Read a file and return its bytes."""
    with open(path, 'rb') as f:
        return f.read()


def write_file(path: str, data: bytes) -> None:
    """Write bytes to a file, creating directories if needed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


def format_time(timestamp: int) -> str:
    """Format a unix timestamp into a readable string."""
    import datetime
    return datetime.datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S %z')
