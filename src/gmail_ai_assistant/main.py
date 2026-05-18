"""Gmail AI Assistant - Main Application Entry Point (Department Deployment)

Intelligent Gmail inbox management with department-scoped database storage.
"""

import os
import asyncio
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession

from gmail_ai_assistant.config import settings
from gmail_ai_assistant.db.database import init_db, get_db, async_engine
from gmail_ai_assistant.api.routes import router as api_router
from gmail_ai_assistant.mcp.server import mcp_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler - startup and shutdown"""
    # Startup
    print(f"\n[Startup] Initializing {settings.APP_NAME}")
    print(f"[Config] Department: {settings.DEPARTMENT_NAME} ({settings.DEPARTMENT_ID})")
    print(f"[Config] Environment: {settings.ENVIRONMENT}")
    
    # Initialize database
    await init_db()
    
    print("[Startup] Ready\n")
    yield
    
    # Shutdown
    print("\n[Shutdown] Cleaning up...")
    await async_engine.dispose()
    print("[Shutdown] Complete")

# Create FastAPI app
app = FastAPI(
    title=f"Gmail AI Assistant - {settings.DEPARTMENT_NAME}",
    description="AI-powered Gmail management with department isolation",
    version="2.0.0",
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

# Include routes
app.include_router(api_router, prefix="/api/v1")
app.include_router(mcp_router, prefix="/mcp")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "department_id": settings.DEPARTMENT_ID,
        "department_name": settings.DEPARTMENT_NAME,
        "environment": settings.ENVIRONMENT,
        "version": "2.0.0"
    }

@app.get("/")
async def root():
    """Root endpoint with department info"""
    return {
        "app": settings.APP_NAME,
        "department": settings.DEPARTMENT_NAME,
        "department_id": settings.DEPARTMENT_ID,
        "docs": "/docs",
        "health": "/health",
        "mcp_sse": "/mcp/sse",
        "mcp_message": "/mcp/message"
    }

@app.get("/department/info")
async def department_info():
    """Get current department configuration"""
    return {
        "id": settings.DEPARTMENT_ID,
        "name": settings.DEPARTMENT_NAME,
        "rate_limit": settings.RATE_LIMIT_REQUESTS,
        "max_concurrent": settings.MAX_CONCURRENT_GMAIL_OPS
    }

# Rate limiting middleware
@app.middleware("http")
async def add_dept_header(request: Request, call_next):
    """Add department header to all responses"""
    response = await call_next(request)
    response.headers["X-Department-ID"] = settings.DEPARTMENT_ID
    response.headers["X-Department-Name"] = settings.DEPARTMENT_NAME
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
