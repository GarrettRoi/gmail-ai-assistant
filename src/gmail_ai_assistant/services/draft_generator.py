"""Draft Generator - Creates AI-generated email drafts with dynamic response options"""

import json
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum


class ResponseOptionType(Enum):
    DIRECT = "direct"           # Direct answer/action
    EXPLANATORY = "explanatory"  # Explain why something is different
    ALTERNATIVE = "alternative"  # Offer alternative solution
    DEFERRAL = "deferral"       # Need time/information
    DELEGATION = "delegation"   # Pass to someone else
    DECLINE = "decline"         # Politely decline
    CUSTOM = "custom"           # User-defined option


@dataclass
class ResponseOption:
    """A dynamic response button option"""
    id: str
    label: str
    action_key: str
    description: str
    option_type: ResponseOptionType
    preview_text: str  # What the email would say
    confidence: float
    requires_approval: bool = True
    attachments_suggested: List[str] = field(default_factory=list)
    follow_up_required: bool = False
    follow_up_date: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'label': self.label,
            'action_key': self.action_key,
            'description': self.description,
            'type': self.option_type.value,
            'preview': self.preview_text,
            'confidence': self.confidence,
            'requires_approval': self.requires_approval,
            'attachments': self.attachments_suggested,
            'follow_up': self.follow_up_required,
            'follow_up_date': self.follow_up_date
        }


@dataclass
class GeneratedDraft:
    """Complete draft with options"""
    draft_id: Optional[str]
    email_id: str
    thread_id: str
    subject: str
    sender: str
    recipient: str
    context_summary: str
    options: List[ResponseOption]
    recommended_option: Optional[str] = None
    context_used: List[str] = field(default_factory=list)
    confidence_score: float = 0.0
    generated_at: datetime = field(default_factory=datetime.now)


