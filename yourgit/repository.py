"""
Repository management - handles .yourgit folder structure and object storage.

This is where the magic happens - creating repos, storing objects,
reading refs, etc.
"""

import os
from pathlib import Path
from typing import Optional, List
from .utils import sha1_hash, compress_data, decompress_data, get_object_path, write_file, read_file
from .objects import Blob, Tree, TreeEntry, Commit


class Repository:
    """Represents a YourGit repository.
    
    The .yourgit folder structure:
    .yourgit/
        HEAD          - points to current branch ref
        config        - repo config (not much here yet)
        index         - staging area
        objects/      - all objects (blobs, trees, commits)
            ab/       - first 2 chars of SHA
                cdef123...  - rest of SHA
        refs/
            heads/    - branch pointers
                main  - SHA of latest commit on main
    """
    
    def __init__(self, path: str = "."):
        self.root = Path(path).resolve()
        self.git_dir = self.root / ".yourgit"
        self.objects_dir = self.git_dir / "objects"
        self.refs_dir = self.git_dir / "refs"
        self.heads_dir = self.refs_dir / "heads"
        self.tags_dir = self.refs_dir / "tags"
    
    @property
    def is_repo(self) -> bool:
        """Check if current directory is a YourGit repo."""
        return self.git_dir.exists()
    
    def init(self) -> None:
        """Initialize a new repository.
        
        Creates the .yourgit folder structure:
        - HEAD file pointing to refs/heads/main
        - objects directory for storing blobs, trees, commits
        - refs/heads for branch pointers
        - empty index file
        """
        if self.is_repo:
            raise Exception("Repository already initialized")
        
        # Create directory structure
        os.makedirs(self.objects_dir)
        os.makedirs(self.heads_dir)
        
        # HEAD file - initially points to refs/heads/main
        write_file(str(self.git_dir / "HEAD"), b"ref: refs/heads/main\n")
        
        # Empty index file
        write_file(str(self.git_dir / "index"), b"")
        
        # Config file
        write_file(str(self.git_dir / "config"), b"[core]\n\trepositoryformatversion = 0\n")
        
        print(f"Initialized empty YourGit repository in {self.git_dir}")
    
    def store_object(self, obj) -> str:
        """Store any object and return its SHA hash.
        
        Objects are stored compressed in the objects directory.
        Path is determined by SHA: first 2 chars = directory, rest = filename.
        """
        data = obj.serialize()
        sha = sha1_hash(data)
        compressed = compress_data(data)
        
        obj_path = get_object_path(str(self.objects_dir), sha)
        write_file(str(obj_path), compressed)
        
        return sha
    
    def get_object(self, sha: str):
        """Retrieve an object by its SHA hash.
        
        Reads the compressed file, decompresses it, and figures out
        what type of object it is.
        """
        obj_path = get_object_path(str(self.objects_dir), sha)
        if not obj_path.exists():
            raise Exception(f"Object {sha} not found")
        
        compressed = read_file(str(obj_path))
        data = decompress_data(compressed)
        
        # Determine type from header
        null_idx = data.index(b'\0')
        type_str = data[:null_idx].decode().split()[0]
        
        if type_str == "blob":
            return Blob.deserialize(data)
        elif type_str == "tree":
            return Tree.deserialize(data)
        elif type_str == "commit":
            return Commit.deserialize(data)
        else:
            raise Exception(f"Unknown object type: {type_str}")
    
    def get_head_ref(self) -> Optional[str]:
        """Read HEAD to get current branch ref path."""
        head_content = read_file(str(self.git_dir / "HEAD")).decode().strip()
        if head_content.startswith("ref: "):
            return head_content[5:]
        # Detached HEAD - directly contains SHA
        return None
    
    def get_head_sha(self) -> Optional[str]:
        """Get SHA of current HEAD commit."""
        ref = self.get_head_ref()
        if ref:
            ref_path = self.git_dir / ref
            if ref_path.exists():
                return read_file(str(ref_path)).decode().strip()
            return None
        else:
            # Detached HEAD
            head_content = read_file(str(self.git_dir / "HEAD")).decode().strip()
            return head_content if head_content else None
    
    def update_ref(self, ref: str, sha: str) -> None:
        """Update a branch pointer to point to a new SHA."""
        ref_path = self.git_dir / ref
        os.makedirs(ref_path.parent, exist_ok=True)
        write_file(str(ref_path), (sha + "\n").encode())
    
    def get_branches(self) -> List[str]:
        """List all local branches."""
        if not self.heads_dir.exists():
            return []
        return [f.name for f in self.heads_dir.iterdir() if f.is_file()]
    
    def get_current_branch(self) -> Optional[str]:
        """Get name of current branch."""
        ref = self.get_head_ref()
        if ref and ref.startswith("refs/heads/"):
            return ref[11:]  # Remove "refs/heads/" prefix
        return None
    
    def get_tags(self) -> List[str]:
        """List all tags."""
        if not self.tags_dir.exists():
            return []
        return [f.name for f in self.tags_dir.iterdir() if f.is_file()]
    
    def get_tag_sha(self, tag_name: str) -> Optional[str]:
        """Get the SHA a tag points to."""
        tag_path = self.tags_dir / tag_name
        if tag_path.exists():
            return read_file(str(tag_path)).decode().strip()
        return None
    
    def get_ref_sha(self, ref: str) -> Optional[str]:
        """Get the SHA a ref points to."""
        ref_path = self.git_dir / ref
        if ref_path.exists():
            return read_file(str(ref_path)).decode().strip()
        return None
