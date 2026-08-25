[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub stars](https://img.shields.io/github/stars/Tarun5v/build-your-own-git?style=social)](https://github.com/Tarun5v/build-your-own-git/stargazers)
[![CI](https://github.com/Tarun5v/build-your-own-git/actions/workflows/ci.yml/badge.svg)](https://github.com/Tarun5v/build-your-own-git/actions/workflows/ci.yml)

# Build Your Own Git

A simplified version control system built from scratch in Python. No external libraries — just Python's standard library. Implements the core Git object model (blobs, trees, commits) with SHA-1 hashing, compression, staging area, branching, merging, stashing, and more.

## Demo

![Demo](demo.gif)

Initialize a repository, stage files, commit changes, create branches, merge, tag, and stash — all from the command line with colorized output.

## What I Learned

After building this, here are the key insights that surprised me:

1. **Git is just objects and refs** - Seriously, that's it. Blobs store file content, trees store directory structure, and commits tie it all together. Everything else (branches, tags, remotes) is just pointers to these objects.

2. **SHA-1 hashing is everywhere** - Git uses SHA-1 not just for integrity, but as the primary way to address and store objects. Same content always produces the same hash.

3. **The staging area is just a list** - I thought the index was some complex data structure. It's literally a file with lines like `<sha> <size> <filepath>`. That's it.

4. **Branches are not copies** - A branch is just a 40-character file containing a commit SHA. Switching branches just updates HEAD and restores the working directory. Mind blown.

5. **Compression is simple** - Python's `zlib` does the heavy lifting. Git objects are just zlib-compressed strings with a header.

6. **Merge is the hardest part** - Fast-forward is easy (just move the pointer), but three-way merge requires finding the common ancestor and combining changes from both branches. Conflicts happen when both branches modify the same file.

7. **Stash is just temporary commits** - When you stash, you're creating a commit object that captures the current state. The stash is just a stack of these commits.

8. **Tags are the simplest feature** - A tag is literally just a file containing a SHA hash. That's it. No special logic needed.

9. **Color output makes CLI tools feel professional** - Adding ANSI escape codes for colors transformed the output from plain text to something that actually looks like a real tool.

## Technical Challenges

This wasn't easy. Here's what I struggled with:

- **SHA-1 hashing**: I kept getting the serialization format wrong. The header format (`blob <size>\0`) had to be exact, or the hash wouldn't match. Spent hours debugging this.

- **Tree objects**: Understanding how trees map filenames to blobs took a while. The fact that tree entries use raw binary SHA (not hex) added extra confusion.

- **The index**: I initially tried to make the staging area too complex. Turns out a simple text file works fine. The hard part was figuring out what "staged" actually means.

- **Compression**: I didn't realize Git uses zlib compression until I started reading the source. Getting the decompression to work correctly took some trial and error.

- **Checkout**: Restoring a working directory from a tree object is non-trivial. You have to recursively traverse the tree and recreate all files.

- **Merge conflicts**: Detecting when both branches modified the same file was tricky. Had to track which files changed in each branch and compare them.

- **Stash management**: Deciding how to store stashes (as commit objects) and implementing the stack behavior took some thought.

- **Fast-forward vs three-way merge**: Figuring out when to fast-forward (current is ancestor of target) vs when to do a three-way merge (branches diverged) was confusing at first.

## How It Works

### The Object Model

Everything in Git is an object stored by its SHA-1 hash:

- **Blob**: Stores file content. Same content = same blob, regardless of filename.
- **Tree**: Maps filenames to blobs. Like a directory listing.
- **Commit**: Points to a tree (your project's state), has a message, author, timestamp, and parent commit(s).

### Storage

Objects are stored compressed in `.yourgit/objects/`:

```
.yourgit/
    objects/
        ab/
            cdef123...  (file named by SHA)
```

First 2 chars of SHA = directory, rest = filename. This prevents too many files in one folder.

### The Index (Staging Area)

The index sits between your working directory and the repository. When you run `yourgit add`, it:
1. Reads the file
2. Creates a blob
3. Adds the blob's SHA to the index

Then `yourgit commit` takes everything in the index and creates a tree + commit object.

## Installation

No installation needed! Just Python 3.8+.

```bash
# Clone the repo
git clone https://github.com/Tarun5v/build-your-own-git.git
cd build-your-own-git

# Run YourGit
python3 main.py init
```

## Commands Implemented

| Command | Description | How It Works |
|---------|-------------|--------------|
| `init` | Initialize a new repository | Creates `.yourgit/` folder with HEAD, objects, refs |
| `add` | Stage files for commit | Reads file, creates blob, records SHA in index |
| `commit` | Record staged changes | Builds tree from index, creates commit object, updates branch pointer |
| `log` | View commit history | Walks parent commit chain from HEAD |
| `status` | Show working tree status | Compares index entries against working directory |
| `diff` | Show changes between versions | LCS-based line comparison between file versions |
| `branch` | Create, list, delete branches | Branches are files in `.yourgit/refs/heads/` containing commit SHA |
| `checkout` | Switch between branches/commits | Updates HEAD, restores working directory from tree |
| `merge` | Merge a branch into current | Fast-forward or three-way merge with conflict detection |
| `tag` | Create, list, delete tags | Tags are files in `.yourgit/refs/tags/` containing commit SHA |
| `stash` | Save/restore uncommitted changes | Stashes are commit objects stored in `.yourgit/stash` |

## Usage

### Initialize a repository

```bash
python3 main.py init
```

This creates a `.yourgit/` folder with all the infrastructure.

### Add files to staging

```bash
python3 main.py add file1.txt file2.txt
```

### Commit

```bash
python3 main.py commit -m "my first commit"
```

### View log

```bash
python3 main.py log
```

### Check status

```bash
python3 main.py status
```

### See differences

```bash
python3 main.py diff
```

### Branches

```bash
# Create a branch
python3 main.py branch feature-x

# List branches
python3 main.py branch

# Delete a branch
python3 main.py branch -d feature-x
```

### Switch branches

```bash
python3 main.py checkout feature-x
```

### Merge branches

```bash
# Switch to the branch you want to merge into
python3 main.py checkout main

# Merge the feature branch
python3 main.py merge feature-x
```

### Tags

```bash
# Create a tag
python3 main.py tag v1.0

# List tags
python3 main.py tag

# Delete a tag
python3 main.py tag -d v1.0
```

### Stash

```bash
# Save current changes
python3 main.py stash

# List stashes
python3 main.py stash list

# Apply most recent stash
python3 main.py stash pop

# Drop a stash
python3 main.py stash drop
```

## Results

### Commands Implemented

| Command | Description | Status |
|---------|-------------|--------|
| `init` | Initialize a new repository | Working |
| `add` | Stage files for commit | Working |
| `commit` | Record staged changes | Working |
| `log` | View commit history | Working |
| `status` | Show working tree status | Working |
| `diff` | Show changes between versions | Working |
| `branch` | Create, list, delete branches | Working |
| `checkout` | Switch between branches/commits | Working |

### How It Compares to Real Git

| Feature | YourGit | Real Git |
|---------|---------|----------|
| Object storage | SHA-1 + zlib | SHA-1/SHA-256 + zlib + packfiles |
| Staging area | Simple text file | Complex binary index |
| Branching | File pointers | File pointers + reflog |
| Merging | Fast-forward + three-way | Three-way merge, rebase, cherry-pick |
| Tags | Lightweight tags | Lightweight + annotated tags |
| Stash | Simple stack | Complex reflog-based stash |
| Remotes | Not implemented | Full network support |
| Performance | Fine for small repos | Optimized for millions of files |

**The core concepts are the same.** If you understand blobs, trees, and commits, you understand how Git stores data. This project just strips away the complexity to show you the fundamentals.

### What's Missing

Real Git has a lot more than this:

- **Packfiles**: Git compresses objects into pack files for efficiency
- **Delta compression**: Stores only differences between similar objects
- **Reflog**: Tracks reference changes over time
- **Stash**: Temporary storage for uncommitted changes
- **Remote repos**: Network operations
- **Merge strategies**: Three-way merge, rebase, etc.
- **Index v2**: Real Git's index is much more complex
- **Conflict resolution**: Manual merge conflict handling

But honestly? You don't need to understand all that to use Git effectively. The core model is what matters.

## Testing

```bash
python3 -m pytest tests/ -v
```

Or run specific tests:

```bash
python3 -m unittest tests.test_objects
python3 -m unittest tests.test_repository
python3 -m unittest tests.test_index
python3 -m unittest tests.test_new_commands
```

All 49 tests should pass. The test suite covers:
- Blob, Tree, and Commit serialization/deserialization
- Repository initialization and object storage
- Index operations (add, remove, persistence)
- Branch management
- Tag operations
- Stash save/pop/list/drop
- Merge (fast-forward, ancestor detection, merge base)
- Color output

## Project Structure

```
build-your-own-git/
├── yourgit/
│   ├── __init__.py        # Package init
│   ├── cli.py             # Command line interface (argparse)
│   ├── objects.py         # Blob, Tree, Commit classes with SHA-1 hashing
│   ├── repository.py      # Repo initialization and object storage
│   ├── index.py           # Staging area management
│   ├── diff.py            # Difference calculation (LCS algorithm)
│   ├── stash.py           # Stash management
│   ├── colors.py          # ANSI color codes for terminal output
│   └── utils.py           # Hashing, compression, file helpers
├── tests/
│   ├── test_objects.py    # Object serialization tests
│   ├── test_repository.py # Repository operations tests
│   ├── test_index.py      # Staging area tests
│   └── test_new_commands.py # Tag, stash, merge, color tests
├── main.py               # Entry point
├── requirements.txt      # No external dependencies
├── LICENSE               # MIT License
├── .github/workflows/    # GitHub Actions CI
│   └── ci.yml
└── README.md
```

## Resources

These helped me understand Git internals:

- [Git Internals (Pro Git Book)](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) - Best resource for understanding Git's object model
- [Git Plumbing Commands](https://git-scm.com/docs/git-plumbing) - Low-level commands for inspecting Git internals
- [How Git Stores Objects](https://blog.jcoglan.com/2017/03/22/how-git-stores-objects/) - Great visual explanation

## License

MIT - see [LICENSE](LICENSE) for details.
