"""AWS Lambda handler for Gmail AI Assistant"""

from mangum import Mangum
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Set environment for Lambda
os.environ["ENVIRONMENT"] = "lambda"

from gmail_ai_assistant.main import app

# Create Lambda handler
handler = Mangum(app, lifespan="off")
