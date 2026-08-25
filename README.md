# Build Your Own Git

A simplified version control system built from scratch in Python. No external libraries - just Python's standard library.

## What I Learned

I always wondered how Git actually works under the hood. Turns out, it's simpler than I thought. Git is basically just three things:

1. **Objects** - blobs (file content), trees (directories), and commits (snapshots)
2. **A staging area** - tracks what's ready to be committed
3. **Refs** - branch pointers (literally just files containing SHA hashes)

That's it. Everything else is built on top of this.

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

## How This Compares to Real Git

This is a *simplified* version. Here's what real Git does that this doesn't:

- **Packfiles**: Git compresses objects into pack files for efficiency
- **Delta compression**: Stores only differences between similar objects
- **Reflog**: Tracks reference changes over time
- **Stash**: Temporary storage for uncommitted changes
- **Remote repos**: Network operations
- **Merge strategies**: Three-way merge, rebase, etc.
- **Index v2**: Real Git's index is much more complex

But the core concept is the same. If you understand blobs, trees, and commits, you understand how Git stores data.

## Resources

- [Git Internals (Pro Git Book)](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)
- [Git Plumbing Commands](https://git-scm.com/docs/git-plumbing)

## License

MIT
