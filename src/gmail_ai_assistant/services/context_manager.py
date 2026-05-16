"""Context Manager - Workspace-aware context system

Tracks common software, terminology, document types, and organizational knowledge
to enable AI-aware email responses.
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict, field


@dataclass
class SoftwareInfo:
    """Information about software/organizational tools"""
    name: str
    purpose: str
    typical_output_formats: List[str]
    common_data_types: List[str]
    typical_usage_contexts: List[str]
    equivalents: List[str]  # What other software it's equivalent to
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class CommonEquivalent:
    """Tracks what the user actually sends vs what was asked for"""
    requested: str
    actually_sends: str
    frequency: int  # How many times this has happened
    last_used: datetime
    context_examples: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            'requested': self.requested,
            'actually_sends': self.actually_sends,
            'frequency': self.frequency,
            'last_used': self.last_used.isoformat(),
            'context_examples': self.context_examples
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'CommonEquivalent':
        return cls(
            requested=data['requested'],
            actually_sends=data['actually_sends'],
            frequency=data.get('frequency', 1),
            last_used=datetime.fromisoformat(data.get('last_used')) if data.get('last_used') else datetime.now(),
            context_examples=data.get('context_examples', [])
        )


@dataclass
class WorkspaceVocabulary:
    """Common terms and their meanings in the user's workspace"""
    term: str
    meaning: str
    typical_contexts: List[str]
    related_terms: List[str]
    examples: List[str]
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class DocumentTemplate:
    """Document templates the user commonly sends"""
    name: str
    description: str
    typical_content_type: str
    file_extensions: List[str]
    common_triggers: List[str]  # Email phrases that trigger this template
    default_message: str
    
    def to_dict(self) -> Dict:
        return asdict(self)


