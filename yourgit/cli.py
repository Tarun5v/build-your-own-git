"""
Command line interface for YourGit.

Uses argparse to handle commands like 'yourgit init', 'yourgit add', etc.
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Optional

from .repository import Repository
from .index import Index
from .objects import Blob, Tree, TreeEntry, Commit
from .diff import compute_diff, compute_working_dir_diff
from .utils import read_file, sha1_hash
from .colors import green, red, yellow, cyan, bold, dim
from .stash import StashManager


def cmd_init(args):
    """Handle 'yourgit init' command."""
    repo = Repository(args.path or ".")
    repo.init()


def cmd_add(args):
    """Handle 'yourgit add' command.
    
    Stages files for the next commit:
    1. Read the file
    2. Create a blob object
    3. Add to index
    """
    repo = Repository(".")
    if not repo.is_repo:
        print("fatal: not a YourGit repository")
        return
    
    index = Index(str(repo.git_dir))
    
    for file_path in args.files:
        # Handle directory or file
        path = Path(file_path)
        if path.is_dir():
            # Add all files in directory
            for f in path.rglob("*"):
                if f.is_file():
                    _add_file(repo, index, str(f))
        elif path.is_file():
            _add_file(repo, index, file_path)
        else:
            print(f"{red('fatal:')} pathspec '{file_path}' did not match any files")
    
    print(f"{green('Staged')} {len(args.files)} file(s)")


def _add_file(repo: Repository, index: Index, file_path: str) -> None:
    """Add a single file to the staging area."""
    full_path = Path(repo.root) / file_path
    if not full_path.exists():
        print(f"fatal: pathspec '{file_path}' did not match any files")
        return
    
    content = read_file(str(full_path))
    blob = Blob(data=content)
    sha = repo.store_object(blob)
    
    # Stage it
    index.add(file_path, sha, len(content))


def cmd_commit(args):
    """Handle 'yourgit commit' command.
    
    Creates a commit object:
    1. Read all staged files from index
    2. Build a tree object from the index
    3. Create commit object pointing to that tree
    4. Update branch pointer
    """
    repo = Repository(".")
    if not repo.is_repo:
        print("fatal: not a YourGit repository")
        return
    
    index = Index(str(repo.git_dir))
    
    if not index.get_entries():
        print(f"{yellow('nothing to commit')}")
        return
    
    # Build tree from index entries
    tree_entries = []
    for entry in index.get_entries():
        tree_entries.append(TreeEntry(
            mode="100644",
            name=entry.path,
            sha=entry.sha
        ))
    
    tree = Tree(entries=tree_entries)
    tree_sha = repo.store_object(tree)
    
    # Create commit
    parent = repo.get_head_sha()
    commit = Commit(
        tree_sha=tree_sha,
        message=args.message or "Initial commit",
        parent_sha=parent
    )
    
    commit_sha = repo.store_object(commit)
    
    # Update branch pointer
    branch = repo.get_current_branch()
    if branch:
        repo.update_ref(f"refs/heads/{branch}", commit_sha)
    
    print(f"[{cyan(branch)} {green(commit_sha[:7])}] {args.message}")
    print(f" {len(index.get_entries())} files changed")


def cmd_log(args):
    """Handle 'yourgit log' command.
    
    Walk through commit history starting from HEAD.
    """
    repo = Repository(".")
    if not repo.is_repo:
        print("fatal: not a YourGit repository")
        return
    
    sha = repo.get_head_sha()
    if not sha:
        print(f"{yellow('No commits yet')}")
        return
    
    count = 0
    max_count = args.count or 10
    
    while sha and count < max_count:
        commit = repo.get_object(sha)
        if not isinstance(commit, Commit):
            break
        
        from .utils import format_time
        print(f"{bold('commit')} {cyan(sha)}")
        print(f"Author: {commit.author}")
        print(f"Date:   {dim(format_time(commit.timestamp))}")
        print()
        print(f"    {commit.message}")
        print()
        
        sha = commit.parent_sha
        count += 1


def cmd_status(args):
    """Handle 'yourgit status' command.
    
    Shows:
    - Changes staged for commit
    - Changes not staged for commit
    - Untracked files
    """
    repo = Repository(".")
    if not repo.is_repo:
        print(f"{red('fatal:')} not a YourGit repository")
        return
    
    branch = repo.get_current_branch()
    print(f"On branch {cyan(branch or 'HEAD')}")
    
    index = Index(str(repo.git_dir))
    
    # Check for staged changes
    staged = []
    for entry in index.get_entries():
        file_path = Path(repo.root) / entry.path
        if file_path.exists():
            current = read_file(str(file_path))
            current_sha = sha1_hash(current)
            if current_sha != entry.sha:
                staged.append((entry.path, "modified"))
            else:
                staged.append((entry.path, "new file"))
        else:
            staged.append((entry.path, "deleted"))
    
    if staged:
        print(f"\n{bold('Changes to be committed:')}")
        for path, status in staged:
            print(f"\t{green('new file:   ' if status == 'new file' else f'{status}:   ')}{path}")
    
    # Check for unstaged changes
    unstaged = []
    for entry in index.get_entries():
        file_path = Path(repo.root) / entry.path
        if file_path.exists():
            current = read_file(str(file_path))
            current_sha = sha1_hash(current)
            if current_sha != entry.sha:
                unstaged.append(entry.path)
    
    if unstaged:
        print(f"\n{bold('Changes not staged for commit:')}")
        for path in unstaged:
            print(f"\t{red('modified:   ')}{path}")
    
    if not staged and not unstaged:
        print(f"\n{dim('nothing to commit, working tree clean')}")


def cmd_diff(args):
    """Handle 'yourgit diff' command.
    
    Show differences between working directory and last commit.
    """
    repo = Repository(".")
    if not repo.is_repo:
        print("fatal: not a YourGit repository")
        return
    
    index = Index(str(repo.git_dir))
    
    for entry in index.get_entries():
        file_path = Path(repo.root) / entry.path
        if not file_path.exists():
            continue
        
        working_content = read_file(str(file_path))
        
        # Get the blob content from the stored object
        try:
            blob = repo.get_object(entry.sha)
            staged_content = blob.data
        except:
            staged_content = b""
        
        diff = compute_working_dir_diff(staged_content, working_content, entry.path)
        if diff and diff.has_changes():
            print(diff)


def cmd_checkout(args):
    """Handle 'yourgit checkout' command.
    
    Switch to a different branch or commit.
    Restores the working directory to that state.
    """
    repo = Repository(".")
    if not repo.is_repo:
        print("fatal: not a YourGit repository")
        return
    
    target = args.target
    
    # Check if it's a branch
    branches = repo.get_branches()
    if target in branches:
        # Update HEAD to point to this branch
        repo.update_ref("HEAD", f"ref: refs/heads/{target}\n".encode().decode())
        write_file(str(repo.git_dir / "HEAD"), f"ref: refs/heads/{target}\n".encode())
        
        # Get the commit and restore working directory
        sha = repo.get_head_sha()
        if sha:
            _restore_working_dir(repo, sha)
        print(f"{green('Switched to branch')} '{target}'")
    else:
        # Try as a commit SHA
        try:
            commit = repo.get_object(target)
            if isinstance(commit, Commit):
                # Detached HEAD
                write_file(str(repo.git_dir / "HEAD"), target.encode())
                _restore_working_dir(repo, target)
                print(f"HEAD is now at {target}")
        except:
            print(f"error: pathspec '{target}' did not match any branches")


def _restore_working_dir(repo: Repository, commit_sha: str) -> None:
    """Restore working directory to match a commit's tree."""
    commit = repo.get_object(commit_sha)
    if not isinstance(commit, Commit):
        return
    
    tree = repo.get_object(commit.tree_sha)
    if not isinstance(tree, Tree):
        return
    
    for entry in tree.entries:
        blob = repo.get_object(entry.sha)
        if isinstance(blob, Blob):
            file_path = Path(repo.root) / entry.name
            os.makedirs(file_path.parent, exist_ok=True)
            with open(str(file_path), 'wb') as f:
                f.write(blob.data)


