"""Tests for repository management."""

import unittest
import tempfile
import shutil
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yourgit.repository import Repository
from yourgit.objects import Blob, Tree, TreeEntry, Commit


class TestRepository(unittest.TestCase):
    """Test repository initialization and object storage."""
    
    def setUp(self):
        """Create a temporary directory for test repo."""
        self.test_dir = tempfile.mkdtemp()
        self.repo = Repository(self.test_dir)
    
    def tearDown(self):
        """Clean up test directory."""
        shutil.rmtree(self.test_dir)
    
    def test_init_creates_directories(self):
        """Init should create .yourgit folder structure."""
        self.repo.init()
        
        self.assertTrue(self.repo.git_dir.exists())
        self.assertTrue(self.repo.objects_dir.exists())
        self.assertTrue(self.repo.heads_dir.exists())
    
    def test_init_creates_head_file(self):
        """HEAD file should point to refs/heads/main."""
        self.repo.init()
        
        head_path = self.repo.git_dir / "HEAD"
        self.assertTrue(head_path.exists())
        
        with open(str(head_path), 'r') as f:
            content = f.read()
        self.assertIn("ref: refs/heads/main", content)
    
    def test_is_repo_detection(self):
        """Should detect if directory is a repo."""
        self.assertFalse(self.repo.is_repo)
        
        self.repo.init()
        self.assertTrue(self.repo.is_repo)
    
    def test_init_raises_if_already_initialized(self):
        """Should not allow double initialization."""
        self.repo.init()
        
        with self.assertRaises(Exception) as context:
            self.repo.init()
        self.assertIn("already initialized", str(context.exception))
    
    def test_store_and_get_blob(self):
        """Should store and retrieve blobs."""
        self.repo.init()
        
        blob = Blob(data=b"test content")
        sha = self.repo.store_object(blob)
        
        retrieved = self.repo.get_object(sha)
        self.assertIsInstance(retrieved, Blob)
        self.assertEqual(retrieved.data, b"test content")
    
    def test_store_and_get_tree(self):
        """Should store and retrieve trees."""
        self.repo.init()
        
        entry = TreeEntry(mode="100644", name="file.txt", sha="a" * 40)
        tree = Tree(entries=[entry])
        sha = self.repo.store_object(tree)
        
        retrieved = self.repo.get_object(sha)
        self.assertIsInstance(retrieved, Tree)
        self.assertEqual(len(retrieved.entries), 1)
    
    def test_store_and_get_commit(self):
        """Should store and retrieve commits."""
        self.repo.init()
        
        commit = Commit(tree_sha="a" * 40, message="test commit")
        sha = self.repo.store_object(commit)
        
        retrieved = self.repo.get_object(sha)
        self.assertIsInstance(retrieved, Commit)
        self.assertEqual(retrieved.message, "test commit")
    
    def test_branch_operations(self):
        """Should handle branch creation and listing."""
        self.repo.init()
        
        # Create a commit first
        commit = Commit(tree_sha="a" * 40, message="initial")
        sha = self.repo.store_object(commit)
        self.repo.update_ref("refs/heads/main", sha)
        
        # Create new branch
        self.repo.update_ref("refs/heads/feature", sha)
        
        branches = self.repo.get_branches()
        self.assertIn("main", branches)
        self.assertIn("feature", branches)
    
    def test_get_current_branch(self):
        """Should identify current branch from HEAD."""
        self.repo.init()
        
        branch = self.repo.get_current_branch()
        self.assertEqual(branch, "main")
    
    def test_head_sha(self):
        """Should return SHA of HEAD commit."""
        self.repo.init()
        
        # No commits yet
        self.assertIsNone(self.repo.get_head_sha())
        
        # Create a commit
        commit = Commit(tree_sha="a" * 40, message="first")
        sha = self.repo.store_object(commit)
        self.repo.update_ref("refs/heads/main", sha)
        
        self.assertEqual(self.repo.get_head_sha(), sha)


if __name__ == "__main__":
    unittest.main()
