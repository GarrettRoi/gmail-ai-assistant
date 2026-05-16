#!/bin/bash
# Gmail AI Assistant Setup Script

set -e

echo "Setting up Gmail AI Assistant..."

# Create directories
mkdir -p data
mkdir -p credentials
mkdir -p logs

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Copy .env.example if .env doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "WARNING: Please edit .env and add your API keys before running!"
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Add your OpenAI API key to .env"
echo "  2. Set up Gmail credentials (see README.md)"
echo "  3. Run: source .venv/bin/activate && python -m src.gmail_ai_assistant.main"