def cmd_branch(args):
    """Handle 'yourgit branch' command.
    
    Create, list, or delete branches.
    """
    repo = Repository(".")
    if not repo.is_repo:
        print(f"{red('fatal:')} not a YourGit repository")
        return
    
    if args.name:
        # Create new branch
        current_sha = repo.get_head_sha()
        if not current_sha:
            print(f"{red('fatal:')} not a valid object name")
            return
        
        repo.update_ref(f"refs/heads/{args.name}", current_sha)
        print(f"{green('Branch')} '{args.name}' {green('created at')} {cyan(current_sha[:7])}")
    
    elif args.delete:
        # Delete branch
        branch_path = repo.heads_dir / args.delete
        if branch_path.exists():
            if args.delete == repo.get_current_branch():
                print(f"{red('error:')} cannot delete branch '{args.delete}' checked out at")
                return
            branch_path.unlink()
            print(f"{red('Deleted branch')} {args.delete}")
        else:
            print(f"{red('error:')} branch '{args.delete}' not found")
    
    else:
        # List branches
        current = repo.get_current_branch()
        branches = repo.get_branches()
        
        for branch in sorted(branches):
            if branch == current:
                print(f"{green('* ')}{green(branch)}")
            else:
                print(f"  {branch}")


def cmd_tag(args):
    """Handle 'yourgit tag' command.
    
    Create, list, or delete tags.
    Tags are just pointers to commits, stored in .yourgit/refs/tags/
    """
    repo = Repository(".")
    if not repo.is_repo:
        print(f"{red('fatal:')} not a YourGit repository")
        return
    
    if args.name:
        # Create new tag
        current_sha = repo.get_head_sha()
        if not current_sha:
            print(f"{red('fatal:')} not a valid object name")
            return
        
        os.makedirs(str(repo.tags_dir), exist_ok=True)
        tag_path = repo.tags_dir / args.name
        write_file(str(tag_path), (current_sha + "\n").encode())
        print(f"{green('Tag')} '{args.name}' {green('created at')} {cyan(current_sha[:7])}")
    
    elif args.delete:
        # Delete tag
        tag_path = repo.tags_dir / args.delete
        if tag_path.exists():
            tag_path.unlink()
            print(f"{red('Deleted tag')} {args.delete}")
        else:
            print(f"{red('error:')} tag '{args.delete}' not found")
    
    else:
        # List tags
        tags = repo.get_tags()
        if not tags:
            print(f"{dim('No tags found')}")
        else:
            for tag in sorted(tags):
                sha = repo.get_tag_sha(tag)
                print(f"{cyan(tag)} -> {dim(sha[:7] if sha else '???')}")


