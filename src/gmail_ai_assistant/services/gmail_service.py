"""Gmail API Service - Handles all Gmail interactions"""

import os
import base64
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


@dataclass
class EmailMessage:
    """Structured email message"""
    id: str
    thread_id: str
    subject: str
    sender: str
    sender_email: str
    recipient: str
    date: datetime
    body: str
    snippet: str
    labels: List[str]
    attachments: List[Dict[str, Any]]
    is_read: bool
    is_important: bool
    is_spam: bool
    category: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result["date"] = self.date.isoformat()
        return result


@dataclass
class DraftResponse:
    """Draft response with dynamic options"""
    id: str
    draft_id: Optional[str]
    subject: str
    body: str
    options: List[Dict[str, str]]  # [{"label": "Send report", "action": "send_report"}]
    confidence: float
    voice_style_applied: bool
    context_used: List[str]


class GmailService:
    """Service for interacting with Gmail API"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.modify',
        'https://www.googleapis.com/auth/gmail.labels',
        'https://www.googleapis.com/auth/gmail.settings.basic'
    ]
    
    def __init__(self, credentials_path: str, token_path: str):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None
        self._user_email: Optional[str] = None
        
    def authenticate(self) -> bool:
        """Authenticate with Gmail API"""
        creds = None
        
        # Load existing token
        if os.path.exists(self.token_path):
            with open(self.token_path, 'r') as token:
                token_data = json.load(token)
                creds = Credentials.from_authorized_user_info(token_data, self.SCOPES)
        
        # Refresh if expired
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        
        # Create new credentials if needed
        if not creds or not creds.valid:
            if not os.path.exists(self.credentials_path):
                raise FileNotFoundError(
                    f"Gmail credentials not found at {self.credentials_path}. "
                    "Please download credentials from Google Cloud Console."
                )
            
            flow = InstalledAppFlow.from_client_secrets_file(
                self.credentials_path, self.SCOPES)
            creds = flow.run_local_server(port=0)
            
            # Save token
            os.makedirs(os.path.dirname(self.token_path), exist_ok=True)
            with open(self.token_path, 'w') as token:
                json.dump(json.loads(creds.to_json()), token)
        
        self.service = build('gmail', 'v1', credentials=creds)
        
        # Get user email
        profile = self.service.users().getProfile(userId='me').execute()
        self._user_email = profile.get('emailAddress', '')
        
        return True
    
    def ensure_authenticated(self):
        """Ensure authentication is complete"""
        if self.service is None:
            self.authenticate()
    
    @property
    def user_email(self) -> str:
        """Get authenticated user's email address"""
        self.ensure_authenticated()
        return self._user_email or ""
    
    def list_emails(
        self,
        query: str = "",
        max_results: int = 50,
        label_ids: Optional[List[str]] = None,
        category: Optional[str] = None
    ) -> List[EmailMessage]:
        """List emails matching query"""
        self.ensure_authenticated()
        
        # Build query
        full_query = query
        if category:
            full_query += f" category:{category}"
        
        # Search for messages
        results = self.service.users().messages().list(
            userId='me',
            q=full_query,
            maxResults=max_results,
            labelIds=label_ids
        ).execute()
        
        messages = results.get('messages', [])
        
        # Get full details for each message
        emails = []
        for msg_meta in messages:
            try:
                email = self.get_message(msg_meta['id'])
                if email:
                    emails.append(email)
            except Exception as e:
                print(f"Error fetching message {msg_meta['id']}: {e}")
        
        return emails
    
    def get_message(self, message_id: str) -> Optional[EmailMessage]:
        """Get full message details by ID"""
        self.ensure_authenticated()
        
        try:
            msg = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            return self._parse_message(msg)
        except HttpError as e:
            print(f"Error fetching message {message_id}: {e}")
            return None
    
    def _parse_message(self, msg: Dict) -> EmailMessage:
        """Parse Gmail API message into EmailMessage"""
        payload = msg.get('payload', {})
        headers = {h['name'].lower(): h['value'] for h in payload.get('headers', [])}
        
        # Extract body
        body = self._extract_body(payload)
        
        # Parse sender
        sender = headers.get('from', '')
        sender_email = self._extract_email(sender)
        
        # Parse date
        date_str = headers.get('date', '')
        try:
            # Gmail date format: "Wed, 14 May 2025 10:30:00 +0000"
            date = datetime.strptime(date_str, '%a, %d %b %Y %H:%M:%S %z')
        except:
            date = datetime.now()
        
        # Extract attachments
        attachments = self._extract_attachments(payload)
        
        # Get labels
        labels = msg.get('labelIds', [])
        
        # Determine category from headers if available
        category = None
        for header in payload.get('headers', []):
            if header['name'] == 'X-Gmail-Category':
                category = header['value']
                break
        
        return EmailMessage(
            id=msg['id'],
            thread_id=msg['threadId'],
            subject=headers.get('subject', '(no subject)'),
            sender=sender,
            sender_email=sender_email,
            recipient=headers.get('to', ''),
            date=date,
            body=body,
            snippet=msg.get('snippet', ''),
            labels=labels,
            attachments=attachments,
            is_read='UNREAD' not in labels,
            is_important='IMPORTANT' in labels,
            is_spam='SPAM' in labels,
            category=category
        )
    
    def _extract_body(self, payload: Dict) -> str:
        """Extract email body from payload"""
        body_text = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('mimeType') == 'text/plain':
                    data = part['body'].get('data', '')
                    if data:
                        body_text = base64.urlsafe_b64decode(data).decode('utf-8')
                        break
                elif part.get('mimeType') == 'text/html':
                    # Try HTML if no plain text found
                    data = part['body'].get('data', '')
                    if data and not body_text:
                        from html.parser import HTMLParser
                        
                        class MLStripper(HTMLParser):
                            def __init__(self):
                                super().__init__()
                                self.reset()
                                self.fed = []
                            
                            def handle_data(self, d):
                                self.fed.append(d)
                            
                            def get_data(self):
                                return ''.join(self.fed)
                        
                        html = base64.urlsafe_b64decode(data).decode('utf-8')
                        s = MLStripper()
                        s.feed(html)
                        body_text = s.get_data()
        else:
            # Single part message
            data = payload.get('body', {}).get('data', '')
            if data:
                body_text = base64.urlsafe_b64decode(data).decode('utf-8')
        
        return body_text
    
    def _extract_attachments(self, payload: Dict) -> List[Dict]:
        """Extract attachment information"""
        attachments = []
        
        def process_part(part):
            if part.get('filename'):
                attachments.append({
                    'filename': part['filename'],
                    'mime_type': part.get('mimeType', ''),
                    'size': part.get('body', {}).get('size', 0),
                    'attachment_id': part.get('body', {}).get('attachmentId', '')
                })
            
            if 'parts' in part:
                for subpart in part['parts']:
                    process_part(subpart)
        
        if 'parts' in payload:
            for part in payload['parts']:
                process_part(part)
        
        return attachments
    
    def _extract_email(self, from_header: str) -> str:
        """Extract email address from From header"""
        import re
        match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', from_header)
        return match.group(0) if match else from_header
    
    def get_thread(self, thread_id: str) -> List[EmailMessage]:
        """Get all messages in a thread"""
        self.ensure_authenticated()
        
        try:
            thread = self.service.users().threads().get(
                userId='me',
                id=thread_id
            ).execute()
            
            messages = []
            for msg in thread.get('messages', []):
                email = self._parse_message(msg)
                if email:
                    messages.append(email)
            
            return messages
        except HttpError as e:
            print(f"Error fetching thread {thread_id}: {e}")
            return []
    
    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: Optional[List[str]] = None,
        thread_id: Optional[str] = None
    ) -> Dict:
        """Send an email"""
        self.ensure_authenticated()
        
        message = MIMEMultipart()
        message['To'] = to
        message['Subject'] = subject
        if cc:
            message['Cc'] = ', '.join(cc)
        
        # Attach body
        body_part = MIMEText(body, 'plain')
        message.attach(body_part)
        
        # Encode and send
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        body_params = {'raw': raw_message}
        if thread_id:
            body_params['threadId'] = thread_id
        
        try:
            sent = self.service.users().messages().send(
                userId='me',
                body=body_params
            ).execute()
            
            return {
                'success': True,
                'message_id': sent['id'],
                'thread_id': sent['threadId']
            }
        except HttpError as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def create_draft(
        self,
        to: str,
        subject: str,
        body: str,
        thread_id: Optional[str] = None
    ) -> Dict:
        """Create a draft email"""
        self.ensure_authenticated()
        
        message = MIMEMultipart()
        message['To'] = to
        message['Subject'] = subject
        
        body_part = MIMEText(body, 'plain')
        message.attach(body_part)
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        draft_body = {'message': {'raw': raw_message}}
        if thread_id:
            draft_body['message']['threadId'] = thread_id
        
        try:
            draft = self.service.users().drafts().create(
                userId='me',
                body=draft_body
            ).execute()
            
            return {
                'success': True,
                'draft_id': draft['id'],
                'message_id': draft['message']['id']
            }
        except HttpError as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def send_draft(self, draft_id: str) -> Dict:
        """Send an existing draft"""
        self.ensure_authenticated()
        
        try:
            sent = self.service.users().drafts().send(
                userId='me',
                body={'id': draft_id}
            ).execute()
            
            return {
                'success': True,
                'message_id': sent['id'],
                'thread_id': sent['threadId']
            }
        except HttpError as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def modify_labels(
        self,
        message_id: str,
        add_labels: Optional[List[str]] = None,
        remove_labels: Optional[List[str]] = None
    ) -> bool:
        """Add or remove labels from a message"""
        self.ensure_authenticated()
        
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={
                    'addLabelIds': add_labels or [],
                    'removeLabelIds': remove_labels or []
                }
            ).execute()
            return True
        except HttpError as e:
            print(f"Error modifying labels: {e}")
            return False
    
    def get_sent_emails(
        self,
        days: int = 30,
        max_results: int = 100
    ) -> List[EmailMessage]:
        """Get sent emails for voice analysis"""
        self.ensure_authenticated()
        
        after_date = datetime.now() - timedelta(days=days)
        query = f"in:sent after:{after_date.strftime('%Y/%m/%d')}"
        
        return self.list_emails(query=query, max_results=max_results)
    
    def get_unread_count(self) -> int:
        """Get count of unread messages"""
        self.ensure_authenticated()
        
        try:
            results = self.service.users().labels().get(
                userId='me',
                id='UNREAD'
            ).execute()
            return results.get('messagesUnread', 0)
        except HttpError:
            return 0
    
    def search_emails(self, query: str, max_results: int = 50) -> List[EmailMessage]:
        """Search emails with Gmail query syntax"""
        return self.list_emails(query=query, max_results=max_results)
