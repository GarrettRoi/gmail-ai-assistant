#!/bin/bash
# Simple push script - run from gmail-ai-assistant directory

cd "$(dirname "$0")"

echo "Pushing Gmail AI Assistant to GitHub..."

# Ensure git is configured
git config user.name "Valentina" 2>/dev/null || true
git config user.email "valentina@distributed-cluster.ai" 2>/dev/null || true

# Add all files
git add .

# Check if GITHUB_TOKEN is set (needed for API creation)
if [ -z "$GITHUB_TOKEN" ]; then
    echo "Please set GITHUB_TOKEN environment variable"
    echo "Get one at: https://github.com/settings/tokens"
    exit 1
fi

# Create repo via API if it doesn't exist
curl -s -X POST     -H "Authorization: token $GITHUB_TOKEN"     -H "Accept: application/vnd.github.v3+json"     https://api.github.com/user/repos     -d '{
        "name": "gmail-ai-assistant",
        "description": "AI-powered Gmail inbox manager with voice analysis and workspace context",
        "private": false,
        "auto_init": true
    }' 2>/dev/null

# Configure remote
git remote remove origin 2>/dev/null || true
git remote add origin "https://$GITHUB_TOKEN@github.com/garrettroi/gmail-ai-assistant.git"

# Commit and push
git commit -m "Initial commit: Gmail AI Assistant with voice analysis, priority contacts, and workspace context"
git branch -M main
git push -u origin main --force

echo "Done! Repository at: https://github.com/garrettroi/gmail-ai-assistant"
