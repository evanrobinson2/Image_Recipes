# Parallel Development with Multiple Agents - Guide

## Pre-Commit Safety Check ✅

**Verified:**
- ✅ `.env` is in `.gitignore` (API keys safe)
- ✅ `venv/` is ignored (dependencies safe)
- ✅ `logs/` is ignored (log files safe)
- ✅ `static/generated/` is ignored (generated images safe)

## Step-by-Step: Commit & Branch Setup

### 1. Check Current Status
```bash
cd /Users/evanrobinson/Image_Recipes
git status
```

### 2. Review What Will Be Committed
```bash
git diff --staged  # If you've already staged
git diff           # To see unstaged changes
```

### 3. Stage Your Changes
```bash
# Option A: Stage everything (if you're ready)
git add .

# Option B: Stage specific files/directories
git add "My First Swift/"
git add src/
git add start.sh
# etc.
```

### 4. Commit Current Work
```bash
git commit -m "Add Swift iPad app with image loading and caching

- Implemented SwiftUI app matching Figma design
- Added image caching system (memory + disk)
- Integrated Flask backend API client
- Added ingredient image loading from server
- Configured for iPadOS 18.5, landscape-only
- Set up mDNS support (abbiesworld.local:80)"
```

### 5. Create Feature Branches for Parallel Work

**Branch Strategy:**
- `main` - stable, working code
- `feature/[feature-name]` - individual features
- Each agent works on separate feature branch

**Example branches:**
```bash
# Create and switch to feature branch
git checkout -b feature/sse-streaming
# Work on SSE implementation

# Or for another agent:
git checkout -b feature/drag-and-drop
# Work on drag & drop

# Or:
git checkout -b feature/settings-view
# Work on settings UI
```

### 6. Push Main Branch First
```bash
git push origin main
```

### 7. Push Feature Branches
```bash
# After creating feature branch and making commits
git push -u origin feature/sse-streaming
```

## Working with Multiple Agents

### For Each Agent:

**1. Start Fresh:**
```bash
git checkout main
git pull origin main
git checkout -b feature/their-feature-name
```

**2. Work on Feature:**
- Make commits as you go
- Push to feature branch regularly
- Keep feature branch up to date with main

**3. Update from Main:**
```bash
git checkout feature/their-feature-name
git merge main  # or: git rebase main
```

**4. When Feature is Done:**
```bash
# Push final version
git push origin feature/their-feature-name

# Then create PR or merge:
git checkout main
git merge feature/their-feature-name
git push origin main
```

## Recommended Feature Branches

Based on NEXT_STEPS.md:

1. `feature/sse-streaming` - Real-time image generation progress
2. `feature/preview-images` - Load and display generated images
3. `feature/history-thumbnails` - Show actual image thumbnails
4. `feature/drag-and-drop` - Drag ingredients to slots
5. `feature/settings-view` - Settings UI with cache management
6. `feature/image-generation-status` - Detailed status during generation

## Conflict Resolution

**If conflicts occur:**
1. `git status` - see conflicted files
2. Open conflicted files, look for `<<<<<<<`, `=======`, `>>>>>>>`
3. Resolve manually or use merge tool
4. `git add [resolved-files]`
5. `git commit` (or continue rebase)

## Best Practices

- **Small, frequent commits** - easier to merge
- **Descriptive commit messages** - helps other agents understand
- **Pull before push** - always update from main first
- **One feature per branch** - keeps branches focused
- **Test before merging** - ensure feature works on its own

## Quick Reference

```bash
# Create feature branch
git checkout -b feature/name

# Commit changes
git add .
git commit -m "Description"

# Push to remote
git push -u origin feature/name

# Update from main
git checkout main
git pull
git checkout feature/name
git merge main

# Merge feature to main
git checkout main
git merge feature/name
git push origin main
```
