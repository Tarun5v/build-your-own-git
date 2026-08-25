"""
Difference calculation between file versions.

Computes diffs between working directory and staged files,
or between two commits.
"""

from typing import List, Tuple, Optional
from pathlib import Path
from .utils import read_file, sha1_hash


class DiffLine:
    """Represents a single line in a diff."""
    
    def __init__(self, line: str, line_type: str):
        self.line = line
        self.type = line_type  # 'add', 'remove', 'context'
    
    def __str__(self):
        prefix = {'add': '+', 'remove': '-', 'context': ' '}
        return f"{prefix[self.type]}{self.line}"


class Diff:
    """Represents differences between two file versions."""
    
    def __init__(self, old_path: str, new_path: str, changes: List[DiffLine]):
        self.old_path = old_path
        self.new_path = new_path
        self.changes = changes
    
    def has_changes(self) -> bool:
        return len(self.changes) > 0
    
    def __str__(self):
        if not self.has_changes():
            return ""
        
        lines = []
        lines.append(f"--- a/{self.old_path}")
        lines.append(f"+++ b/{self.new_path}")
        
        # Simple unified diff output
        old_lines = []
        new_lines = []
        
        for change in self.changes:
            if change.type == 'remove':
                old_lines.append(change.line)
            elif change.type == 'add':
                new_lines.append(change.line)
        
        # Show simple line-by-line comparison
        old_set = set(old_lines)
        new_set = set(new_lines)
        
        removed = old_set - new_set
        added = new_set - old_set
        
        if not removed and not added:
            return ""
        
        result = "\n".join(lines) + "\n"
        for line in sorted(removed):
            result += f"-{line}\n"
        for line in sorted(added):
            result += f"+{line}\n"
        
        return result


def compute_diff(old_content: bytes, new_content: bytes, 
                 old_path: str = "a/file", new_path: str = "b/file") -> Diff:
    """Compute diff between two file contents.
    
    Uses a simple line-by-line comparison.
    Not as sophisticated as Git's diff algorithm, but works for most cases.
    """
    old_lines = old_content.decode(errors='replace').splitlines(keepends=True)
    new_lines = new_content.decode(errors='replace').splitlines(keepends=True)
    
    changes = []
    
    # Simple LCS-based diff
    lcs = _longest_common_subsequence(old_lines, new_lines)
    
    old_idx = 0
    new_idx = 0
    lcs_idx = 0
    
    while old_idx < len(old_lines) or new_idx < len(new_lines):
        if lcs_idx < len(lcs):
            # Lines that match LCS - context
            while old_idx < len(old_lines) and old_lines[old_idx] != lcs[lcs_idx]:
                changes.append(DiffLine(old_lines[old_idx].rstrip(), 'remove'))
                old_idx += 1
            while new_idx < len(new_lines) and new_lines[new_idx] != lcs[lcs_idx]:
                changes.append(DiffLine(new_lines[new_idx].rstrip(), 'add'))
                new_idx += 1
            
            if old_idx < len(old_lines) and new_idx < len(new_lines):
                changes.append(DiffLine(old_lines[old_idx].rstrip(), 'context'))
                old_idx += 1
                new_idx += 1
                lcs_idx += 1
        else:
            # Remaining lines
            while old_idx < len(old_lines):
                changes.append(DiffLine(old_lines[old_idx].rstrip(), 'remove'))
                old_idx += 1
            while new_idx < len(new_lines):
                changes.append(DiffLine(new_lines[new_idx].rstrip(), 'add'))
                new_idx += 1
    
    return Diff(old_path, new_path, changes)


def _longest_common_subsequence(a: list, b: list) -> list:
    """Find the longest common subsequence of two lists.
    
    This is used to find common lines between two file versions.
    """
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i-1] == b[j-1]:
                dp[i][j] = dp[i-1][j-1] + 1
            else:
                dp[i][j] = max(dp[i-1][j], dp[i][j-1])
    
    # Backtrack to find the actual LCS
    result = []
    i, j = m, n
    while i > 0 and j > 0:
        if a[i-1] == b[j-1]:
            result.append(a[i-1])
            i -= 1
            j -= 1
        elif dp[i-1][j] > dp[i][j-1]:
            i -= 1
        else:
            j -= 1
    
    return list(reversed(result))


def compute_working_dir_diff(staged_content: bytes, working_content: bytes,
                             file_path: str) -> Optional[Diff]:
    """Diff between staged version and current working directory version."""
    if staged_content == working_content:
        return None
    return compute_diff(staged_content, working_content, 
                       f"index/{file_path}", f"workdir/{file_path}")
