
# Push Instructions for Garrett

## Method 1: Using GitHub CLI (Easiest)

```bash
# Install gh if not already installed
# https://github.com/cli/cli#installation

cd /path/to/gmail-ai-assistant

# Login
gh auth login

# Create repo and push
gh repo create gmail-ai-assistant --public --source=. --remote=origin --push
```

## Method 2: Using GitHub Token

```bash
cd /path/to/gmail-ai-assistant

# Set your token
export GITHUB_TOKEN=ghp_your_token_here

# Get token from: https://github.com/settings/tokens
# Needs "repo" permissions

# Run the automated script
./push.sh
```

## Method 3: Manual Web + Git

1. Go to https://github.com/new
2. Name: `gmail-ai-assistant`
3. Description: `AI-powered Gmail inbox manager...`
4. Make it Public
5. Do NOT initialize with README (we already have one)
6. Create repository

Then:
```bash
cd /path/to/gmail-ai-assistant
git remote add origin https://github.com/garrettroi/gmail-ai-assistant.git
git branch -M main
git push -u origin main
```

## Post-Push Setup

After pushing, connect to deployment:

### Railway:
1. Go to https://railway.app/new
2. Select "Deploy from GitHub repo"
3. Choose `garrettroi/gmail-ai-assistant`
4. Add environment variables
5. Deploy!
