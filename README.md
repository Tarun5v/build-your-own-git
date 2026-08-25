[![Python 3.6+](https://img.shields.io/badge/python-3.6+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/Tarun5v/build-your-own-git.svg)](https://github.com/Tarun5v/build-your-own-git/stargazers)
[![CI](https://github.com/Tarun5v/build-your-own-git/actions/workflows/ci.yml/badge.svg)](https://github.com/Tarun5v/build-your-own-git/actions/workflows/ci.yml)

# Build Your Own Git

A simplified version control system built from scratch in Python. No external libraries - just Python's standard library.

![Demo](assets/demo.gif)

## Why I Built This

I've been using Git for years, but I never really understood how it works. I'd type `git add`, `git commit`, and hope for the best. When things broke, I'd Google solutions without understanding what was happening under the hood.

I wanted to change that. Instead of just using Git, I wanted to *build* it. Not the full thing - just enough to understand the core concepts. This project is the result of that exploration.

If you've ever wondered how Git actually stores your files, or why `git add` is necessary before `git commit`, this project is for you.

## What I Learned

After building this, here are the key insights that surprised me:

1. **Git is just objects and refs** - Seriously, that's it. Blobs store file content, trees store directory structure, and commits tie it all together. Everything else (branches, tags, remotes) is just pointers to these objects.

2. **SHA-1 hashing is everywhere** - Git uses SHA-1 not just for integrity, but as the primary way to address and store objects. Same content always produces the same hash.

3. **The staging area is just a list** - I thought the index was some complex data structure. It's literally a file with lines like `<sha> <size> <filepath>`. That's it.

4. **Branches are not copies** - A branch is just a 40-character file containing a commit SHA. Switching branches just updates HEAD and restores the working directory. Mind blown.

5. **Compression is simple** - Python's `zlib` does the heavy lifting. Git objects are just zlib-compressed strings with a header.

## Technical Challenges

This wasn't easy. Here's what I struggled with:

- **SHA-1 hashing**: I kept getting the serialization format wrong. The header format (`blob <size>\0`) had to be exact, or the hash wouldn't match. Spent hours debugging this.

- **Tree objects**: Understanding how trees map filenames to blobs took a while. The fact that tree entries use raw binary SHA (not hex) added extra confusion.

- **The index**: I initially tried to make the staging area too complex. Turns out a simple text file works fine. The hard part was figuring out what "staged" actually means.

- **Compression**: I didn't realize Git uses zlib compression until I started reading the source. Getting the decompression to work correctly took some trial and error.

- **Checkout**: Restoring a working directory from a tree object is non-trivial. You have to recursively traverse the tree and recreate all files.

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

No installation needed! Just Python 3.6+.

```bash
# Clone the repo
git clone https://github.com/Tarun5v/build-your-own-git.git
cd build-your-own-git

# Run YourGit
python main.py init
```

## Usage

### Initialize a repository

```bash
python main.py init
```

This creates a `.yourgit/` folder with all the infrastructure.

### Add files to staging

```bash
python main.py add file1.txt file2.txt
```

### Commit

```bash
python main.py commit -m "my first commit"
```

### View log

```bash
python main.py log
```

### Check status

```bash
python main.py status
```

### See differences

```bash
python main.py diff
```

### Branches

```bash
# Create a branch
python main.py branch feature-x

# List branches
python main.py branch

# Delete a branch
python main.py branch -d feature-x
```

### Switch branches

```bash
python main.py checkout feature-x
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
| Merging | Not implemented | Three-way merge, rebase |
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
python -m pytest tests/
```

Or run specific tests:

```bash
python -m unittest tests.test_objects
python -m unittest tests.test_repository
python -m unittest tests.test_index
```

## Project Structure

```
build-your-own-git/
    yourgit/
        __init__.py        # Package init
        cli.py             # Command line interface
        objects.py         # Blob, Tree, Commit classes
        repository.py      # Repo management and object storage
        index.py           # Staging area
        diff.py            # Difference calculation
        utils.py           # Hashing and compression helpers
    tests/
        test_objects.py    # Object tests
        test_repository.py # Repository tests
        test_index.py      # Index tests
    main.py               # Entry point
    requirements.txt      # No external deps
    README.md             # This file
```

## Resources

These helped me understand Git internals:

- [Git Internals (Pro Git Book)](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) - Best resource for understanding Git's object model
- [Git Plumbing Commands](https://git-scm.com/docs/git-plumbing) - Low-level commands for inspecting Git internals
- [How Git Stores Objects](https://blog.jcoglan.com/2017/03/22/how-git-stores-objects/) - Great visual explanation

## License

MIT - see [LICENSE](LICENSE) for details.
