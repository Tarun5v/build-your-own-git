"""Tests for object types (Blob, Tree, Commit)."""

import unittest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yourgit.objects import Blob, Tree, TreeEntry, Commit


class TestBlob(unittest.TestCase):
    """Test blob object creation and serialization."""
    
    def test_blob_creation(self):
        """Blobs should hash their content correctly."""
        blob = Blob(data=b"hello world")
        self.assertEqual(len(blob.sha), 40)  # SHA-1 produces 40 hex chars
    
    def test_blob_same_content_same_hash(self):
        """Two blobs with same content should have same hash."""
        blob1 = Blob(data=b"same content")
        blob2 = Blob(data=b"same content")
        self.assertEqual(blob1.sha, blob2.sha)
    
    def test_blob_different_content_different_hash(self):
        """Different content produces different hash."""
        blob1 = Blob(data=b"content A")
        blob2 = Blob(data=b"content B")
        self.assertNotEqual(blob1.sha, blob2.sha)
    
    def test_blob_serialization(self):
        """Blob serialization should produce correct format."""
        blob = Blob(data=b"test data")
        serialized = blob.serialize()
        
        # Should start with 'blob '
        self.assertTrue(serialized.startswith(b"blob "))
        
        # Should contain null byte separator
        self.assertIn(b'\0', serialized)
    
    def test_blob_roundtrip(self):
        """Deserializing a serialized blob should give back original content."""
        original = Blob(data=b"round trip test")
        serialized = original.serialize()
        restored = Blob.deserialize(serialized)
        
        self.assertEqual(original.data, restored.data)
        self.assertEqual(original.sha, restored.sha)


class TestTree(unittest.TestCase):
    """Test tree object creation and serialization."""
    
    def test_tree_creation(self):
        """Trees should be created with entries."""
        entry = TreeEntry(mode="100644", name="file.txt", sha="a" * 40)
        tree = Tree(entries=[entry])
        
        self.assertEqual(len(tree.entries), 1)
        self.assertEqual(tree.entries[0].name, "file.txt")
    
    def test_tree_sha_depends_on_entries(self):
        """Different entries should produce different tree SHA."""
        entry1 = TreeEntry(mode="100644", name="a.txt", sha="a" * 40)
        entry2 = TreeEntry(mode="100644", name="b.txt", sha="a" * 40)
        
        tree1 = Tree(entries=[entry1])
        tree2 = Tree(entries=[entry2])
        
        self.assertNotEqual(tree1.sha, tree2.sha)
    
    def test_tree_get_entry(self):
        """Should be able to find entries by name."""
        entry = TreeEntry(mode="100644", name="test.txt", sha="b" * 40)
        tree = Tree(entries=[entry])
        
        found = tree.get_entry("test.txt")
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "test.txt")
        
        not_found = tree.get_entry("missing.txt")
        self.assertIsNone(not_found)


class TestCommit(unittest.TestCase):
    """Test commit object creation and serialization."""
    
    def test_commit_creation(self):
        """Commits should store tree SHA, message, and author."""
        commit = Commit(
            tree_sha="a" * 40,
            message="test commit",
            author="Test User <test@example.com>"
        )
        
        self.assertEqual(commit.tree_sha, "a" * 40)
        self.assertEqual(commit.message, "test commit")
    
    def test_commit_serialization(self):
        """Commit serialization should include all required fields."""
        commit = Commit(
            tree_sha="a" * 40,
            message="my commit",
            author="Dev <dev@test.com>",
            timestamp=1234567890
        )
        
        serialized = commit.serialize()
        self.assertTrue(serialized.startswith(b"commit "))
        self.assertIn(b"tree aaaa", serialized)
        self.assertIn(b"my commit", serialized)
    
    def test_commit_with_parent(self):
        """Commits should track parent commits."""
        commit = Commit(
            tree_sha="a" * 40,
            message="child commit",
            parent_sha="b" * 40
        )
        
        serialized = commit.serialize()
        self.assertIn(b"parent bbbb", serialized)
    
    def test_commit_roundtrip(self):
        """Deserializing should restore commit data."""
        original = Commit(
            tree_sha="a" * 40,
            message="roundtrip commit",
            author="Test <test@test.com>",
            timestamp=1234567890,
            parent_sha="b" * 40
        )
        
        serialized = original.serialize()
        restored = Commit.deserialize(serialized)
        
        self.assertEqual(original.tree_sha, restored.tree_sha)
        self.assertEqual(original.message, restored.message)
        self.assertEqual(original.author, restored.author)
        self.assertEqual(original.timestamp, restored.timestamp)
        self.assertEqual(original.parent_sha, restored.parent_sha)


if __name__ == "__main__":
    unittest.main()
