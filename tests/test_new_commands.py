"""Tests for tag, stash, and merge commands."""

import unittest
import tempfile
import shutil
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yourgit.repository import Repository
from yourgit.index import Index
from yourgit.objects import Blob, Tree, TreeEntry, Commit
from yourgit.stash import StashManager
from yourgit.utils import write_file, read_file, sha1_hash


class TestTags(unittest.TestCase):
    """Test tag operations."""
    
    def setUp(self):
        """Create a temporary directory for test repo."""
        self.test_dir = tempfile.mkdtemp()
        self.repo = Repository(self.test_dir)
        self.repo.init()
    
    def tearDown(self):
        """Clean up test directory."""
        shutil.rmtree(self.test_dir)
    
    def test_create_tag(self):
        """Should create a tag pointing to current commit."""
        # Create a commit first
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        commit = Commit(tree_sha=tree_sha, message="test commit")
        commit_sha = self.repo.store_object(commit)
        self.repo.update_ref("refs/heads/main", commit_sha)
        
        # Create tag
        os.makedirs(str(self.repo.tags_dir), exist_ok=True)
        tag_path = self.repo.tags_dir / "v1.0"
        write_file(str(tag_path), (commit_sha + "\n").encode())
        
        # Verify tag exists
        tags = self.repo.get_tags()
        self.assertIn("v1.0", tags)
        
        # Verify tag points to correct commit
        tag_sha = self.repo.get_tag_sha("v1.0")
        self.assertEqual(tag_sha, commit_sha)
    
    def test_list_tags(self):
        """Should list all tags."""
        os.makedirs(str(self.repo.tags_dir), exist_ok=True)
        
        # Create multiple tags
        write_file(str(self.repo.tags_dir / "v1.0"), (b"a" * 40 + b"\n"))
        write_file(str(self.repo.tags_dir / "v2.0"), (b"b" * 40 + b"\n"))
        
        tags = self.repo.get_tags()
        self.assertEqual(len(tags), 2)
        self.assertIn("v1.0", tags)
        self.assertIn("v2.0", tags)
    
    def test_delete_tag(self):
        """Should delete a tag."""
        os.makedirs(str(self.repo.tags_dir), exist_ok=True)
        write_file(str(self.repo.tags_dir / "v1.0"), (b"a" * 40 + b"\n"))
        
        # Delete tag
        tag_path = self.repo.tags_dir / "v1.0"
        tag_path.unlink()
        
        tags = self.repo.get_tags()
        self.assertEqual(len(tags), 0)
    
    def test_tag_nonexistent(self):
        """Getting SHA of nonexistent tag should return None."""
        sha = self.repo.get_tag_sha("nonexistent")
        self.assertIsNone(sha)


class TestStash(unittest.TestCase):
    """Test stash operations."""
    
    def setUp(self):
        """Create a temporary directory for test repo."""
        self.test_dir = tempfile.mkdtemp()
        self.repo = Repository(self.test_dir)
        self.repo.init()
        self.stash = StashManager(str(self.repo.git_dir))
    
    def tearDown(self):
        """Clean up test directory."""
        shutil.rmtree(self.test_dir)
    
    def test_empty_stash(self):
        """New stash should be empty."""
        self.assertTrue(self.stash.is_empty())
        self.assertEqual(len(self.stash.list()), 0)
    
    def test_stash_save(self):
        """Should save a stash entry."""
        # Create a commit first
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        commit = Commit(tree_sha=tree_sha, message="test")
        commit_sha = self.repo.store_object(commit)
        
        self.stash.push(commit_sha, "main", "WIP on main")
        
        self.assertFalse(self.stash.is_empty())
        self.assertEqual(len(self.stash.list()), 1)
    
    def test_stash_pop(self):
        """Pop should remove and return most recent stash."""
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        commit = Commit(tree_sha=tree_sha, message="test")
        commit_sha = self.repo.store_object(commit)
        
        self.stash.push(commit_sha, "main", "WIP on main")
        
        entry = self.stash.pop()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.commit_sha, commit_sha)
        self.assertTrue(self.stash.is_empty())
    
    def test_stash_list(self):
        """Should list all stashes."""
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        
        for i in range(3):
            commit = Commit(tree_sha=tree_sha, message=f"test {i}")
            commit_sha = self.repo.store_object(commit)
            self.stash.push(commit_sha, "main", f"WIP {i}")
        
        entries = self.stash.list()
        self.assertEqual(len(entries), 3)
    
    def test_stash_drop(self):
        """Should drop a stash by index."""
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        
        for i in range(3):
            commit = Commit(tree_sha=tree_sha, message=f"test {i}")
            commit_sha = self.repo.store_object(commit)
            self.stash.push(commit_sha, "main", f"WIP {i}")
        
        entry = self.stash.drop(1)
        self.assertIsNotNone(entry)
        self.assertEqual(len(self.stash.list()), 2)
    
    def test_stash_persistence(self):
        """Stash should persist across instances."""
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        commit = Commit(tree_sha=tree_sha, message="test")
        commit_sha = self.repo.store_object(commit)
        
        self.stash.push(commit_sha, "main", "WIP")
        self.stash.save()
        
        # Create new stash manager
        new_stash = StashManager(str(self.repo.git_dir))
        self.assertEqual(len(new_stash.list()), 1)


