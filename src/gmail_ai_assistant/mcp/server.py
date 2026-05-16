"""MCP Server - Model Context Protocol server for AI assistant integration"""

import json
import asyncio
from typing import Dict, List, Optional, Any, AsyncIterator
from contextlib import asynccontextmanager

from mcp.server import Server
from mcp.types import Resource, Tool, TextContent, ImageContent, EmbeddedResource
from mcp.server.sse import SseServerTransport


class MCPServer:
    """MCP server for Gmail AI Assistant"""
    
    def __init__(
        self,
        gmail_service,
        voice_analyzer,
        context_manager,
        priority_manager,
        draft_generator
    ):
        self.gmail_service = gmail_service
        self.voice_analyzer = voice_analyzer
        self.context_manager = context_manager
        self.priority_manager = priority_manager
        self.draft_generator = draft_generator
        
        self.server = Server("gmail-ai-assistant")
        self._setup_handlers()
        
    def _setup_handlers(self):
        """Set up MCP request handlers"""
        
        @self.server.list_resources()
        async def handle_list_resources() -> List[Resource]:
            """List available resources"""
            return [
                Resource(
                    uri="mcp://gmail/unread",
                    name="Unread Emails",
                    description="Current unread email count and summary",
                    mimeType="application/json"
                ),
                Resource(
                    uri="mcp://priority/pending",
                    name="Pending Priority Responses",
                    description="List of emails waiting for response from priority contacts",
                    mimeType="application/json"
                ),
                Resource(
                    uri="mcp://voice/profile",
                    name="Voice Profile",
                    description="Current writing voice analysis",
                    mimeType="application/json"
                ),
                Resource(
                    uri="mcp://context/equivalents",
                    name="Workspace Equivalencies",
                    description="Common software/platform equivalencies",
                    mimeType="application/json"
                )
            ]
        
        @self.server.read_resource()
        async def handle_read_resource(uri: str) -> str:
            """Read a resource"""
            
            if uri == "mcp://gmail/unread":
                self.gmail_service.ensure_authenticated()
                count = self.gmail_service.get_unread_count()
                
                # Get priority unread
                unread = self.gmail_service.list_emails(
                    query="is:unread",
                    max_results=20
                )
                priority_unread = [
                    {
                        "id": e.id,
                        "subject": e.subject[:50],
                        "from": e.sender_email,
                        "is_priority": self.priority_manager.is_priority_contact(e.sender_email)
                    }
                    for e in unread
                    if self.priority_manager.is_priority_contact(e.sender_email)
                ]
                
                return json.dumps({
                    "unread_count": count,
                    "priority_unread": priority_unread,
                    "timestamp": str(asyncio.get_event_loop().time())
                }, indent=2)
            
            elif uri == "mcp://priority/pending":
                pending = self.priority_manager.get_pending_responses()
                return json.dumps(pending, indent=2)
            
            elif uri == "mcp://voice/profile":
                if self.voice_analyzer.profile:
                    return json.dumps(self.voice_analyzer.profile.to_dict(), indent=2)
                return json.dumps({"status": "No voice profile yet"}, indent=2)
            
            elif uri == "mcp://context/equivalents":
                equivalents = self.context_manager.get_common_equivalents()
                return json.dumps(
                    [eq.to_dict() for eq in equivalents[:10]], 
                    indent=2
                )
            
            raise ValueError(f"Unknown resource: {uri}")
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available tools"""
            return [
                Tool(
                    name="list_unread_emails",
                    description="List unread emails with optional filtering",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum emails to return (default: 10)",
                                "default": 10
                            },
                            "priority_only": {
                                "type": "boolean",
                                "description": "Only show emails from priority contacts",
                                "default": False
                            }
                        }
                    }
                ),
                Tool(
                    name="analyze_email",
                    description="Analyze an email and generate response options",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_id": {
                                "type": "string",
                                "description": "ID of the email to analyze"
                            }
                        },
                        "required": ["email_id"]
                    }
                ),
                Tool(
                    name="get_email_thread",
                    description="Get conversation history for an email thread",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "thread_id": {
                                "type": "string",
                                "description": "Thread ID to retrieve"
                            }
                        },
                        "required": ["thread_id"]
                    }
                ),
                Tool(
                    name="create_draft",
                    description="Create a draft email response",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_id": {
                                "type": "string",
                                "description": "ID of email being replied to"
                            },
                            "option_id": {
                                "type": "string",
                                "description": "Option to apply (from analyze_email)"
                            },
                            "custom_edits": {
                                "type": "string",
                                "description": "Optional custom edits to apply"
                            }
                        },
                        "required": ["email_id", "option_id"]
                    }
                ),
                Tool(
                    name="send_draft",
                    description="Send an existing draft",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "draft_id": {
                                "type": "string",
                                "description": "ID of draft to send"
                            }
                        },
                        "required": ["draft_id"]
                    }
                ),
                Tool(
                    name="search_emails",
                    description="Search emails using Gmail query syntax",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Gmail search query"
                            },
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum results",
                                "default": 10
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="add_priority_contact",
                    description="Add a new priority contact",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email": {"type": "string"},
                            "name": {"type": "string"},
                            "role": {"type": "string"},
                            "template": {
                                "type": "string",
                                "enum": ["ceo", "boss", "hr", "finance", "legal", "client", "colleague", "custom"],
                                "description": "Template to use"
                            }
                        },
                        "required": ["email", "name", "template"]
                    }
                ),
                Tool(
                    name="add_context_equivalent",
                    description="Add a workspace equivalency (e.g., 'when asked for Excel, send Google Sheets')",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "requested": {
                                "type": "string",
                                "description": "What they ask for"
                            },
                            "actually_sends": {
                                "type": "string",
                                "description": "What you actually send"
                            },
                            "context": {
                                "type": "string",
                                "description": "Example context"
                            }
                        },
                        "required": ["requested", "actually_sends"]
                    }
                ),
                Tool(
                    name="add_workspace_software",
                    description="Add information about workplace software",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "purpose": {"type": "string"},
                            "output_formats": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "equivalents": {
                                "type": "array", 
                                "items": {"type": "string"},
                                "description": "What other software this is equivalent to"
                            }
                        },
                        "required": ["name", "purpose"]
                    }
                ),
                Tool(
                    name="get_draft_options",
                    description="Get response options for an email that has been analyzed",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "draft_id": {
                                "type": "string",
                                "description": "ID from analyze_email"
                            }
                        },
                        "required": ["draft_id"]
                    }
                ),
                Tool(
                    name="modify_email_labels",
                    description="Add or remove labels from an email",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_id": {"type": "string"},
                            "add_labels": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "remove_labels": {
                                "type": "array",
                                "items": {"type": "string"}
                            }
                        },
                        "required": ["email_id"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict) -> List[TextContent]:
            """Handle tool calls"""
            self.gmail_service.ensure_authenticated()
            
            try:
                if name == "list_unread_emails":
                    max_results = arguments.get("max_results", 10)
                    priority_only = arguments.get("priority_only", False)
                    
                    unread = self.gmail_service.list_emails(
                        query="is:unread",
                        max_results=max_results * 2  # Get extra for filtering
                    )
                    
                    if priority_only:
                        unread = [
                            e for e in unread 
                            if self.priority_manager.is_priority_contact(e.sender_email)
                        ]
                    
                    unread = unread[:max_results]
                    
                    results = [
                        {
                            "id": e.id,
                            "subject": e.subject,
                            "sender": e.sender,
                            "sender_email": e.sender_email,
                            "snippet": e.snippet[:100],
                            "date": e.date.isoformat(),
                            "is_priority": self.priority_manager.is_priority_contact(e.sender_email)
                        }
                        for e in unread
                    ]
                    
                    return [TextContent(type="text", text=json.dumps(results, indent=2))]
                
                elif name == "analyze_email":
                    email_id = arguments["email_id"]
                    email = self.gmail_service.get_message(email_id)
                    
                    if not email:
                        return [TextContent(type="text", text=f"Email {email_id} not found")]
                    
                    draft = await self.draft_generator.analyze_and_generate_options(
                        email, self.gmail_service
                    )
                    
                    result = {
                        "draft_id": f"{draft.thread_id}_{int(draft.generated_at.timestamp())}",
                        "email": {
                            "id": email.id,
                            "subject": email.subject,
                            "sender": email.sender
                        },
                        "context_summary": draft.context_summary,
                        "options": [opt.to_dict() for opt in draft.options],
                        "recommended": draft.recommended_option
                    }
                    
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "get_email_thread":
                    thread_id = arguments["thread_id"]
                    thread = self.gmail_service.get_thread(thread_id)
                    
                    results = [
                        {
                            "id": e.id,
                            "sender": e.sender,
                            "body": e.body[:500],
                            "date": e.date.isoformat()
                        }
                        for e in thread
                    ]
                    
                    return [TextContent(type="text", text=json.dumps(results, indent=2))]
                
                elif name == "create_draft":
                    email_id = arguments["email_id"]
                    option_id = arguments["option_id"]
                    custom_edits = arguments.get("custom_edits")
                    
                    # Find cached draft
                    # In production, would use proper storage
                    draft = None
                    for key, d in self.draft_generator.draft_cache.items():
                        if d.email_id == email_id:
                            draft = d
                            break
                    
                    if not draft:
                        return [TextContent(type="text", text="Draft not found. Run analyze_email first.")]
                    
                    option = next((o for o in draft.options if o.id == option_id), None)
                    if not option:
                        return [TextContent(type="text", text=f"Option {option_id} not found")]
                    
                    result = await self.draft_generator.apply_option(
                        draft, option_id, custom_edits
                    )
                    
                    if result["success"]:
                        # Create actual Gmail draft
                        draft_result = self.gmail_service.create_draft(
                            to=result["to"],
                            subject=result["subject"],
                            body=result["final_message"],
                            thread_id=draft.thread_id
                        )
                        
                        return [TextContent(
                            type="text",
                            text=json.dumps({
                                "success": True,
                                "draft_id": draft_result.get("draft_id"),
                                "preview": result["final_message"]
                            }, indent=2)
                        )]
                    
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "send_draft":
                    draft_id = arguments["draft_id"]
                    result = self.gmail_service.send_draft(draft_id)
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "search_emails":
                    query = arguments["query"]
                    max_results = arguments.get("max_results", 10)
                    
                    results = self.gmail_service.search_emails(query, max_results)
                    
                    emails = [
                        {
                            "id": e.id,
                            "subject": e.subject,
                            "sender": e.sender,
                            "date": e.date.isoformat()
                        }
                        for e in results
                    ]
                    
                    return [TextContent(type="text", text=json.dumps(emails, indent=2))]
                
                elif name == "add_priority_contact":
                    from gmail_ai_assistant.services.priority_manager import PriorityContact
                    
                    contact = self.priority_manager.add_contact_from_template(
                        email=arguments["email"],
                        name=arguments["name"],
                        template=arguments["template"]
                    )
                    
                    return [TextContent(
                        type="text",
                        text=json.dumps({
                            "success": True,
                            "contact": contact.to_dict()
                        }, indent=2)
                    )]
                
                elif name == "add_context_equivalent":
                    self.context_manager.add_equivalent(
                        requested=arguments["requested"],
                        actually_sends=arguments["actually_sends"],
                        context=arguments.get("context", "")
                    )
                    
                    await self.context_manager.save()
                    
                    return [TextContent(
                        type="text",
                        text=json.dumps({
                            "success": True,
                            "message": f"Added: when asked for '{arguments['requested']}', will suggest sending '{arguments['actually_sends']}'"
                        }, indent=2)
                    )]
                
                elif name == "add_workspace_software":
                    from gmail_ai_assistant.services.context_manager import SoftwareInfo
                    
                    software = SoftwareInfo(
                        name=arguments["name"],
                        purpose=arguments["purpose"],
                        typical_output_formats=arguments.get("output_formats", []),
                        common_data_types=[],
                        typical_usage_contexts=[],
                        equivalents=arguments.get("equivalents", [])
                    )
                    
                    self.context_manager.add_software(software)
                    await self.context_manager.save()
                    
                    return [TextContent(
                        type="text",
                        text=json.dumps({
                            "success": True,
                            "message": f"Added software: {arguments['name']}"
                        }, indent=2)
                    )]
                
                elif name == "modify_email_labels":
                    result = self.gmail_service.modify_labels(
                        arguments["email_id"],
                        arguments.get("add_labels"),
                        arguments.get("remove_labels")
                    )
                    
                    return [TextContent(
                        type="text",
                        text=json.dumps({
                            "success": result,
                            "email_id": arguments["email_id"]
                        }, indent=2)
                    )]
                
                else:
                    return [TextContent(type="text", text=f"Unknown tool: {name}")]
            
            except Exception as e:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": str(e),
                        "tool": name
                    }, indent=2)
                )]
    
    def get_sse_app(self):
        """Get SSE transport app for FastAPI"""
        transport = SseServerTransport("/mcp/message")
        
        async def handle_sse(request):
            async with transport.connect_sse(
                request.scope, request.receive, request.response
            ) as streams:
                await self.server.run(
                    streams[0], streams[1], self.server.create_initialization_options()
                )
        
        return handle_sse
    
    async def handle_message(self, scope, receive, send):
        """Handle MCP message endpoint"""
        # This would be connected to /mcp/message
        pass
