#!/bin/bash
# ============================================================================
# Gmail AI Assistant - GitHub Push Script
# ============================================================================
# This script creates the GitHub repository and pushes the project.
# Run this on your local machine with GitHub credentials configured.

set -e

REPO_NAME="gmail-ai-assistant"
GITHUB_USER="garrettroi"
REPO_URL="https://github.com/$GITHUB_USER/$REPO_NAME"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo ""
echo "=============================================================================="
echo -e "${BLUE}Gmail AI Assistant - GitHub Push Script${NC}"
echo "=============================================================================="
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check dependencies
echo -e "${YELLOW}Checking dependencies...${NC}"
if ! command_exists git; then
    echo -e "${RED}Error: git is not installed${NC}"
    exit 1
fi

echo "  ✓ Git found"

# Check if gh CLI exists (preferred method)
GH_AVAILABLE=false
if command_exists gh; then
    echo "  ✓ GitHub CLI (gh) found"
    GH_AVAILABLE=true
    
    # Check if authenticated
    if gh auth status >/dev/null 2>&1; then
        echo "  ✓ GitHub CLI authenticated"
        GH_USER=$(gh api user --jq '.login' 2>/dev/null || echo "")
        if [ -n "$GH_USER" ]; then
            echo "  ✓ Logged in as: $GH_USER"
        fi
    else
        echo "  ⚠ GitHub CLI not authenticated. Run: gh auth login"
        GH_AVAILABLE=false
    fi
else
    echo "  ⚠ GitHub CLI (gh) not found. Will use git + curl method"
fi

echo ""

# Create GitHub Repository
echo -e "${YELLOW}Creating GitHub repository...${NC}"

if [ "$GH_AVAILABLE" = true ]; then
    # Use gh CLI
    if gh repo view "$GITHUB_USER/$REPO_NAME" >/dev/null 2>&1; then
        echo -e "${YELLOW}  Repository already exists, skipping creation...${NC}"
    else
        echo "  Creating repository via gh CLI..."
        gh repo create "$REPO_NAME"             --public             --description "AI-powered Gmail inbox manager with voice analysis, priority contacts, and workspace-aware context"             || { echo -e "${RED}Failed to create repository${NC}"; exit 1; }
        echo -e "${GREEN}  ✓ Repository created${NC}"
    fi
    
    CLONE_URL="https://github.com/$GITHUB_USER/$REPO_NAME.git"
else
    # Use curl with GITHUB_TOKEN
    if [ -z "$GITHUB_TOKEN" ]; then
        echo -e "${RED}Error: GITHUB_TOKEN not set${NC}"
        echo "  Set it with: export GITHUB_TOKEN=your_token_here"
        exit 1
    fi
    
    # Check if repo exists
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}"         -H "Authorization: token $GITHUB_TOKEN"         "https://api.github.com/repos/$GITHUB_USER/$REPO_NAME")
    
    if [ "$HTTP_STATUS" = "200" ]; then
        echo -e "${YELLOW}  Repository already exists, skipping creation...${NC}"
    elif [ "$HTTP_STATUS" = "404" ]; then
        echo "  Creating repository via GitHub API..."
        curl -s -X POST             -H "Authorization: token $GITHUB_TOKEN"             https://api.github.com/user/repos             -d "{
                \"name\": \"$REPO_NAME\",
                \"description\": \"AI-powered Gmail inbox manager with voice analysis, priority contacts, and workspace-aware context\",
                \"private\": false,
                \"auto_init\": true
            }" || { echo -e "${RED}Failed to create repository${NC}"; exit 1; }
        echo -e "${GREEN}  ✓ Repository created${NC}"
        sleep 2
    else
        echo -e "${RED}  Error checking repository: HTTP $HTTP_STATUS${NC}"
        exit 1
    fi
    
    CLONE_URL="https://$GITHUB_TOKEN@github.com/$GITHUB_USER/$REPO_NAME.git"
fi

echo ""

# Set up git remotes
echo -e "${YELLOW}Configuring git...${NC}"

# Check if remote exists
git remote get-url origin >/dev/null 2>&1 && git remote remove origin
git remote add origin "$CLONE_URL"
echo "  ✓ Remote added: $CLONE_URL"

# Pull existing content if repo was initialized with README
git pull origin main --rebase --allow-unrelated-histories 2>/dev/null || true
git pull origin master --rebase --allow-unrelated-histories 2>/dev/null || true

echo ""

# Add all files
echo -e "${YELLOW}Adding files to git...${NC}"
git add .
FILE_COUNT=$(git diff --cached --numstat | wc -l)
echo "  ✓ Added $FILE_COUNT file(s)"

# Check if there are changes
if git diff --cached --quiet; then
    echo -e "${YELLOW}No changes to commit${NC}"
    exit 0
fi

echo ""

# Commit
echo -e "${YELLOW}Committing...${NC}"
git commit -m "Initial commit: Gmail AI Assistant

Features:
- AI-powered voice analysis from sent emails
- Priority contact management (CEO to Normal)
- Dynamic response options with scenarios
- Workspace software context awareness
- Automated cron jobs for inbox management
- MCP server for AI assistant integration
- Dual deployment: Railway + AWS Lambda

~3,700 lines of Python, production-ready"
echo -e "${GREEN}  ✓ Committed${NC}"

echo ""

# Push
echo -e "${YELLOW}Pushing to GitHub...${NC}"
git branch -M main
git push -u origin main --force-with-lease || git push -u origin main
echo -e "${GREEN}  ✓ Pushed to $REPO_URL${NC}"

echo ""
echo "=============================================================================="
echo -e "${GREEN}SUCCESS!${NC} Project pushed to:"
echo -e "${BLUE}$REPO_URL${NC}"
echo "=============================================================================="
echo ""
echo "Next steps:"
echo "  1. Go to: $REPO_URL"
echo "  2. Set up GitHub Actions secrets if deploying via CI"
echo "  3. Follow README.md for deployment instructions"
echo ""
if [ "$GH_AVAILABLE" = true ]; then
    echo "To open the repo now:"
    echo "  gh repo view $GITHUB_USER/$REPO_NAME --web"
fi
echo ""