def cmd_stash(args):
    """Handle 'yourgit stash' command.
    
    Save, list, or restore uncommitted changes.
    Stashes are stored as commit objects in .yourgit/stash.
    """
    repo = Repository(".")
    if not repo.is_repo:
        print(f"{red('fatal:')} not a YourGit repository")
        return
    
    stash = StashManager(str(repo.git_dir))
    
    if args.stash_action == "save" or args.stash_action is None:
        # Save current changes
        index = Index(str(repo.git_dir))
        
        if not index.get_entries():
            print(f"{yellow('No changes to save')}")
            return
        
        # Build tree from index
        tree_entries = []
        for entry in index.get_entries():
            tree_entries.append(TreeEntry(
                mode="100644",
                name=entry.path,
                sha=entry.sha
            ))
        
        tree = Tree(entries=tree_entries)
        tree_sha = repo.store_object(tree)
        
        # Create stash commit
        branch = repo.get_current_branch() or "HEAD"
        commit = Commit(
            tree_sha=tree_sha,
            message=f"WIP on {branch}",
            author="Stash <stash@yourgit>"
        )
        
        commit_sha = repo.store_object(commit)
        stash.push(commit_sha, branch, f"WIP on {branch}")
        
        print(f"{green('Saved working directory and index state')}")
        print(f"{dim('HEAD is now at')} {cyan(repo.get_head_sha()[:7] if repo.get_head_sha() else '???')}")
    
    elif args.stash_action == "pop":
        # Apply and remove most recent stash
        entry = stash.pop()
        if not entry:
            print(f"{yellow('No stash entries found')}")
            return
        
        _restore_working_dir(repo, entry.commit_sha)
        print(f"{green('Dropped refs/stash@{0}')}")
    
    elif args.stash_action == "list":
        # List all stashes
        entries = stash.list()
        if not entries:
            print(f"{dim('No stash entries found')}")
        else:
            for i, entry in enumerate(entries):
                print(f"{cyan(f'stash@{{{i}:')} {entry.message}")
    
    elif args.stash_action == "drop":
        # Drop a stash by index
        index = args.stash_index or 0
        entry = stash.drop(index)
        if entry:
            msg = f"Dropped refs/stash@{{{index}}}"
            print(f"{green(msg)}")
        else:
            print(f"{red('error:')} stash entry not found")


