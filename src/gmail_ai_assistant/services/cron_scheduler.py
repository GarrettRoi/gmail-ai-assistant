"""Cron Scheduler - Handles scheduled email review, sorting, and filter evaluation"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger


class TaskType(Enum):
    INBOX_REVIEW = "inbox_review"           # General inbox review
    PRIORITY_CHECK = "priority_check"        # Check for priority contacts
    SORTING_SUGGESTION = "sorting_suggestion"  # Suggest email sorting
    FILTER_EVAL = "filter_eval"            # Evaluate filter effectiveness
    VOICE_UPDATE = "voice_update"          # Update voice profile
    CONTEXT_REVIEW = "context_review"      # Review context accuracy


@dataclass
class ScheduledTask:
    """A scheduled task"""
    id: str
    task_type: TaskType
    schedule: str  # Cron expression
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    enabled: bool = True
    results: List[Dict] = field(default_factory=list)


class CronScheduler:
    """Scheduler for automated email management"""
    
    def __init__(
        self,
        gmail_service,
        voice_analyzer,
        draft_generator,
        priority_manager,
        config_path: str = "./data/cron_config.json"
    ):
        self.gmail_service = gmail_service
        self.voice_analyzer = voice_analyzer
        self.draft_generator = draft_generator
        self.priority_manager = priority_manager
        self.config_path = config_path
        
        # Scheduler
        self.scheduler = AsyncIOScheduler()
        self.tasks: Dict[str, ScheduledTask] = {}
        
        # Hooks for notifications
        self.notification_callback: Optional[Callable] = None
        
    def set_notification_callback(self, callback: Callable):
        """Set callback for sending notifications"""
        self.notification_callback = callback
    
    async def start(self):
        """Start the scheduler"""
        self._load_config()
        self._schedule_default_tasks()
        self.scheduler.start()
        print("🔄 Cron scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        print("🔴 Cron scheduler stopped")
    
    def _load_config(self):
        """Load scheduled task configuration"""
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
                for task_data in data.get('tasks', []):
                    task = ScheduledTask(
                        id=task_data['id'],
                        task_type=TaskType(task_data['task_type']),
                        schedule=task_data['schedule'],
                        last_run=datetime.fromisoformat(task_data['last_run']) if task_data.get('last_run') else None,
                        next_run=datetime.fromisoformat(task_data['next_run']) if task_data.get('next_run') else None,
                        enabled=task_data.get('enabled', True)
                    )
                    self.tasks[task.id] = task
        except FileNotFoundError:
            pass
    
    def _save_config(self):
        """Save scheduled task configuration"""
        import os
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        
        data = {
            'tasks': [
                {
                    'id': task.id,
                    'task_type': task.task_type.value,
                    'schedule': task.schedule,
                    'last_run': task.last_run.isoformat() if task.last_run else None,
                    'next_run': task.next_run.isoformat() if task.next_run else None,
                    'enabled': task.enabled
                }
                for task in self.tasks.values()
            ]
        }
        
        with open(self.config_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _schedule_default_tasks(self):
        """Set up default scheduled tasks"""
        
        # Inbox review - every 4 hours
        self.add_task(
            "inbox_review",
            TaskType.INBOX_REVIEW,
            "0 */4 * * *",  # Every 4 hours
            self._run_inbox_review
        )
        
        # Priority check - hourly
        self.add_task(
            "priority_check",
            TaskType.PRIORITY_CHECK,
            "0 * * * *",  # Hourly
            self._run_priority_check
        )
        
        # Sorting suggestions - daily at 9am
        self.add_task(
            "sorting_suggestion",
            TaskType.SORTING_SUGGESTION,
            "0 9 * * *",  # 9am daily
            self._run_sorting_suggestion
        )
        
        # Filter evaluation - weekly Monday 10am
        self.add_task(
            "filter_eval",
            TaskType.FILTER_EVAL,
            "0 10 * * 1",  # Monday 10am
            self._run_filter_evaluation
        )
        
        # Voice profile update - daily at 2am
        self.add_task(
            "voice_update",
            TaskType.VOICE_UPDATE,
            "0 2 * * *",  # 2am daily
            self._run_voice_update
        )
        
        # Context review - weekly Sunday 8am
        self.add_task(
            "context_review",
            TaskType.CONTEXT_REVIEW,
            "0 8 * * 0",  # Sunday 8am
            self._run_context_review
        )
    
    def add_task(self, task_id: str, task_type: TaskType, schedule: str, handler: Callable):
        """Add a scheduled task"""
        
        task = ScheduledTask(
            id=task_id,
            task_type=task_type,
            schedule=schedule
        )
        self.tasks[task_id] = task
        
        # Schedule in APScheduler
        trigger = CronTrigger.from_crontab(schedule)
        self.scheduler.add_job(
            funchandler=handler,
            trigger=trigger,
            id=task_id,
            replace_existing=True
        )
        
        self._save_config()
    
    async def _run_inbox_review(self):
        """Run inbox review - check for unread emails and categorize"""
        print(f"[{datetime.now()}] Running inbox review...")
        
        try:
            self.gmail_service.ensure_authenticated()
            
            # Get unread emails
            unread = self.gmail_service.list_emails(
                query="is:unread",
                max_results=50
            )
            
            review_results = {
                'timestamp': datetime.now().isoformat(),
                'total_unread': len(unread),
                'categorized': [],
                'priority_flagged': []
            }
            
            for email in unread:
                # Check if from priority contact
                contact = self.priority_manager.detect_contact_from_email(email)
                
                if contact:
                    self.priority_manager.record_incoming_email(
                        email.sender_email,
                        email.subject
                    )
                    
                    review_results['priority_flagged'].append({
                        'id': email.id,
                        'from': email.sender,
                        'subject': email.subject,
                        'role': contact.role,
                        'priority': contact.priority_level.name
                    })
                    
                    # Send notification for high priority
                    if contact.priority_level.value >= 4:  # HIGH or CRITICAL
                        await self._send_notification(
                            "🔴 Priority Email",
                            f"{contact.role}: {email.subject}"
                        )
                
                # Get context for categorization
                context = self.gmail_service.context_manager.analyze_email_for_context(email)
                review_results['categorized'].append({
                    'id': email.id,
                    'subject': email.subject,
                    'category': email.category or 'general',
                    'software_detected': [s.name for s in context.get('relevant_software', [])]
                })
            
            # Store results
            self.tasks['inbox_review'].results.append(review_results)
            self.tasks['inbox_review'].last_run = datetime.now()
            self._save_config()
            
            print(f"  ✓ Reviewed {len(unread)} emails, flagged {len(review_results['priority_flagged'])} priority")
            
        except Exception as e:
            print(f"  ✗ Inbox review failed: {e}")
    
    async def _run_priority_check(self):
        """Quick check for pending priority responses"""
        print(f"[{datetime.now()}] Running priority check...")
        
        try:
            pending = self.priority_manager.get_pending_responses()
            
            urgent = [
                p for p in pending 
                if p['hours_waiting'] > 4 or p['priority'] >= 4
            ]
            
            if urgent:
                await self._send_notification(
                    "⚠️ Pending Priority Responses",
                    f"{len(urgent)} responses waiting beyond expected timeframe"
                )
            
            self.tasks['priority_check'].last_run = datetime.now()
            self._save_config()
            
            print(f"  ✓ Checked {len(pending)} pending responses, {len(urgent)} urgent")
            
        except Exception as e:
            print(f"  ✗ Priority check failed: {e}")
    
    async def _run_sorting_suggestion(self):
        """Analyze inbox and suggest sorting/filtering changes"""
        print(f"[{datetime.now()}] Running sorting suggestion...")
        
        try:
            self.gmail_service.ensure_authenticated()
            
            # Get emails from last 7 days
            week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y/%m/%d')
            recent = self.gmail_service.list_emails(
                query=f"after:{week_ago}",
                max_results=200
            )
            
            # Analyze patterns
            patterns = self._analyze_sorting_patterns(recent)
            
            suggestions = []
            
            # Suggest filters based on high-volume senders
            for sender, count in patterns['frequent_senders'].items():
                if count > 10 and not patterns['existing_filtered']:
                    suggestions.append({
                        'type': 'filter',
                        'description': f'High volume from {sender} ({count} emails)',
                        'recommendation': 'Create filter or auto-label'
                    })
            
            # Suggest labels for software types
            for software in patterns['software_mentions']:
                if patterns['software_mentions'][software] > 5:
                    suggestions.append({
                        'type': 'label',
                        'description': f'Recurring {software} related emails',
                        'recommendation': f'Label for {software}'
                    })
            
            result = {
                'timestamp': datetime.now().isoformat(),
                'emails_analyzed': len(recent),
                'suggestions': suggestions
            }
            
            self.tasks['sorting_suggestion'].results.append(result)
            self.tasks['sorting_suggestion'].last_run = datetime.now()
            self._save_config()
            
            if suggestions:
                await self._send_notification(
                    "📋 Sorting Suggestions",
                    f"{len(suggestions)} new suggestions available"
                )
            
            print(f"  ✓ Analyzed {len(recent)} emails, {len(suggestions)} suggestions")
            
        except Exception as e:
            print(f"  ✗ Sorting suggestion failed: {e}")
    
    def _analyze_sorting_patterns(self, emails: List) -> Dict:
        """Analyze emails for sorting patterns"""
        from collections import Counter
        
        sender_counts = Counter()
        software_mentions = Counter()
        
        for email in emails:
            sender_counts[email.sender_email] += 1
            
            # Check for software mentions
            body_text = f"{email.subject} {email.body}".lower()
            for sw_name in self.gmail_service.context_manager.software.keys():
                if sw_name.lower() in body_text:
                    software_mentions[sw_name] += 1
        
        return {
            'frequent_senders': dict(sender_counts.most_common(10)),
            'software_mentions': dict(software_mentions)
        }
    
    async def _run_filter_evaluation(self):
        """Evaluate effectiveness of current filters"""
        print(f"[{datetime.now()}] Running filter evaluation...")
        
        try:
            # Analyze spam folder for false positives
            # Analyze inbox for things that should be filtered
            
            # This is a simplified version - would need Gmail filter API
            # which doesn't fully expose user-created filters
            
            result = {
                'timestamp': datetime.now().isoformat(),
                'status': 'Evaluation requires manual review',
                'recommendations': [
                    'Review your Gmail filters in Settings > Filters',
                    'Check spam folder for missed priority emails',
                    'Consider creating filters for top 10 recurring senders'
                ]
            }
            
            self.tasks['filter_eval'].results.append(result)
            self.tasks['filter_eval'].last_run = datetime.now()
            self._save_config()
            
            print("  ✓ Filter evaluation completed")
            
        except Exception as e:
            print(f"  ✗ Filter evaluation failed: {e}")
    
    async def _run_voice_update(self):
        """Update voice profile from sent emails"""
        print(f"[{datetime.now()}] Running voice profile update...")
        
        try:
            await self.voice_analyzer.analyze_sent_emails(
                self.gmail_service,
                days=30
            )
            
            self.tasks['voice_update'].last_run = datetime.now()
            self._save_config()
            
            print("  ✓ Voice profile updated")
            
        except Exception as e:
            print(f"  ✗ Voice update failed: {e}")
    
    async def _run_context_review(self):
        """Review and suggest context improvements"""
        print(f"[{datetime.now()}] Running context review...")
        
        try:
            # Analyze recent emails to detect new equivalencies
            sent = self.gmail_service.get_sent_emails(days=7)
            
            new_detected = []
            for email in sent:
                # If email mentions "instead of" or "actually", might be an equivalency
                if 'instead of' in email.body.lower() or 'actually' in email.body.lower():
                    new_detected.append({
                        'subject': email.subject,
                        'snippet': email.snippet
                    })
            
            result = {
                'timestamp': datetime.now().isoformat(),
                'emails_reviewed': len(sent),
                'potential_new_equivalencies': new_detected
            }
            
            self.tasks['context_review'].results.append(result)
            self.tasks['context_review'].last_run = datetime.now()
            self._save_config()
            
            print(f"  ✓ Context review completed, {len(new_detected)} potential new patterns")
            
        except Exception as e:
            print(f"  ✗ Context review failed: {e}")
    
    async def _send_notification(self, title: str, message: str):
        """Send notification via configured callback"""
        if self.notification_callback:
            await self.notification_callback(title, message)
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get status of a scheduled task"""
        task = self.tasks.get(task_id)
        if not task:
            return None
        
        return {
            'id': task.id,
            'type': task.task_type.value,
            'schedule': task.schedule,
            'enabled': task.enabled,
            'last_run': task.last_run.isoformat() if task.last_run else None,
            'next_run': task.next_run.isoformat() if task.next_run else None,
            'recent_results': task.results[-5:] if task.results else []
        }
    
    def get_all_tasks(self) -> List[Dict]:
        """Get status of all tasks"""
        return [
            self.get_task_status(task_id) 
            for task_id in self.tasks.keys()
        ]
    
    def update_task_schedule(self, task_id: str, new_schedule: str) -> bool:
        """Update schedule for a task"""
        if task_id not in self.tasks:
            return False
        
        try:
            # Validate cron expression
            CronTrigger.from_crontab(new_schedule)
            
            # Update task
            old_task = self.tasks[task_id]
            
            # Remove old job
            self.scheduler.remove_job(task_id)
            
            # Add new job with updated schedule
            self.add_task(task_id, old_task.task_type, new_schedule, 
                         getattr(self, f'_run_{old_task.task_type.value}'))
            
            return True
        except Exception as e:
            print(f"Error updating schedule: {e}")
            return False
    
    def pause_task(self, task_id: str) -> bool:
        """Pause a scheduled task"""
        if task_id in self.tasks:
            self.tasks[task_id].enabled = False
            self.scheduler.pause_job(task_id)
            self._save_config()
            return True
        return False
    
    def resume_task(self, task_id: str) -> bool:
        """Resume a paused task"""
        if task_id in self.tasks:
            self.tasks[task_id].enabled = True
            self.scheduler.resume_job(task_id)
            self._save_config()
            return True
        return False
