"""
Stash management - save and restore uncommitted changes.

Stashes are stored as commit objects in .yourgit/stash.
Each stash entry contains:
- The tree of changes
- A message describing the stash
- Timestamp
"""

import os
import time
from pathlib import Path
from typing import Optional, List
from .utils import write_file, read_file
from .objects import Blob, Tree, TreeEntry, Commit
from .index import Index


class StashEntry:
    """A single stash entry."""
    
    def __init__(self, commit_sha: str, message: str, branch: str):
        self.commit_sha = commit_sha
        self.message = message
        self.branch = branch
    
    def serialize(self) -> bytes:
        """Serialize for storage."""
        return f"{self.commit_sha}\n{self.branch}\n{self.message}\n".encode()
    
    @classmethod
    def deserialize(cls, data: bytes) -> 'StashEntry':
        """Deserialize from storage."""
        lines = data.decode().split('\n')
        return cls(
            commit_sha=lines[0],
            branch=lines[1],
            message=lines[2] if len(lines) > 2 else ""
        )


class StashManager:
    """Manages the stash stack.
    
    Stashes are stored in .yourgit/stash as a stack of entries.
    Each entry is a commit object containing the staged changes.
    """
    
    def __init__(self, git_dir: str):
        self.stash_path = Path(git_dir) / "stash"
        self.entries: List[StashEntry] = []
        self.load()
    
    def load(self) -> None:
        """Load stash entries from file."""
        if not self.stash_path.exists():
            return
        
        content = read_file(str(self.stash_path)).decode()
        if not content.strip():
            return
        
        # Each stash entry is 3 lines: sha, branch, message
        lines = content.strip().split('\n')
        for i in range(0, len(lines), 3):
            if i + 2 < len(lines):
                self.entries.append(StashEntry(
                    commit_sha=lines[i],
                    branch=lines[i + 1],
                    message=lines[i + 2] if i + 2 < len(lines) else ""
                ))
    
    def save(self) -> None:
        """Save stash entries to file."""
        content = ""
        for entry in self.entries:
            content += f"{entry.commit_sha}\n{entry.branch}\n{entry.message}\n"
        write_file(str(self.stash_path), content.encode())
    
    def push(self, commit_sha: str, branch: str, message: str = "") -> None:
        """Add a new stash entry."""
        self.entries.insert(0, StashEntry(commit_sha, message, branch))
        self.save()
    
    def pop(self) -> Optional[StashEntry]:
        """Remove and return the most recent stash."""
        if not self.entries:
            return None
        entry = self.entries.pop(0)
        self.save()
        return entry
    
    def peek(self) -> Optional[StashEntry]:
        """Return the most recent stash without removing it."""
        if not self.entries:
            return None
        return self.entries[0]
    
    def drop(self, index: int = 0) -> Optional[StashEntry]:
        """Remove a stash by index."""
        if index >= len(self.entries):
            return None
        entry = self.entries.pop(index)
        self.save()
        return entry
    
    def list(self) -> List[StashEntry]:
        """Return all stash entries."""
        return self.entries
    
    def is_empty(self) -> bool:
        """Check if stash is empty."""
        return len(self.entries) == 0
