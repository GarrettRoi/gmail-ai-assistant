"""Voice Analyzer - Analyzes sent emails to determine writing style"""

import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

from openai import AsyncOpenAI


@dataclass
class VoiceProfile:
    """User's writing voice profile"""
    greeting_style: str  # "formal", "casual", "professional", "friendly"
    sentence_length: str  # "short", "medium", "long", "varies"
    vocabulary_level: str  # "simple", "standard", "advanced", "technical"
    formality_score: float  # 0-1
    enthusiasm_score: float  # 0-1
    directness_score: float  # 0-1
    uses_emoji: bool
    typical_signoffs: List[str]
    common_phrases: List[str]
    formatting_preferences: Dict[str, Any]
    tone_descriptors: List[str]
    industry_terminology: List[str]
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'VoiceProfile':
        return cls(**data)


def get_default_voice_profile() -> VoiceProfile:
    """Get default empty voice profile"""
    return VoiceProfile(
        greeting_style="professional",
        sentence_length="medium",
        vocabulary_level="standard",
        formality_score=0.7,
        enthusiasm_score=0.5,
        directness_score=0.6,
        uses_emoji=False,
        typical_signoffs=["Best,"],
        common_phrases=[],
        formatting_preferences={},
        tone_descriptors=[],
        industry_terminology=[]
    )


