"""Priority Manager - Manages priority contacts and VIP communications"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field
from enum import Enum


class PriorityLevel(Enum):
    CRITICAL = 5  # CEO, emergency contacts
    HIGH = 4      # Boss, direct manager, HR
    MEDIUM = 3    # Important colleagues, key clients
    LOW = 2       # Regular work contacts
    NORMAL = 1    # Everyone else


@dataclass
class PriorityContact:
    """Priority contact definition"""
    email: str
    name: str
    role: str
    priority_level: PriorityLevel
    organization: Optional[str] = None
    notes: str = ""
    keywords: List[str] = field(default_factory=list)
    typical_request_types: List[str] = field(default_factory=list)
    response_time_expectation: Optional[str] = None  # e.g., "within 1 hour"
    notification_settings: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            'email': self.email,
            'name': self.name,
            'role': self.role,
            'priority_level': self.priority_level.value,
            'organization': self.organization,
            'notes': self.notes,
            'keywords': self.keywords,
            'typical_request_types': self.typical_request_types,
            'response_time_expectation': self.response_time_expectation,
            'notification_settings': self.notification_settings
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'PriorityContact':
        return cls(
            email=data['email'],
            name=data['name'],
            role=data['role'],
            priority_level=PriorityLevel(data.get('priority_level', 1)),
            organization=data.get('organization'),
            notes=data.get('notes', ''),
            keywords=data.get('keywords', []),
            typical_request_types=data.get('typical_request_types', []),
            response_time_expectation=data.get('response_time_expectation'),
            notification_settings=data.get('notification_settings', {})
        )


@dataclass
class InteractionHistory:
    """Track interactions with priority contacts"""
    email: str
    last_contact: Optional[datetime] = None
    response_times: List[timedelta] = field(default_factory=list)
    common_topics: List[str] = field(default_factory=list)
    pending_response: bool = False
    pending_since: Optional[datetime] = None
    
    def avg_response_time(self) -> Optional[timedelta]:
        if not self.response_times:
            return None
        return sum(self.response_times, timedelta()) / len(self.response_times)


class PriorityManager:
    """Manage priority contacts and VIP communications"""
    
    # Default priority contact templates
    DEFAULT_TEMPLATES = {
        'ceo': {
            'role': 'Chief Executive Officer',
            'priority_level': PriorityLevel.CRITICAL,
            'keywords': ['ceo', 'chief executive', 'founder'],
            'response_time_expectation': 'immediately'
        },
        'boss': {
            'role': 'Direct Manager/Supervisor',
            'priority_level': PriorityLevel.HIGH,
            'keywords': ['manager', 'supervisor', 'director', 'vp'],
            'response_time_expectation': 'within 2 hours'
        },
        'hr': {
            'role': 'HR/People Operations',
            'priority_level': PriorityLevel.HIGH,
            'keywords': ['hr', 'human resources', 'people ops', 'recruiting'],
            'response_time_expectation': 'within 4 hours'
        },
        'finance': {
            'role': 'Finance/Accounting',
            'priority_level': PriorityLevel.HIGH,
            'keywords': ['finance', 'accounting', 'cfo', 'budget', 'invoice'],
            'response_time_expectation': 'within 4 hours'
        },
        'legal': {
            'role': 'Legal/Compliance',
            'priority_level': PriorityLevel.HIGH,
            'keywords': ['legal', 'compliance', 'contract', 'attorney'],
            'response_time_expectation': 'within 4 hours'
        },
        'client': {
            'role': 'Key Client/Customer',
            'priority_level': PriorityLevel.MEDIUM,
            'keywords': ['client', 'customer', 'account'],
            'response_time_expectation': 'within 8 hours'
        },
        'colleague': {
            'role': 'Important Colleague',
            'priority_level': PriorityLevel.MEDIUM,
            'keywords': ['colleague', 'team member', 'collaborator'],
            'response_time_expectation': 'same day'
        }
    }
    
    def __init__(self, config_path: str = "./data/priority_contacts.json"):
        self.config_path = config_path
        self.contacts: Dict[str, PriorityContact] = {}
        self.interaction_history: Dict[str, InteractionHistory] = {}
        self.rules: List[Dict] = []
    
    def load(self):
        """Load priority contacts from disk"""
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
                
                # Load contacts
                for email, contact_data in data.get('contacts', {}).items():
                    self.contacts[email.lower()] = PriorityContact.from_dict(contact_data)
                
                # Load interaction history
                for email, history_data in data.get('history', {}).items():
                    self.interaction_history[email.lower()] = InteractionHistory(
                        email=email,
                        last_contact=datetime.fromisoformat(history_data['last_contact']) if history_data.get('last_contact') else None,
                        response_times=[timedelta(seconds=t) for t in history_data.get('response_times', [])],
                        common_topics=history_data.get('common_topics', [])
                    )
                
                self.rules = data.get('rules', [])
                
            print(f"Loaded {len(self.contacts)} priority contacts")
        except FileNotFoundError:
            print("No priority contacts configured")
    
    def save(self):
        """Save priority contacts to disk"""
        import os
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        
        data = {
            'contacts': {k: v.to_dict() for k, v in self.contacts.items()},
            'history': {
                k: {
                    'email': v.email,
                    'last_contact': v.last_contact.isoformat() if v.last_contact else None,
                    'response_times': [int(t.total_seconds()) for t in v.response_times],
                    'common_topics': v.common_topics
                }
                for k, v in self.interaction_history.items()
            },
            'rules': self.rules
        }
        
        with open(self.config_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def add_contact(self, contact: PriorityContact) -> PriorityContact:
        """Add a new priority contact"""
        self.contacts[contact.email.lower()] = contact
        
        # Initialize interaction history
        if contact.email.lower() not in self.interaction_history:
            self.interaction_history[contact.email.lower()] = InteractionHistory(
                email=contact.email
            )
        
        self.save()
        return contact
    
    def add_contact_from_template(
        self,
        email: str,
        name: str,
        template: str,
        organization: Optional[str] = None,
        custom_notes: str = ""
    ) -> PriorityContact:
        """Add contact using a predefined template"""
        if template not in self.DEFAULT_TEMPLATES:
            raise ValueError(f"Unknown template: {template}. Available: {list(self.DEFAULT_TEMPLATES.keys())}")
        
        tmpl = self.DEFAULT_TEMPLATES[template]
        
        contact = PriorityContact(
            email=email,
            name=name,
            role=tmpl['role'],
            priority_level=tmpl['priority_level'],
            organization=organization,
            notes=custom_notes,
            keywords=tmpl['keywords'],
            response_time_expectation=tmpl['response_time_expectation']
        )
        
        return self.add_contact(contact)
    
    def get_contact_info(self, email: str) -> Optional[Dict[str, Any]]:
        """Get contact priority info by email"""
        contact = self.contacts.get(email.lower())
        if not contact:
            return None
        
        history = self.interaction_history.get(email.lower())
        
        return {
            'email': contact.email,
            'name': contact.name,
            'role': contact.role,
            'priority_level': contact.priority_level.value,
            'priority_name': contact.priority_level.name,
            'organization': contact.organization,
            'notes': contact.notes,
            'response_time_expectation': contact.response_time_expectation,
            'last_contact': history.last_contact.isoformat() if history and history.last_contact else None,
            'keywords': contact.keywords
        }
    
    def is_priority_contact(self, email: str) -> bool:
        """Check if email is from a priority contact"""
        contact = self.contacts.get(email.lower())
        if contact:
            return contact.priority_level in [PriorityLevel.HIGH, PriorityLevel.CRITICAL]
        return False
    
    def get_priority_level(self, email: str) -> int:
        """Get numeric priority level (1-5)"""
        contact = self.contacts.get(email.lower())
        return contact.priority_level.value if contact else 1
    
    def should_notify_immediately(self, email: str) -> bool:
        """Check if contact requires immediate notification"""
        contact = self.contacts.get(email.lower())
        if not contact:
            return False
        
        level = contact.priority_level
        return level in [PriorityLevel.CRITICAL, PriorityLevel.HIGH]
    
    def get_response_urgency(self, email: str) -> str:
        """Get urgency recommendation for contact"""
        contact = self.contacts.get(email.lower())
        if not contact:
            return "normal"
        
        urgency_map = {
            PriorityLevel.CRITICAL: "immediate",
            PriorityLevel.HIGH: "urgent",
            PriorityLevel.MEDIUM: "prompt",
            PriorityLevel.LOW: "normal",
            PriorityLevel.NORMAL: "normal"
        }
        
        return urgency_map.get(contact.priority_level, "normal")
    
    def record_response_sent(self, email: str, topic: str = ""):
        """Record that a response was sent to a contact"""
        history = self.interaction_history.get(email.lower())
        if history:
            if history.pending_response and history.pending_since:
                response_time = datetime.now() - history.pending_since
                history.response_times.append(response_time)
                history.response_times = history.response_times[-10:]  # Keep last 10
            
            history.last_contact = datetime.now()
            history.pending_response = False
            history.pending_since = None
            
            if topic:
                history.common_topics.append(topic)
                history.common_topics = history.common_topics[-20:]  # Keep last 20
        
        self.save()
    
    def record_incoming_email(self, email: str, subject: str = ""):
        """Record incoming email from contact"""
        contact = self.contacts.get(email.lower())
        if not contact:
            return
        
        history = self.interaction_history.get(email.lower())
        if history:
            history.last_contact = datetime.now()
            history.pending_response = True
            history.pending_since = datetime.now()
        
        self.save()
    
    def get_all_contacts(self) -> List[PriorityContact]:
        """Get all priority contacts sorted by priority"""
        contacts = list(self.contacts.values())
        contacts.sort(key=lambda x: x.priority_level.value, reverse=True)
        return contacts
    
    def remove_contact(self, email: str) -> bool:
        """Remove a priority contact"""
        if email.lower() in self.contacts:
            del self.contacts[email.lower()]
            self.interaction_history.pop(email.lower(), None)
            self.save()
            return True
        return False
    
    def update_contact(self, email: str, updates: Dict) -> Optional[PriorityContact]:
        """Update contact information"""
        contact = self.contacts.get(email.lower())
        if not contact:
            return None
        
        for key, value in updates.items():
            if hasattr(contact, key):
                if key == 'priority_level' and isinstance(value, int):
                    value = PriorityLevel(value)
                setattr(contact, key, value)
        
        self.save()
        return contact
    
    def detect_contact_from_email(self, email) -> Optional[PriorityContact]:
        """Try to detect if this email is from a priority contact"""
        # Direct email match
        if email.sender_email.lower() in self.contacts:
            return self.contacts[email.sender_email.lower()]
        
        # Check organization domain
        domain = email.sender_email.split('@')[-1].lower() if '@' in email.sender_email else ''
        for key, contact in self.contacts.items():
            if contact.organization and contact.organization.lower() in domain:
                return contact
        
        # Check keywords in subject/body
        full_text = f"{email.subject} {email.body}".lower()
        for key, contact in self.contacts.items():
            for keyword in contact.keywords:
                if keyword.lower() in full_text:
                    return contact
        
        return None
    
    def get_pending_responses(self) -> List[Dict]:
        """Get list of pending responses to priority contacts"""
        pending = []
        
        for email, history in self.interaction_history.items():
            if history.pending_response and history.pending_since:
                contact = self.contacts.get(email)
                if contact:
                    time_waiting = datetime.now() - history.pending_since
                    pending.append({
                        'email': contact.email,
                        'name': contact.name,
                        'priority': contact.priority_level.value,
                        'waiting_since': history.pending_since.isoformat(),
                        'hours_waiting': time_waiting.total_seconds() / 3600,
                        'expected_response_time': contact.response_time_expectation
                    })
        
        # Sort by priority level (highest first), then by waiting time
        pending.sort(key=lambda x: (-x['priority'], x['hours_waiting']), reverse=True)
        return pending
    
    def add_custom_rule(self, rule: Dict):
        """Add a custom processing rule for priority contacts"""
        # e.g., {"trigger": "urgent in subject", "action": "flag_immediately"}
        self.rules.append(rule)
        self.save()
    
    def get_rules(self) -> List[Dict]:
        """Get all processing rules"""
        return self.rules
