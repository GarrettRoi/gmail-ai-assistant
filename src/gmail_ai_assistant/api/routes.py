"""REST API Routes - HTTP endpoints for Gmail AI Assistant"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query, Depends
from pydantic import BaseModel

router = APIRouter()


# Request/Response Models
class EmailResponse(BaseModel):
    id: str
    subject: str
    sender: str
    sender_email: str
    date: str
    snippet: str
    is_read: bool
    is_priority: bool
    labels: List[str]


class EmailDetailResponse(EmailResponse):
    body: str
    thread_id: str
    attachments: List[dict] = []
    category: Optional[str] = None


class DraftRequest(BaseModel):
    email_id: str
    user_instructions: Optional[str] = ""
    selected_option: Optional[str] = None


class DraftResponse(BaseModel):
    draft_id: str
    subject: str
    body: str
    to: str
    confidence: float
    options: List[dict] = []
    recommended_option: Optional[str] = None
    attachments: List[str] = []


class SendDraftRequest(BaseModel):
    draft_id: str
    custom_body: Optional[str] = None


class SendDraftResponse(BaseModel):
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


class PriorityContactRequest(BaseModel):
    email: str
    name: str
    role: str
    template: str = "custom"  # ceo, boss, hr, finance, legal, client, colleague, custom
    organization: Optional[str] = None
    notes: Optional[str] = ""


class PriorityContactResponse(BaseModel):
    email: str
    name: str
    role: str
    priority_level: int
    priority_name: str


class ContextEquivalentRequest(BaseModel):
    requested: str
    actually_sends: str
    context: Optional[str] = ""


class WorkspaceSoftwareRequest(BaseModel):
    name: str
    purpose: str
    output_formats: List[str] = []
    equivalents: List[str] = []


class VoiceProfileEditRequest(BaseModel):
    edits: dict


class VoiceProfileResponse(BaseModel):
    greeting_style: str
    sentence_length: str
    vocabulary_level: str
    formality_score: float
    enthusiasm_score: float
    directness_score: float
    uses_emoji: bool
    typical_signoffs: List[str] = []
    common_phrases: List[str] = []
    tone_descriptors: List[str] = []


class CronTaskResponse(BaseModel):
    id: str
    type: str
    schedule: str
    enabled: bool
    last_run: Optional[str] = None
    next_run: Optional[str] = None


# === EMAIL ENDPOINTS ===

@router.get("/emails/unread", response_model=List[EmailResponse])
async def get_unread_emails(
    limit: int = Query(20, ge=1, le=100),
    priority_only: bool = Query(False)
):
    """Get unread emails with optional priority filtering"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.get("/emails/{email_id}", response_model=EmailDetailResponse)
async def get_email(email_id: str):
    """Get detailed email by ID"""
    raise HTTPException(status_code=501, detail="Get services from app state")


# === PRIORITY CONTACTS ===

@router.get("/contacts", response_model=List[PriorityContactResponse])
async def get_priority_contacts():
    """Get all priority contacts"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/contacts", response_model=PriorityContactResponse)
async def add_priority_contact(request: PriorityContactRequest):
    """Add a new priority contact"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.delete("/contacts/{email}")
async def remove_priority_contact(email: str):
    """Remove a priority contact"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.get("/contacts/pending")
async def get_pending_responses():
    """Get list of pending priority responses"""
    raise HTTPException(status_code=501, detail="Get services from app state")


# === CONTEXT MANAGEMENT ===

@router.get("/context/equivalents")
async def get_context_equivalents():
    """Get all workspace equivalencies"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/context/equivalents")
async def add_context_equivalent(request: ContextEquivalentRequest):
    """Add a new workspace equivalency"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.get("/context/software")
async def get_workspace_software():
    """Get all workspace software definitions"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/context/software")
async def add_workspace_software(request: WorkspaceSoftwareRequest):
    """Add workspace software definition"""
    raise HTTPException(status_code=501, detail="Get services from app state")


# === VOICE PROFILE ===

@router.get("/voice/profile", response_model=VoiceProfileResponse)
async def get_voice_profile():
    """Get current voice profile"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/voice/analyze")
async def trigger_voice_analysis(background_tasks: BackgroundTasks):
    """Trigger voice analysis (runs in background)"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/voice/profile/edit")
async def edit_voice_profile(request: VoiceProfileEditRequest):
    """Manually edit voice profile attributes"""
    raise HTTPException(status_code=501, detail="Get services from app state")


# === CRON TASKS ===

@router.get("/cron/tasks", response_model=List[CronTaskResponse])
async def get_cron_tasks():
    """Get all scheduled tasks and their status"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/cron/tasks/{task_id}/pause")
async def pause_cron_task(task_id: str):
    """Pause a scheduled task"""
    raise HTTPException(status_code=501, detail="Get services from app state")


@router.post("/cron/tasks/{task_id}/resume")
async def resume_cron_task(task_id: str):
    """Resume a paused task"""
    raise HTTPException(status_code=501, detail="Get services from app state")
