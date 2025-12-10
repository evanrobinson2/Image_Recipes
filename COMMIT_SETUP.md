# Initial Git Setup & Commit Guide

## Step 1: Initialize Git Repository

```bash
cd /Users/evanrobinson/Image_Recipes
git init
```

## Step 2: Verify .gitignore is Working

```bash
# Check that sensitive files are ignored
git status
# Should NOT show: .env, venv/, logs/, static/generated/
```

## Step 3: Initial Commit

```bash
# Stage all files (respects .gitignore)
git add .

# Review what will be committed
git status

# Make initial commit
git commit -m "Initial commit: Flask backend + Swift iPad app

Features:
- Flask server with mDNS (abbiesworld.local:80)
- SwiftUI iPad app with image loading/caching
- Ingredient carousels with server-served images
- Recipe slot system
- Image generation API integration
- Landscape-only orientation
- iPadOS 18.5 deployment target"
```

## Step 4: Create Main Branch (if needed)

```bash
git branch -M main
```

## Step 5: Set Up Remote (if using GitHub/GitLab)

```bash
# Only if you have a remote repository
git remote add origin <your-repo-url>
git push -u origin main
```

## Step 6: Create Feature Branches

```bash
# Create branches for parallel development
git checkout -b feature/sse-streaming
git checkout -b feature/preview-images
git checkout -b feature/drag-and-drop
git checkout -b feature/settings-view

# List all branches
git branch -a
```

## Step 7: Switch Between Branches

```bash
# Switch to a feature branch
git checkout feature/sse-streaming

# Work, commit, push
git add .
git commit -m "Work description"
git push -u origin feature/sse-streaming

# Switch back to main
git checkout main
```

## For Multiple Agents

**Each agent should:**
1. `git checkout main`
2. `git pull` (if remote exists)
3. `git checkout -b feature/their-assigned-feature`
4. Work and commit on their branch
5. Push their branch: `git push -u origin feature/their-feature`

**No conflicts** if each agent works on different files/features!
