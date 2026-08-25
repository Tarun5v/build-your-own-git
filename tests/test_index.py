"""Tests for staging area (index) management."""

import unittest
import tempfile
import shutil
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yourgit.index import Index, IndexEntry


class TestIndex(unittest.TestCase):
    """Test staging area operations."""
    
    def setUp(self):
        """Create temp directory for tests."""
        self.test_dir = tempfile.mkdtemp()
        self.index_path = os.path.join(self.test_dir, ".yourgit")
        os.makedirs(self.index_path)
        self.index = Index(self.index_path)
    
    def tearDown(self):
        """Clean up."""
        shutil.rmtree(self.test_dir)
    
    def test_empty_index(self):
        """New index should be empty."""
        self.assertEqual(len(self.index.get_entries()), 0)
    
    def test_add_entry(self):
        """Should add entries to index."""
        self.index.add("file.txt", "a" * 40, 100)
        
        entries = self.index.get_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].path, "file.txt")
    
    def test_add_multiple_entries(self):
        """Should handle multiple staged files."""
        self.index.add("a.txt", "a" * 40, 50)
        self.index.add("b.txt", "b" * 40, 75)
        
        self.assertEqual(len(self.index.get_entries()), 2)
    
    def test_add_updates_existing(self):
        """Adding same file again should update, not duplicate."""
        self.index.add("file.txt", "a" * 40, 100)
        self.index.add("file.txt", "b" * 40, 150)
        
        entries = self.index.get_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].sha, "b" * 40)
    
    def test_remove_entry(self):
        """Should remove entries from index."""
        self.index.add("file.txt", "a" * 40, 100)
        self.index.remove("file.txt")
        
        self.assertEqual(len(self.index.get_entries()), 0)
    
    def test_persistence(self):
        """Index should save and load correctly."""
        self.index.add("persistent.txt", "c" * 40, 200)
        self.index.save()
        
        # Create new index instance (simulates loading from disk)
        new_index = Index(self.index_path)
        
        self.assertEqual(len(new_index.get_entries()), 1)
        self.assertEqual(new_index.get_entries()[0].path, "persistent.txt")
    
    def test_get_entry(self):
        """Should retrieve specific entries by path."""
        self.index.add("target.txt", "d" * 40, 50)
        
        entry = self.index.get_entry("target.txt")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.sha, "d" * 40)
        
        missing = self.index.get_entry("nope.txt")
        self.assertIsNone(missing)
    
    def test_has_changes(self):
        """Should detect if file has changed since staging."""
        self.index.add("file.txt", "a" * 40, 100)
        
        # Same SHA = no changes
        self.assertFalse(self.index.has_changes("file.txt", "a" * 40))
        
        # Different SHA = changes detected
        self.assertTrue(self.index.has_changes("file.txt", "b" * 40))
        
        # Not staged = always shows as change
        self.assertTrue(self.index.has_changes("unstaged.txt", "x" * 40))
    
    def test_clear(self):
        """Should clear all entries."""
        self.index.add("a.txt", "a" * 40, 50)
        self.index.add("b.txt", "b" * 40, 75)
        
        self.index.clear()
        self.assertEqual(len(self.index.get_entries()), 0)


class TestIndexEntry(unittest.TestCase):
    """Test index entry serialization."""
    
    def test_serialization(self):
        """Entries should serialize to correct format."""
        entry = IndexEntry("file.txt", "abc123", 100)
        serialized = entry.serialize()
        
        self.assertIn(b"abc123", serialized)
        self.assertIn(b"file.txt", serialized)
    
    def test_roundtrip(self):
        """Deserializing should restore entry data."""
        original = IndexEntry("test.py", "def456", 256)
        serialized = original.serialize()
        
        restored = IndexEntry.deserialize(serialized.decode())
        self.assertEqual(original.path, restored.path)
        self.assertEqual(original.sha, restored.sha)
        self.assertEqual(original.size, restored.size)


if __name__ == "__main__":
    unittest.main()