def cmd_merge(args):
    """Handle 'yourgit merge' command.
    
    Merge a branch into the current branch.
    Supports fast-forward and three-way merge.
    """
    repo = Repository(".")
    if not repo.is_repo:
        print(f"{red('fatal:')} not a YourGit repository")
        return
    
    current_branch = repo.get_current_branch()
    if not current_branch:
        print(f"{red('fatal:')} HEAD is detached")
        return
    
    target_branch = args.branch
    if target_branch == current_branch:
        print(f"{yellow('Already on branch')} '{target_branch}'")
        return
    
    # Check if target branch exists
    target_sha = repo.get_ref_sha(f"refs/heads/{target_branch}")
    if not target_sha:
        print(f"{red('fatal:')} '{target_branch}' is not a branch")
        return
    
    current_sha = repo.get_head_sha()
    if not current_sha:
        print(f"{red('fatal:')} current branch has no commits")
        return
    
    # Check if fast-forward is possible
    # Fast-forward: current is ancestor of target
    if _is_ancestor(repo, current_sha, target_sha):
        # Fast-forward merge
        _fast_forward_merge(repo, current_branch, current_sha, target_sha)
    else:
        # Three-way merge
        _three_way_merge(repo, current_branch, current_sha, target_branch, target_sha)


def _is_ancestor(repo: Repository, ancestor_sha: str, descendant_sha: str) -> bool:
    """Check if ancestor_sha is an ancestor of descendant_sha."""
    if ancestor_sha == descendant_sha:
        return False
    
    visited = set()
    stack = [descendant_sha]
    
    while stack:
        sha = stack.pop()
        if sha == ancestor_sha:
            return True
        if sha in visited:
            continue
        visited.add(sha)
        
        try:
            commit = repo.get_object(sha)
            if isinstance(commit, Commit) and commit.parent_sha:
                stack.append(commit.parent_sha)
        except:
            continue
    
    return False


def _get_merge_base(repo: Repository, sha1: str, sha2: str) -> Optional[str]:
    """Find the common ancestor of two commits."""
    ancestors1 = set()
    stack = [sha1]
    
    while stack:
        sha = stack.pop()
        if sha in ancestors1:
            continue
        ancestors1.add(sha)
        
        try:
            commit = repo.get_object(sha)
            if isinstance(commit, Commit) and commit.parent_sha:
                stack.append(commit.parent_sha)
        except:
            continue
    
    stack = [sha2]
    visited = set()
    
    while stack:
        sha = stack.pop()
        if sha in ancestors1:
            return sha
        if sha in visited:
            continue
        visited.add(sha)
        
        try:
            commit = repo.get_object(sha)
            if isinstance(commit, Commit) and commit.parent_sha:
                stack.append(commit.parent_sha)
        except:
            continue
    
    return None


