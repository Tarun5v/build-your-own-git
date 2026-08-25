"""
Git object types: Blob, Tree, Commit.

These are the three main object types Git uses internally.
Each gets a SHA-1 hash based on its content.
"""

import time
import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Blob:
    """A blob stores file content.
    
    Like Git, we create blobs by hashing the file content.
    Two files with identical content produce the same blob.
    """
    data: bytes
    
    @property
    def sha(self) -> str:
        from .utils import sha1_hash
        return sha1_hash(self.data)
    
    def serialize(self) -> bytes:
        """Serialize blob for storage. Format: 'blob <size>\0<content>'"""
        header = f"blob {len(self.data)}\0".encode()
        return header + self.data
    
    @classmethod
    def deserialize(cls, data: bytes) -> 'Blob':
        """Deserialize blob from stored format."""
        # Skip header: find null byte
        null_idx = data.index(b'\0')
        content = data[null_idx + 1:]
        return cls(data=content)


@dataclass
class TreeEntry:
    """A single entry in a tree object.
    
    Trees map filenames to blobs (or other trees for subdirectories).
    """
    mode: str  # file mode, e.g. "100644" for regular file
    name: str
    sha: str   # SHA of the blob or tree this points to
    
    def serialize(self) -> bytes:
        """Serialize a tree entry: '<mode> <name>\0<20-byte-sha>'"""
        # Git stores SHA as raw 20 bytes, not hex
        import binascii
        return f"{self.mode} {self.name}\0".encode() + binascii.unhexlify(self.sha)
    
    @classmethod
    def deserialize(cls, data: bytes, offset: int = 0) -> tuple:
        """Deserialize a tree entry. Returns (entry, new_offset)."""
        import binascii
        # Find space between mode and name
        space_idx = data.index(b' ', offset)
        mode = data[offset:space_idx].decode()
        
        # Find null byte after name
        null_idx = data.index(b'\0', space_idx)
        name = data[space_idx + 1:null_idx].decode()
        
        # Read 20-byte SHA
        sha = binascii.hexlify(data[null_idx + 1:null_idx + 21]).decode()
        
        return cls(mode=mode, name=name, sha=sha), null_idx + 21


@dataclass
class Tree:
    """A tree object represents a directory.
    
    It contains entries that map filenames to blobs or other trees.
    """
    entries: List[TreeEntry] = field(default_factory=list)
    
    @property
    def sha(self) -> str:
        from .utils import sha1_hash
        return sha1_hash(self.serialize())
    
    def serialize(self) -> bytes:
        """Serialize tree for storage. Format: 'tree <size>\0<entries>'"""
        entry_data = b''
        # Sort entries by name (Git does this)
        sorted_entries = sorted(self.entries, key=lambda e: e.name)
        for entry in sorted_entries:
            entry_data += entry.serialize()
        
        header = f"tree {len(entry_data)}\0".encode()
        return header + entry_data
    
    @classmethod
    def deserialize(cls, data: bytes) -> 'Tree':
        """Deserialize tree from stored format."""
        null_idx = data.index(b'\0')
        entry_data = data[null_idx + 1:]
        
        entries = []
        offset = 0
        while offset < len(entry_data):
            entry, offset = TreeEntry.deserialize(entry_data, offset)
            entries.append(entry)
        
        return cls(entries=entries)
    
    def get_entry(self, name: str) -> Optional[TreeEntry]:
        """Get an entry by filename."""
        for entry in self.entries:
            if entry.name == name:
                return entry
        return None


@dataclass
class Commit:
    """A commit object ties everything together.
    
    It points to a tree (the root of your project at that point),
    has a message, author, timestamp, and parent commit(s).
    """
    tree_sha: str
    message: str
    author: str = "Developer <dev@example.com>"
    timestamp: int = field(default_factory=lambda: int(time.time()))
    parent_sha: Optional[str] = None
    
    @property
    def sha(self) -> str:
        from .utils import sha1_hash
        return sha1_hash(self.serialize())
    
    def serialize(self) -> bytes:
        """Serialize commit for storage.
        
        Format:
        tree <tree_sha>
        author <name> <timestamp> <timezone>
        committer <name> <timestamp> <timezone>
        
        <message>
        """
        lines = [f"tree {self.tree_sha}"]
        if self.parent_sha:
            lines.append(f"parent {self.parent_sha}")
        lines.append(f"author {self.author} {self.timestamp} +0000")
        lines.append(f"committer {self.author} {self.timestamp} +0000")
        lines.append("")
        lines.append(self.message)
        
        content = "\n".join(lines).encode()
        header = f"commit {len(content)}\0".encode()
        return header + content
    
    @classmethod
    def deserialize(cls, data: bytes) -> 'Commit':
        """Deserialize commit from stored format."""
        null_idx = data.index(b'\0')
        content = data[null_idx + 1:].decode()
        
        lines = content.split('\n')
        
        tree_sha = None
        parent_sha = None
        author = None
        timestamp = None
        message_lines = []
        past_headers = False
        
        for line in lines:
            if past_headers:
                message_lines.append(line)
                continue
            
            if line.startswith('tree '):
                tree_sha = line[5:]
            elif line.startswith('parent '):
                parent_sha = line[7:]
            elif line.startswith('author '):
                # author <name> <timestamp> <tz>
                parts = line[7:].rsplit(' ', 2)
                author = parts[0]
                timestamp = int(parts[1])
            elif line == '':
                past_headers = True
        
        return cls(
            tree_sha=tree_sha,
            parent_sha=parent_sha,
            author=author,
            timestamp=timestamp,
            message='\n'.join(message_lines)
        )
