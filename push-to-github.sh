#!/bin/bash
# Push script for garrettroi/gmail-ai-assistant

REPO_URL="https://github.com/garrettroi/gmail-ai-assistant"

echo "Pushing to $REPO_URL"

# Check if it's already a git repo
if [ ! -d ".git" ]; then
    echo "Initializing git repository..."
    git init
    git remote add origin $REPO_URL
fi

# Add all files
git add .

# Check if there are changes to commit
if git diff --cached --quiet; then
    echo "No changes to commit"
    exit 0
fi

# Commit with timestamp
COMMIT_MSG="Initial commit: Gmail AI Assistant - $(date '+%Y-%m-%d %H:%M:%S')"
git commit -m "$COMMIT_MSG"

# Push to main branch
git push -u origin main || git push origin HEAD:main

echo "Successfully pushed to $REPO_URL"