def _fast_forward_merge(repo: Repository, current_branch: str, 
                        current_sha: str, target_sha: str) -> None:
    """Perform a fast-forward merge."""
    # Update branch pointer
    repo.update_ref(f"refs/heads/{current_branch}", target_sha)
    
    # Restore working directory
    _restore_working_dir(repo, target_sha)
    
    print(f"{green('Fast-forward merge')}")
    print(f"{dim('HEAD ->')} {cyan(current_branch)} {dim(',')} {cyan(target_sha[:7])}")


def _three_way_merge(repo: Repository, current_branch: str, current_sha: str,
                     target_branch: str, target_sha: str) -> None:
    """Perform a three-way merge."""
    # Find merge base
    base_sha = _get_merge_base(repo, current_sha, target_sha)
    if not base_sha:
        print(f"{red('fatal:')} merge base not found")
        return
    
    # Get the three trees
    base_commit = repo.get_object(base_sha)
    current_commit = repo.get_object(current_sha)
    target_commit = repo.get_object(target_sha)
    
    if not all(isinstance(c, Commit) for c in [base_commit, current_commit, target_commit]):
        print(f"{red('fatal:')} invalid commit objects")
        return
    
    base_tree = repo.get_object(base_commit.tree_sha)
    current_tree = repo.get_object(current_commit.tree_sha)
    target_tree = repo.get_object(target_commit.tree_sha)
    
    if not all(isinstance(t, Tree) for t in [base_tree, current_tree, target_tree]):
        print(f"{red('fatal:')} invalid tree objects")
        return
    
    # Simple merge: take all files from both branches
    # If both modified the same file, we have a conflict
    merged_entries = {}
    conflicts = []
    
    # Start with base tree
    for entry in base_tree.entries:
        merged_entries[entry.name] = entry
    
    # Apply current branch changes
    for entry in current_tree.entries:
        base_entry = base_tree.get_entry(entry.name)
        if base_entry is None or base_entry.sha != entry.sha:
            # New or modified file
            merged_entries[entry.name] = entry
    
    # Apply target branch changes
    for entry in target_tree.entries:
        base_entry = base_tree.get_entry(entry.name)
        current_entry = current_tree.get_entry(entry.name)
        
        if base_entry is None or base_entry.sha != entry.sha:
            # Modified in target
            if current_entry and current_entry.sha != entry.sha:
                # Also modified in current - CONFLICT!
                conflicts.append(entry.name)
            else:
                merged_entries[entry.name] = entry
    
    # Check for deleted files
    for entry in base_tree.entries:
        if entry.name not in current_tree.entries and entry.name not in target_tree.entries:
            # Deleted in both
            merged_entries.pop(entry.name, None)
        elif entry.name not in current_tree.entries and entry.name in target_tree.entries:
            # Deleted in current, modified in target - conflict
            if target_tree.get_entry(entry.name).sha != entry.sha:
                conflicts.append(entry.name)
        elif entry.name in current_tree.entries and entry.name not in target_tree.entries:
            # Modified in current, deleted in target - keep current
            pass
    
    if conflicts:
        print(f"{red('CONFLICT (content):')} Merge conflict in {', '.join(conflicts)}")
        print(f"{yellow('Automatic merge failed; fix conflicts and then commit the result.')}")
        return
    
    # Create merged tree
    merged_tree = Tree(entries=list(merged_entries.values()))
    merged_tree_sha = repo.store_object(merged_tree)
    
    # Create merge commit
    merge_commit = Commit(
        tree_sha=merged_tree_sha,
        message=f"Merge branch '{target_branch}' into {current_branch}",
        author=f"Developer <dev@example.com>",
        parent_sha=current_sha
    )
    
    # Store with second parent (target)
    # Note: Our simple implementation only stores one parent
    # A real Git would store both parents
    merge_sha = repo.store_object(merge_commit)
    
    # Update branch pointer
    repo.update_ref(f"refs/heads/{current_branch}", merge_sha)
    
    # Restore working directory
    _restore_working_dir(repo, merge_sha)
    
    print(f"{green('Merge made by the ort strategy.')}")
    print(f" {len(merged_entries)} files changed")