class VoiceAnalyzer:
    """Analyzes user's writing voice from sent emails and generates responses"""
    
    def __init__(self, openai_api_key: str, profile_path: str = "./data/voice_profile.json"):
        self.client = AsyncOpenAI(api_key=openai_api_key)
        self.profile_path = profile_path
        self.profile: Optional[VoiceProfile] = None
        self.last_analysis_date: Optional[datetime] = None
        
    def load_voice_profile(self) -> Optional[VoiceProfile]:
        """Load existing voice profile from disk"""
        try:
            with open(self.profile_path, 'r') as f:
                data = json.load(f)
                self.profile = VoiceProfile.from_dict(data.get('profile', {}))
                self.last_analysis_date = datetime.fromisoformat(data.get('last_analysis')) if data.get('last_analysis') else None
                return self.profile
        except FileNotFoundError:
            return None
    
    def save_voice_profile(self):
        """Save voice profile to disk"""
        import os
        os.makedirs(os.path.dirname(self.profile_path), exist_ok=True)
        
        data = {
            'profile': self.profile.to_dict() if self.profile else get_default_voice_profile().to_dict(),
            'last_analysis': self.last_analysis_date.isoformat() if self.last_analysis_date else None
        }
        
        with open(self.profile_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    async def analyze_sent_emails(self, gmail_service, days: int = 30) -> VoiceProfile:
        """Analyze sent emails to build voice profile"""
        # Fetch sent emails
        sent_emails = await asyncio.get_event_loop().run_in_executor(
            None, lambda: gmail_service.get_sent_emails(days=days, max_results=200)
        )
        
        if not sent_emails:
            self.profile = get_default_voice_profile()
            self.save_voice_profile()
            return self.profile
        
        # Prepare email content for analysis
        email_samples = []
        for email in sent_emails[:50]:  # Analyze top 50 for efficiency
            email_samples.append({
                "subject": email.subject,
                "body": email.body[:1000],  # Limit length
                "recipient": email.recipient,
                "date": email.date.isoformat()
            })
        
        # Create analysis prompt
        prompt = """Analyze these sent emails and extract a comprehensive writing voice profile.

Review these email samples and identify:
1. Greeting style patterns (how they start emails)
2. Sentence structure preferences
3. Vocabulary sophistication level
4. Formality patterns (0-1 scale, where 0=casual, 1=formal)
5. Enthusiasm/energy level (0-1 scale)
6. Directness (do they get to the point quickly?) (0-1 scale)
7. Emoji or informal punctuation usage
8. Common sign-offs and closings
9. Frequently used phrases or expressions
10. Formatting preferences (bullet points, paragraphs, line breaks)
11. Tone descriptors (e.g., "warm", "direct", "diplomatic", "playful")
12. Industry-specific terminology they use

Email Samples:
"""
        
        for i, email in enumerate(email_samples):
            prompt += f"\n--- Email {i+1} ---\nSubject: {email['subject']}\n\n{email['body'][:800]}\n"
        
        prompt += """

Return a JSON object with these exact keys:
{
  "greeting_style": "formal|casual|professional|friendly|varies",
  "sentence_structure": "short|medium|long|varies",
  "vocabulary_level": "simple|standard|advanced|technical",
  "formality_score": 0.0-1.0,
  "enthusiasm_score": 0.0-1.0,
  "directness_score": 0.0-1.0,
  "uses_emoji": true|false,
  "typical_signoffs": ["list", "of", "signoffs"],
  "common_phrases": ["frequently", "used", "phrases"],
  "formatting_preferences": {"bullets": true|false, "paragraphs": "short|medium|long", "line_spacing": "single|double"},
  "tone_descriptors": ["warm", "direct", "etc"],
  "industry_terminology": ["domain", "specific", "words"]
}"""
        
        # Call OpenAI for analysis
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert linguistics analyst specializing in communication patterns. Analyze emails objectively to extract voice characteristics."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        # Parse response
        try:
            analysis = json.loads(response.choices[0].message.content)
            
            self.profile = VoiceProfile(
                greeting_style=analysis.get('greeting_style', 'professional'),
                sentence_length=analysis.get('sentence_structure', 'medium'),
                vocabulary_level=analysis.get('vocabulary_level', 'standard'),
                formality_score=float(analysis.get('formality_score', 0.7)),
                enthusiasm_score=float(analysis.get('enthusiasm_score', 0.5)),
                directness_score=float(analysis.get('directness_score', 0.6)),
                uses_emoji=analysis.get('uses_emoji', False),
                typical_signoffs=analysis.get('typical_signoffs', ["Best,"]),
                common_phrases=analysis.get('common_phrases', []),
                formatting_preferences=analysis.get('formatting_preferences', {}),
                tone_descriptors=analysis.get('tone_descriptors', []),
                industry_terminology=analysis.get('industry_terminology', [])
            )
            
            self.last_analysis_date = datetime.now()
            self.save_voice_profile()
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"Error parsing voice analysis: {e}")
            self.profile = get_default_voice_profile()
        
        return self.profile
    
    async def generate_response(
        self,
        incoming_email,
        context_manager,
        priority_manager,
        thread_history: List = None,
        user_instructions: str = ""
    ) -> Dict[str, Any]:
        """Generate a response matching user's voice"""
        if self.profile is None:
            self.load_voice_profile()
        
        if self.profile is None:
            self.profile = get_default_voice_profile()
        
        # Get context information
        context = context_manager.get_relevant_context(incoming_email)
        
        # Check if sender is priority
        priority_info = priority_manager.get_contact_info(incoming_email.sender_email)
        
        # Build voice style prompt
        voice_prompt = self._build_voice_prompt(priority_info)
        
        # Build context prompt
        context_prompt = self._build_context_prompt(context)
        
        # Build the response generation prompt
        prompt = f"""You are a helpful AI assistant that writes emails on behalf of a user, matching their unique writing style perfectly.

{voice_prompt}

{context_prompt}

**PRIORITY SENDER:** {"YES - " + priority_info['role'] if priority_info else "No"}

**USER INSTRUCTIONS:** {user_instructions if user_instructions else "Respond naturally based on the email content"}

**INCOMING EMAIL:**
From: {incoming_email.sender}
Subject: {incoming_email.subject}

{incoming_email.body}

**THREAD HISTORY (if any):**
"""
        if thread_history:
            for email in thread_history[-3:]:  # Last 3 messages
                prompt += f"\n--- {email.sender} ({'sent' if email.sender_email == gmail_service.user_email else 'received'}) ---\n{email.body[:300]}\n"
        
        prompt += """

Generate a response that:
1. Matches the user's voice profile exactly
2. Addresses the specific content and questions in the incoming email
3. Uses relevant context from the workspace context system
4. Maintains appropriate tone for the sender's priority level
5. Includes dynamic response options based on possible scenarios

Return your response as JSON:
{
  "subject": "RE: original subject (modified if appropriate)",
  "body": "the full email body",
  "confidence": 0.0-1.0,
  "voice_applied": true,
  "dynamic_options": [
    {"label": "Option 1", "action": "action_key", "description": "When to use this"},
    {"label": "Option 2", "action": "action_key", "description": "When to use this"}
  ],
  "suggested_attachments": ["file1.pdf", "presentation.pptx"],
  "follow_up_needed": true/false,
  "follow_up_date": "YYYY-MM-DD (if needed)"
}"""
        
        # Generate response
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert email composition assistant that perfectly mimics a user's writing style while being contextually aware and helpful."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.7
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            result['voice_applied'] = True
            return result
        except json.JSONDecodeError:
            return {
                "subject": f"RE: {incoming_email.subject}",
                "body": "I apologize, but I couldn't generate a response at this time. Please try again.",
                "confidence": 0.0,
                "voice_applied": False,
                "dynamic_options": []
            }
    
    def _build_voice_prompt(self, priority_info: Optional[Dict]) -> str:
        """Build prompt section for voice styling"""
        if self.profile is None:
            return "Write in a professional, direct manner."
        
        p = self.profile
        
        # Adjust formality for priority contacts
        formality = p.formality_score
        if priority_info:
            formality = min(1.0, formality + 0.2)  # More formal for priority contacts
        
        prompt = f"""**VOICE PROFILE - Write exactly like this:**

- Greeting style: {p.greeting_style}
- Sentence structure: {p.sentence_length}
- Vocabulary level: {p.vocabulary_level}
- Formality: {formality:.1f}/1.0
- Enthusiasm: {p.enthusiasm_score:.1f}/1.0
- Directness: {p.directness_score:.1f}/1.0
- Uses emoji: {'yes' if p.uses_emoji else 'no'}
- Typical sign-offs: {', '.join(p.typical_signoffs)}
- Tone descriptors: {', '.join(p.tone_descriptors)}

**Common phrases this person uses:** {', '.join(p.common_phrases[:10])}

**Industry terminology:** {', '.join(p.industry_terminology[:10])}"""
        
        return prompt
    
    def _build_context_prompt(self, context: Dict) -> str:
        """Build prompt section for context"""
        prompt = "\n**WORKSPACE CONTEXT:**\n"
        
        if context.get('common_equivalents'):
            prompt += "\nCommon software/platform equivalencies:\n"
            for eq in context['common_equivalents']:
                prompt += f"  - When asked for {eq.get('requested', '?')}, actually sends: {eq.get('actually_sends', '?')}\n"
        
        if context.get('relevant_documents'):
            prompt += "\nRelevant documents:\n"
            for doc in context['relevant_documents'][:5]:
                prompt += f"  - {doc.get('name', 'Unknown')}: {doc.get('description', '')}\n"
        
        if context.get('recent_conversations'):
            prompt += "\nRelevant recent conversations:\n"
            for conv in context['recent_conversations'][:3]:
                prompt += f"  - {conv.get('summary', '')}\n"
        
        return prompt
    
    async def edit_voice_profile(self, edits: Dict[str, Any]) -> VoiceProfile:
        """Allow user to manually edit voice profile"""
        if self.profile is None:
            self.load_voice_profile() or get_default_voice_profile()
        
        # Apply edits
        for key, value in edits.items():
            if hasattr(self.profile, key):
                setattr(self.profile, key, value)
        
        self.last_analysis_date = datetime.now()
        self.save_voice_profile()
        
        return self.profile
    
    async def schedule_daily_analysis(self, gmail_service):
        """Schedule daily voice analysis as a background task"""
        while True:
            await asyncio.sleep(24 * 60 * 60)  # 24 hours
            try:
                await self.analyze_sent_emails(gmail_service)
                print("Daily voice profile updated")
            except Exception as e:
                print(f"Error in daily voice analysis: {e}")