class TestMerge(unittest.TestCase):
    """Test merge operations."""
    
    def setUp(self):
        """Create a temporary directory for test repo."""
        self.test_dir = tempfile.mkdtemp()
        self.repo = Repository(self.test_dir)
        self.repo.init()
    
    def tearDown(self):
        """Clean up test directory."""
        shutil.rmtree(self.test_dir)
    
    def test_fast_forward_merge(self):
        """Fast-forward should just move branch pointer."""
        # Create initial commit
        tree1 = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha1 = self.repo.store_object(tree1)
        commit1 = Commit(tree_sha=tree_sha1, message="initial")
        commit1_sha = self.repo.store_object(commit1)
        self.repo.update_ref("refs/heads/main", commit1_sha)
        
        # Create feature commit
        tree2 = Tree(entries=[TreeEntry("100644", "file.txt", "b" * 40)])
        tree_sha2 = self.repo.store_object(tree2)
        commit2 = Commit(tree_sha=tree_sha2, message="feature", parent_sha=commit1_sha)
        commit2_sha = self.repo.store_object(commit2)
        
        # Create feature branch
        self.repo.update_ref("refs/heads/feature", commit2_sha)
        
        # Verify main is behind
        main_sha = self.repo.get_ref_sha("refs/heads/main")
        feature_sha = self.repo.get_ref_sha("refs/heads/feature")
        self.assertEqual(main_sha, commit1_sha)
        self.assertEqual(feature_sha, commit2_sha)
        
        # Fast-forward: update main to feature
        self.repo.update_ref("refs/heads/main", feature_sha)
        
        main_sha = self.repo.get_ref_sha("refs/heads/main")
        self.assertEqual(main_sha, commit2_sha)
    
    def test_is_ancestor(self):
        """Should detect ancestor relationships."""
        # Create commit chain: c1 -> c2 -> c3
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        
        c1 = Commit(tree_sha=tree_sha, message="c1")
        c1_sha = self.repo.store_object(c1)
        
        c2 = Commit(tree_sha=tree_sha, message="c2", parent_sha=c1_sha)
        c2_sha = self.repo.store_object(c2)
        
        c3 = Commit(tree_sha=tree_sha, message="c3", parent_sha=c2_sha)
        c3_sha = self.repo.store_object(c3)
        
        # Import the function
        from yourgit.cli import _is_ancestor
        
        self.assertTrue(_is_ancestor(self.repo, c1_sha, c3_sha))
        self.assertTrue(_is_ancestor(self.repo, c2_sha, c3_sha))
        self.assertFalse(_is_ancestor(self.repo, c3_sha, c1_sha))
        self.assertTrue(_is_ancestor(self.repo, c1_sha, c2_sha))
    
    def test_merge_base(self):
        """Should find common ancestor."""
        # Create diverged history
        #     c1
        #    /  \
        #   c2   c3
        tree = Tree(entries=[TreeEntry("100644", "file.txt", "a" * 40)])
        tree_sha = self.repo.store_object(tree)
        
        c1 = Commit(tree_sha=tree_sha, message="c1")
        c1_sha = self.repo.store_object(c1)
        
        c2 = Commit(tree_sha=tree_sha, message="c2", parent_sha=c1_sha)
        c2_sha = self.repo.store_object(c2)
        
        c3 = Commit(tree_sha=tree_sha, message="c3", parent_sha=c1_sha)
        c3_sha = self.repo.store_object(c3)
        
        from yourgit.cli import _get_merge_base
        
        base = _get_merge_base(self.repo, c2_sha, c3_sha)
        self.assertEqual(base, c1_sha)


class TestColors(unittest.TestCase):
    """Test color output functions."""
    
    def test_color_wrapping(self):
        """Colors should wrap text with ANSI codes."""
        from yourgit.colors import green, red, yellow, cyan, bold
        
        self.assertIn("\033[", green("test"))
        self.assertIn("\033[", red("test"))
        self.assertIn("\033[", yellow("test"))
        self.assertIn("\033[", cyan("test"))
        self.assertIn("\033[", bold("test"))
    
    def test_color_reset(self):
        """Colors should include reset code."""
        from yourgit.colors import green, Colors
        
        result = green("test")
        self.assertIn(Colors.RESET, result)
    
    def test_original_text_preserved(self):
        """Original text should be preserved in colored output."""
        from yourgit.colors import green
        
        result = green("hello")
        self.assertIn("hello", result)


if __name__ == "__main__":
    unittest.main()
