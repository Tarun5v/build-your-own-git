"""
Staging area (index) management.

The index tracks which files are staged for the next commit.
It sits between your working directory and the repository.
"""

import os
from pathlib import Path
from typing import List, Tuple, Optional
from .utils import sha1_hash, compress_data, write_file, read_file
from .objects import Blob


class IndexEntry:
    """A single entry in the staging area."""
    
    def __init__(self, path: str, sha: str, size: int):
        self.path = path
        self.sha = sha
        self.size = size
    
    def serialize(self) -> bytes:
        """Serialize for index file."""
        return f"{self.sha} {self.size} {self.path}\n".encode()
    
    @classmethod
    def deserialize(cls, line: str) -> 'IndexEntry':
        """Deserialize from index file line."""
        parts = line.strip().split(' ', 2)
        return cls(path=parts[2], sha=parts[0], size=int(parts[1]))


class Index:
    """Manages the staging area.
    
    The index file format is simple:
    Each line: <sha> <size> <filepath>
    
    When you 'add' a file, we:
    1. Read the file content
    2. Create a blob object
    3. Add it to the index
    """
    
    def __init__(self, git_dir: str):
        self.index_path = Path(git_dir) / "index"
        self.entries: List[IndexEntry] = []
        self.load()
    
    def load(self) -> None:
        """Load index from file."""
        if not self.index_path.exists():
            return
        
        content = read_file(str(self.index_path)).decode()
        if not content.strip():
            return
        
        for line in content.split('\n'):
            if line.strip():
                self.entries.append(IndexEntry.deserialize(line))
    
    def save(self) -> None:
        """Save index to file."""
        content = b''
        for entry in self.entries:
            content += entry.serialize()
        write_file(str(self.index_path), content)
    
    def add(self, file_path: str, sha: str, size: int) -> None:
        """Add or update a file in the staging area."""
        # Remove existing entry for this path (if any)
        self.entries = [e for e in self.entries if e.path != file_path]
        # Add new entry
        self.entries.append(IndexEntry(path=file_path, sha=sha, size=size))
        self.save()
    
    def remove(self, file_path: str) -> None:
        """Remove a file from the staging area."""
        self.entries = [e for e in self.entries if e.path != file_path]
        self.save()
    
    def get_entry(self, file_path: str) -> Optional[IndexEntry]:
        """Get a specific entry by path."""
        for entry in self.entries:
            if entry.path == file_path:
                return entry
        return None
    
    def get_entries(self) -> List[IndexEntry]:
        """Get all staged entries."""
        return self.entries
    
    def clear(self) -> None:
        """Clear the entire staging area."""
        self.entries = []
        self.save()
    
    def has_changes(self, file_path: str, current_sha: str) -> bool:
        """Check if a file has changed since it was staged."""
        entry = self.get_entry(file_path)
        if not entry:
            return True  # Not staged, so it's a "change"
        return entry.sha != current_sha