def _restore_working_dir_stash(repo: Repository, commit_sha: str) -> None:
    """Restore working directory from a stash commit."""
    commit = repo.get_object(commit_sha)
    if not isinstance(commit, Commit):
        return
    
    tree = repo.get_object(commit.tree_sha)
    if not isinstance(tree, Tree):
        return
    
    for entry in tree.entries:
        blob = repo.get_object(entry.sha)
        if isinstance(blob, Blob):
            file_path = Path(repo.root) / entry.name
            os.makedirs(file_path.parent, exist_ok=True)
            with open(str(file_path), 'wb') as f:
                f.write(blob.data)


def main():
    """Main entry point for the YourGit CLI."""
    parser = argparse.ArgumentParser(
        prog="yourgit",
        description="A simplified version control system"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # init
    init_parser = subparsers.add_parser("init", help="Initialize a new repository")
    init_parser.add_argument("path", nargs="?", default=".", help="Path to initialize")
    
    # add
    add_parser = subparsers.add_parser("add", help="Add files to staging area")
    add_parser.add_argument("files", nargs="+", help="Files to stage")
    
    # commit
    commit_parser = subparsers.add_parser("commit", help="Record changes")
    commit_parser.add_argument("-m", "--message", required=True, help="Commit message")
    
    # log
    log_parser = subparsers.add_parser("log", help="Show commit history")
    log_parser.add_argument("-n", "--count", type=int, default=10, help="Number of commits to show")
    
    # status
    subparsers.add_parser("status", help="Show working tree status")
    
    # diff
    subparsers.add_parser("diff", help="Show changes between commits and working tree")
    
    # checkout
    checkout_parser = subparsers.add_parser("checkout", help="Switch branches or restore files")
    checkout_parser.add_argument("target", help="Branch or commit to checkout")
    
    # branch
    branch_parser = subparsers.add_parser("branch", help="List, create, or delete branches")
    branch_parser.add_argument("name", nargs="?", help="Branch name to create")
    branch_parser.add_argument("-d", "--delete", help="Delete a branch")
    
    # tag
    tag_parser = subparsers.add_parser("tag", help="List, create, or delete tags")
    tag_parser.add_argument("name", nargs="?", help="Tag name to create")
    tag_parser.add_argument("-d", "--delete", help="Delete a tag")
    
    # stash
    stash_parser = subparsers.add_parser("stash", help="Stash working changes")
    stash_parser.add_argument("stash_action", nargs="?", choices=["save", "pop", "list", "drop"], 
                              help="Stash action")
    stash_parser.add_argument("stash_index", nargs="?", type=int, help="Stash index for drop")
    
    # merge
    merge_parser = subparsers.add_parser("merge", help="Merge a branch into current branch")
    merge_parser.add_argument("branch", help="Branch to merge")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    commands = {
        "init": cmd_init,
        "add": cmd_add,
        "commit": cmd_commit,
        "log": cmd_log,
        "status": cmd_status,
        "diff": cmd_diff,
        "checkout": cmd_checkout,
        "branch": cmd_branch,
        "tag": cmd_tag,
        "stash": cmd_stash,
        "merge": cmd_merge,
    }
    
    commands[args.command](args)


if __name__ == "__main__":
    main()
