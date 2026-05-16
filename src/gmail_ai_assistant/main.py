"""Gmail AI Assistant - Main Application Entry Point

Intelligent Gmail inbox management with voice analysis, priority contacts, 
and workspace-aware context for AI-powered email handling.
"""

import os
import asyncio
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from gmail_ai_assistant.services.gmail_service import GmailService
from gmail_ai_assistant.services.voice_analyzer import VoiceAnalyzer
from gmail_ai_assistant.services.context_manager import ContextManager
from gmail_ai_assistant.services.priority_manager import PriorityManager
from gmail_ai_assistant.services.draft_generator import DraftGenerator
from gmail_ai_assistant.services.cron_scheduler import CronScheduler
from gmail_ai_assistant.api.routes import router
from gmail_ai_assistant.mcp.server import MCPServer

# Load configuration
from gmail_ai_assistant.config import settings

# Global service instances
gmail_service: Optional[GmailService] = None
voice_analyzer: Optional[VoiceAnalyzer] = None
context_manager: Optional[ContextManager] = None
priority_manager: Optional[PriorityManager] = None
draft_generator: Optional[DraftGenerator] = None
cron_scheduler: Optional[CronScheduler] = None
mcp_server: Optional[MCPServer] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - handles startup and shutdown"""
    global gmail_service, voice_analyzer, context_manager
    global priority_manager, draft_generator, cron_scheduler, mcp_server
    
    # Startup
    print("🚀 Starting Gmail AI Assistant...")
    
    # Initialize services
    gmail_service = GmailService(
        credentials_path=settings.GMAIL_CREDENTIALS_PATH,
        token_path=settings.GMAIL_TOKEN_PATH
    )
    
    voice_analyzer = VoiceAnalyzer(
        openai_api_key=settings.OPENAI_API_KEY
    )
    
    context_manager = ContextManager(
        context_file_path=settings.CONTEXT_FILE_PATH
    )
    
    priority_manager = PriorityManager(
        config_path=settings.PRIORITY_CONFIG_PATH
    )
    
    draft_generator = DraftGenerator(
        voice_analyzer=voice_analyzer,
        context_manager=context_manager,
        priority_manager=priority_manager
    )
    
    # Initialize and start MCP server
    mcp_server = MCPServer(
        gmail_service=gmail_service,
        voice_analyzer=voice_analyzer,
        context_manager=context_manager,
        priority_manager=priority_manager,
        draft_generator=draft_generator
    )
    
    # Initialize cron scheduler
    cron_scheduler = CronScheduler(
        gmail_service=gmail_service,
        voice_analyzer=voice_analyzer,
        draft_generator=draft_generator,
        priority_manager=priority_manager
    )
    
    # Load persisted state
    await context_manager.load()
    priority_manager.load()
    voice_analyzer.load_voice_profile()
    
    # Start cron scheduler
    cron_scheduler.start()
    
    # Run daily voice analysis of sent emails
    asyncio.create_task(voice_analyzer.schedule_daily_analysis(gmail_service))
    
    print("✅ Gmail AI Assistant is ready!")
    
    yield
    
    # Shutdown
    print("👋 Shutting down...")
    cron_scheduler.stop()
    await context_manager.save()


# Create FastAPI app
app = FastAPI(
    title="Gmail AI Assistant",
    description="AI-powered Gmail inbox management with voice analysis and context awareness",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "service": "Gmail AI Assistant",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "mcp_endpoint": "/mcp/sse",
        "openai_compliant": True
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for Railway/Lambda"""
    return {
        "status": "healthy",
        "services": {
            "gmail": gmail_service is not None,
            "voice_analyzer": voice_analyzer is not None,
            "context_manager": context_manager is not None,
            "priority_manager": priority_manager is not None,
            "draft_generator": draft_generator is not None,
            "cron_scheduler": cron_scheduler is not None,
            "mcp_server": mcp_server is not None
        }
    }


# Get service instances (for dependency injection)
def get_gmail_service() -> GmailService:
    if gmail_service is None:
        raise HTTPException(status_code=503, detail="Gmail service not initialized")
    return gmail_service


def get_voice_analyzer() -> VoiceAnalyzer:
    if voice_analyzer is None:
        raise HTTPException(status_code=503, detail="Voice analyzer not initialized")
    return voice_analyzer


def get_context_manager() -> ContextManager:
    if context_manager is None:
        raise HTTPException(status_code=503, detail="Context manager not initialized")
    return context_manager


def get_priority_manager() -> PriorityManager:
    if priority_manager is None:
        raise HTTPException(status_code=503, detail="Priority manager not initialized")
    return priority_manager


def get_draft_generator() -> DraftGenerator:
    if draft_generator is None:
        raise HTTPException(status_code=503, detail="Draft generator not initialized")
    return draft_generator


def get_cron_scheduler() -> CronScheduler:
    if cron_scheduler is None:
        raise HTTPException(status_code=503, detail="Cron scheduler not initialized")
    return cron_scheduler


# For Railway deployment (main entry point)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))


# For AWS Lambda deployment (handler)
def lambda_handler(event, context):
    """AWS Lambda handler"""
    from mangum import Mangum
    handler = Mangum(app)
    return handler(event, context)