class ContextManager:
    """Manages workspace context and organizational awareness"""
    
    def __init__(self, context_file_path: str = "./data/workspace_context.json"):
        self.context_file_path = context_file_path
        
        # Knowledge store
        self.software: Dict[str, SoftwareInfo] = {}
        self.equivalents: Dict[str, CommonEquivalent] = {}
        self.vocabulary: Dict[str, WorkspaceVocabulary] = {}
        self.documents: Dict[str, DocumentTemplate] = {}
        self.organization_facts: Dict[str, Any] = {}
        
        # Patterns to detect equivalencies in emails
        self.request_patterns = [
            r"send me (?:the|a|an)? (.+?)(?:\.|,| asap| please|$)",
            r"can you (?:provide|send) (?:me )?(?:the|a|an)? (.+?)(?:\.|,| asap| please|$)",
            r"need (?:the|a|an)? (.+?)(?:\.|,| asap| please|$)",
            r"(report|spreadsheet|file|document|csv|excel|pdf)\b",
        ]
        
        self.last_updated: Optional[datetime] = None
    
    async def load(self):
        """Load context from disk"""
        try:
            with open(self.context_file_path, 'r') as f:
                data = json.load(f)
                
                # Load software
                for name, info in data.get('software', {}).items():
                    self.software[name] = SoftwareInfo(**info)
                
                # Load equivalents
                for request, eq_data in data.get('equivalents', {}).items():
                    self.equivalents[request] = CommonEquivalent.from_dict(eq_data)
                
                # Load vocabulary
                for term, vocab in data.get('vocabulary', {}).items():
                    self.vocabulary[term] = WorkspaceVocabulary(**vocab)
                
                # Load documents
                for name, doc in data.get('documents', {}).items():
                    self.documents[name] = DocumentTemplate(**doc)
                
                self.organization_facts = data.get('organization_facts', {})
                
                if data.get('last_updated'):
                    self.last_updated = datetime.fromisoformat(data['last_updated'])
                    
            print(f"Loaded workspace context with {len(self.software)} software items, {len(self.equivalents)} equivalencies")
        except FileNotFoundError:
            print("No existing workspace context found, initializing empty")
            await self._initialize_defaults()
    
    async def save(self):
        """Save context to disk"""
        import os
        os.makedirs(os.path.dirname(self.context_file_path), exist_ok=True)
        
        data = {
            'software': {k: v.to_dict() for k, v in self.software.items()},
            'equivalents': {k: v.to_dict() for k, v in self.equivalents.items()},
            'vocabulary': {k: v.to_dict() for k, v in self.vocabulary.items()},
            'documents': {k: v.to_dict() for k, v in self.documents.items()},
            'organization_facts': self.organization_facts,
            'last_updated': datetime.now().isoformat()
        }
        
        with open(self.context_file_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    async def _initialize_defaults(self):
        """Initialize with some reasonable defaults"""
        # Add common software mappings
        self.add_software(SoftwareInfo(
            name="Google Sheets",
            purpose="Spreadsheet and data organization",
            typical_output_formats=[".xlsx", ".csv", ".pdf"],
            common_data_types=["budgets", "reports", "contact lists", "inventories"],
            typical_usage_contexts=["data sharing", "budget requests", "report submissions"],
            equivalents=["Excel", "spreadsheet", "csv"]
        ))
        
        self.add_software(SoftwareInfo(
            name="InfoMaker",
            purpose="Enterprise report generation and management",
            typical_output_formats=[".rpt", ".pdf", ".xlsx"],
            common_data_types=["business reports", "financial statements", "operational data"],
            typical_usage_contexts=["reporting", "data analysis", "business intelligence"],
            equivalents=["report", "business report", "data report"]
        ))
        
        self.add_software(SoftwareInfo(
            name="Power BI",
            purpose="Business analytics and visualization",
            typical_output_formats=[".pbix", ".pdf", ".png"],
            common_data_types=["dashboards", "metrics", "KPIs", "visualizations"],
            typical_usage_contexts=["dashboard sharing", "metrics reporting", "data visualization"],
            equivalents=["report","dashboard", "analytics", "metrics"]
        ))
        
        await self.save()
    
    def add_software(self, info: SoftwareInfo):
        """Add software information"""
        self.software[info.name] = info
    
    def add_equivalent(self, requested: str, actually_sends: str, context: str = ""):
        """Track a new equivalence pattern"""
        key = f"{requested.lower().strip()}"
        
        if key in self.equivalents:
            eq = self.equivalents[key]
            eq.frequency += 1
            eq.last_used = datetime.now()
            if context:
                eq.context_examples.append(context)
                eq.context_examples = eq.context_examples[-5:]  # Keep last 5
        else:
            self.equivalents[key] = CommonEquivalent(
                requested=requested,
                actually_sends=actually_sends,
                frequency=1,
                last_used=datetime.now(),
                context_examples=[context] if context else []
            )
    
    def add_vocabulary(self, vocab: WorkspaceVocabulary):
        """Add workspace vocabulary"""
        self.vocabulary[vocab.term] = vocab
    
    def add_document(self, doc: DocumentTemplate):
        """Add document template"""
        self.documents[doc.name] = doc
    
    def get_equivalent(self, requested: str) -> Optional[CommonEquivalent]:
        """Get what the user actually sends for a given request"""
        key = requested.lower().strip()
        
        # Direct match
        if key in self.equivalents:
            return self.equivalents[key]
        
        # Partial match
        for k, eq in self.equivalents.items():
            if key in k or k in key:
                return eq
        
        return None
    
    def get_software_info(self, name: str) -> Optional[SoftwareInfo]:
        """Get software information by name or alias"""
        # Direct match
        if name in self.software:
            return self.software[name]
        
        # Check aliases
        for software in self.software.values():
            if name.lower() in [eq.lower() for eq in software.equivalents]:
                return software
            if name.lower() in software.name.lower():
                return software
        
        return None
    
    def get_document_template(self, trigger: str) -> Optional[DocumentTemplate]:
        """Find document template based on trigger phrase"""
        trigger_lower = trigger.lower()
        
        for doc in self.documents.values():
            for t in doc.common_triggers:
                if t.lower() in trigger_lower:
                    return doc
        
        return None
    
    def analyze_email_for_context(self, email) -> Dict[str, Any]:
        """Extract relevant context from an email"""
        context = {
            'relevant_software': [],
            'detected_equivalents': [],
            'relevant_vocabulary': [],
            'relevant_documents': [],
            'suggested_attachments': []
        }
        
        email_text = f"{email.subject} {email.body}".lower()
        
        # Detect software mentions
        for name, info in self.software.items():
            if name.lower() in email_text:
                context['relevant_software'].append(info)
            for eq in info.equivalents:
                if eq.lower() in email_text:
                    context['relevant_software'].append(info)
        
        # Detect request patterns and suggest equivalents
        for pattern in self.request_patterns:
            matches = re.findall(pattern, email_text, re.IGNORECASE)
            for match in matches:
                eq = self.get_equivalent(match)
                if eq:
                    context['detected_equivalents'].append(eq)
        
        # Detect vocabulary
        for term, vocab in self.vocabulary.items():
            if term.lower() in email_text:
                context['relevant_vocabulary'].append(vocab)
        
        # Detect potential document needs
        for name, doc in self.documents.items():
            for trigger in doc.common_triggers:
                if trigger.lower() in email_text:
                    context['relevant_documents'].append(doc)
                    context['suggested_attachments'].append(name)
        
        return context
    
    def get_relevant_context(self, email) -> Dict[str, Any]:
        """Get all context relevant to an email"""
        return self.analyze_email_for_context(email)
    
    async def learn_from_sent_email(self, original_request: str, sent_content: str, response_message: str):
        """Learn from what was actually sent vs what was requested"""
        # Extract what was requested vs sent
        # This is called when user approves/sends a response
        
        self.add_equivalent(original_request, sent_content, response_message[:200])
        await self.save()
    
    def get_vocabulary_entry(self, term: str) -> Optional[WorkspaceVocabulary]:
        """Get definition for a workspace term"""
        return self.vocabulary.get(term.lower())
    
    def get_all_software(self) -> List[SoftwareInfo]:
        """Get list of all known software"""
        return list(self.software.values())
    
    def get_common_equivalents(self) -> List[CommonEquivalent]:
        """Get most common equivalencies"""
        eqs = list(self.equivalents.values())
        eqs.sort(key=lambda x: x.frequency, reverse=True)
        return eqs
    
    def update_organization_fact(self, key: str, value: Any):
        """Store organizational knowledge"""
        self.organization_facts[key] = value
    
    def get_organization_fact(self, key: str) -> Any:
        """Retrieve organizational knowledge"""
        return self.organization_facts.get(key)
    
    async def bulk_add_equivalents(self, equivalents_list: List[Dict]):
        """Add multiple equivalencies at once"""
        for eq in equivalents_list:
            self.add_equivalent(
                eq.get('requested', ''),
                eq.get('actually_sends', ''),
                eq.get('context', '')
            )
        await self.save()
    
    async def bulk_add_software(self, software_list: List[Dict]):
        """Add multiple software entries at once"""
        for sw in software_list:
            self.add_software(SoftwareInfo(**sw))
        await self.save()