class DraftGenerator:
    """Generate email drafts with dynamic response options"""
    
    def __init__(self, voice_analyzer, context_manager, priority_manager):
        self.voice_analyzer = voice_analyzer
        self.context_manager = context_manager
        self.priority_manager = priority_manager
        self.openai = voice_analyzer.client
        
        # Cache for drafts
        self.draft_cache: Dict[str, GeneratedDraft] = {}
    
    async def analyze_and_generate_options(
        self,
        incoming_email,
        gmail_service
    ) -> GeneratedDraft:
        """
        Analyze incoming email and generate multiple response options.
        
        This creates dynamic buttons based on:
        - What the user likely has available
        - What they might need to create
        - Alternative solutions
        - How to gracefully decline/redirect
        """
        
        # Get context
        email_context = self.context_manager.analyze_email_for_context(incoming_email)
        priority_info = self.priority_manager.get_contact_info(incoming_email.sender_email)
        
        # Get thread history if available
        thread_history = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: gmail_service.get_thread(incoming_email.thread_id) if incoming_email.thread_id else []
        )
        
        # Analyze the request to understand what they want
        request_analysis = await self._analyze_request(
            incoming_email,
            email_context,
            priority_info
        )
        
        # Generate multiple response options
        options = await self._generate_response_options(
            incoming_email,
            request_analysis,
            email_context,
            priority_info,
            thread_history
        )
        
        # Create the draft object
        draft = GeneratedDraft(
            draft_id=None,  # Will be set when saved
            email_id=incoming_email.id,
            thread_id=incoming_email.thread_id,
            subject=incoming_email.subject,
            sender=incoming_email.sender,
            recipient=incoming_email.sender_email,
            context_summary=request_analysis.get('summary', ''),
            options=options,
            recommended_option=options[0].id if options else None,
            context_used=email_context.get('detected_equivalents', []) + email_context.get('relevant_software', []),
            confidence_score=request_analysis.get('confidence', 0.5),
            generated_at=datetime.now()
        )
        
        # Cache the draft
        cache_key = f"{incoming_email.thread_id}_{datetime.now().timestamp()}"
        self.draft_cache[cache_key] = draft
        
        # Limit cache size
        if len(self.draft_cache) > 100:
            oldest = min(self.draft_cache.keys(), key=lambda k: self.draft_cache[k].generated_at.timestamp())
            del self.draft_cache[oldest]
        
        return draft
    
    async def _analyze_request(
        self,
        email,
        context: Dict,
        priority_info: Optional[Dict]
    ) -> Dict[str, Any]:
        """Analyze what the email is asking for"""
        
        prompt = f"""Analyze this email and extract:
1. What is being requested
2. What type of document/action is likely needed
3. Whether this is likely something the user already has vs needs to create
4. What software/format might be involved
5. Urgency level

Email:
Subject: {email.subject}
From: {email.sender}
Priority Contact: {"Yes - " + priority_info.get('role', '') if priority_info else "No"}

Body:
{email.body[:1500]}

Context Detected:
Software: {[s.name for s in context.get('relevant_software', [])]}
Equivalents: {[e.requested + "->" + e.actually_sends for e in context.get('detected_equivalents', [])]}

Return JSON:
{{
    "summary": "Brief summary of the request",
    "main_request": "The primary thing being asked for",
    "request_type": "document|information|action|meeting|clarification",
    "document_type": "spreadsheet|report|pdf|presentation|data|other|none",
    "likely_existent": true/false,
    "confidence": 0.0-1.0,
    "urgency": "low|medium|high|critical",
    "software_potentially_involved": ["software1", "software2"],
    "complexity": "simple|moderate|complex"
}}"""
        
        response = await self.openai.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        try:
            return json.loads(response.choices[0].message.content)
        except:
            return {
                "summary": "Could not analyze request",
                "main_request": "unknown",
                "request_type": "unknown",
                "confidence": 0.3
            }
    
    async def _generate_response_options(
        self,
        email,
        analysis: Dict,
        context: Dict,
        priority_info: Optional[Dict],
        thread_history: List
    ) -> List[ResponseOption]:
        """Generate different response options"""
        
        options = []
        
        # Build comprehensive prompt for option generation
        prompt = self._build_options_prompt(
            email, analysis, context, priority_info, thread_history
        )
        
        # Generate options via LLM
        response = await self.openai.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert assistant that helps prioritize and draft email responses. Generate realistic, useful options."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.5
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            
            # Create response options from result
            for i, opt in enumerate(result.get('options', [])):
                option = ResponseOption(
                    id=f"opt_{i}",
                    label=opt.get('label', f'Option {i+1}'),
                    action_key=opt.get('action_key', 'custom'),
                    description=opt.get('description', ''),
                    option_type=ResponseOptionType(opt.get('type', 'custom')),
                    preview_text=opt.get('preview', ''),
                    confidence=opt.get('confidence', 0.5),
                    requires_approval=True,
                    attachments_suggested=opt.get('attachments', []),
                    follow_up_required=opt.get('follow_up', False),
                    follow_up_date=opt.get('follow_up_date')
                )
                options.append(option)
            
        except Exception as e:
            print(f"Error generating options: {e}")
            # Fallback options
            options = [
                ResponseOption(
                    id="opt_1",
                    label="Acknowledge & Process",
                    action_key="acknowledge",
                    description="Acknowledge receipt and you're working on it",
                    option_type=ResponseOptionType.DIRECT,
                    preview_text="Thanks for your email. I'm working on this and will get back to you shortly.",
                    confidence=0.8
                )
            ]
        
        return options[:5]  # Limit to 5 options
    
    def _build_options_prompt(
        self,
        email,
        analysis: Dict,
        context: Dict,
        priority_info: Optional[Dict],
        thread_history: List
    ) -> str:
        """Build the prompt for generating response options"""
        
        # Start with base information
        prompt = f"""Generate 3-5 distinct response options for this email. Consider different scenarios:
- What if they have what was requested and can send it now?
- What if they need to create or gather it?
- What if there's an alternative that might be better?
- What if they need to decline or defer?
- What if they want to ask for clarification?

**EMAIL TO RESPOND TO:**
To: {email.sender}
Subject: {email.subject}

Body:
{email.body[:1200]}

**REQUEST ANALYSIS:**
Summary: {analysis.get('summary', 'N/A')}
Request Type: {analysis.get('request_type', 'N/A')}
Likely Existent: {analysis.get('likely_existent', False)}
Urgency: {analysis.get('urgency', 'medium')}
Document Type: {analysis.get('document_type', 'N/A')}

**CONTEXT:**
"""
        
        # Add detected software
        if context.get('relevant_software'):
            prompt += "\nSoftware/Platforms detected:\n"
            for sw in context['relevant_software']:
                prompt += f"  - {sw.name}: {sw.purpose}. Outputs: {', '.join(sw.typical_output_formats)}\n"
        
        # Add equivalencies
        if context.get('detected_equivalents'):
            prompt += "\nEquivalency patterns (user typically sends X when asked for Y):\n"
            for eq in context['detected_equivalents']:
                prompt += f"  - When asked for '{eq.requested}', actually sends: '{eq.actually_sends}' (used {eq.frequency} times)\n"
        
        # Add thread context
        if thread_history:
            prompt += "\n**THREAD HISTORY:**\n"
            for msg in thread_history[-3:]:
                preview = msg.body[:200] if msg.body else ""
                prompt += f"  {msg.sender}: {preview}...\n"
        
        # Add priority info
        if priority_info:
            prompt += f"\n**PRIORITY CONTACT:** {priority_info.get('name')} ({priority_info.get('role')})\n"
            prompt += f"Response expectation: {priority_info.get('response_time_expectation')}\n"
        
        prompt += """

**VOICE PROFILE:**
"""
        if self.voice_analyzer.profile:
            vp = self.voice_analyzer.profile
            prompt += f"""
Greeting: {vp.greeting_style}
Tone: {', '.join(vp.tone_descriptors)}
Formality: {vp.formality_score:.1f}/1.0
Directness: {vp.directness_score:.1f}/1.0
"""
        
        prompt += """

Generate options in this exact JSON format:
{
  "options": [
    {
      "label": "Send the report now",  // Button label (short, clear)
      "action_key": "send_report",      // Unique action identifier
      "description": "Send the existing report that's ready", // Tooltip text
      "type": "direct",                 // direct|explanatory|alternative|deferral|decline
      "preview": "Hi, here's the report you requested...", // What email would say
      "confidence": 0.85,               // How confident this fits
      "attachments": ["report.pdf"],     // Suggested attachments
      "follow_up": false,               // Is follow-up scheduling needed?
      "follow_up_date": null            // YYYY-MM-DD if follow_up is true
    }
  ]
}
"""
        
        return prompt
    
    async def apply_option(
        self,
        draft: GeneratedDraft,
        option_id: str,
        user_edits: Optional[str] = None
    ) -> Dict[str, Any]:
        """Apply a response option and generate final draft"""
        
        # Find the option
        option = next((o for o in draft.options if o.id == option_id), None)
        if not option:
            return {"success": False, "error": "Option not found"}
        
        # Generate final message with voice applied
        final_message = await self._apply_voice_to_option(option, draft, user_edits)
        
        return {
            "success": True,
            "option": option.to_dict(),
            "final_message": final_message,
            "subject": draft.subject,
            "to": draft.recipient
        }
    
    async def _apply_voice_to_option(
        self,
        option: ResponseOption,
        draft: GeneratedDraft,
        user_edits: Optional[str]
    ) -> str:
        """Apply voice style to the option preview"""
        
        vp = self.voice_analyzer.profile
        if not vp:
            return option.preview_text
        
        prompt = f"""Rewrite this email draft to match the user's voice profile:

**ORIGINAL DRAFT:**
{option.preview_text}

**USER'S VOICE PROFILE:**
- Tone descriptors: {', '.join(vp.tone_descriptors)}
- Greeting style: {vp.greeting_style}
- Sentence length: {vp.sentence_length}
- Formality: {vp.formality_score:.1f}/1.0
- Enthusiasm: {vp.enthusiasm_score:.1f}/1.0
- Directness: {vp.directness_score:.1f}/1.0
- Common phrases: {', '.join(vp.common_phrases[:5])}
- Typical sign-offs: {', '.join(vp.typical_signoffs)}

{"**USER EDITS TO INCORPORATE:**" + user_edits if user_edits else ""}

Maintain the same meaning but rewrite to match this voice style exactly. Sign off appropriately."""
        
        response = await self.openai.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        
        return response.choices[0].message.content
    
    def get_draft_from_cache(self, draft_id: str) -> Optional[GeneratedDraft]:
        """Retrieve a draft from cache"""
        return self.draft_cache.get(draft_id)
    
    async def regenerate_option(
        self,
        draft: GeneratedDraft,
        option_id: str,
        user_feedback: str
    ) -> ResponseOption:
        """Regenerate an option based on user feedback"""
        
        # Find original option
        original = next((o for o in draft.options if o.id == option_id), None)
        if not original:
            return original
        
        # Generate new option with feedback
        prompt = f"""Rewrite this response option incorporating user feedback:

Original option: {original.to_dict()}

User feedback: {user_feedback}

Generate improved version in same JSON format:
{{
  "label": "...",
  "action_key": "...",
  "description": "...",
  "type": "direct|explanatory|alternative|deferral|decline",
  "preview": "...",
  "confidence": 0.0-1.0
}}"""
        
        response = await self.openai.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.5
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            
            new_option = ResponseOption(
                id=original.id,
                label=result.get('label', original.label),
                action_key=result.get('action_key', original.action_key),
                description=result.get('description', original.description),
                option_type=ResponseOptionType(result.get('type', original.option_type.value)),
                preview_text=result.get('preview', original.preview_text),
                confidence=result.get('confidence', original.confidence),
                requires_approval=True
            )
            
            # Update cache
            for i, opt in enumerate(draft.options):
                if opt.id == option_id:
                    draft.options[i] = new_option
                    break
            
            return new_option
        except:
            return original
