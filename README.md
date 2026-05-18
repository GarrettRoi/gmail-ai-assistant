# Gmail AI Assistant - Production Ready

AI-powered Gmail management with department-scoped deployment.

## Quick Deploy

See [DEPLOYMENT.md](DEPLOYMENT.md) for full instructions.

```bash
# Deploy for Sales department
railway init --name gmail-ai-sales
railway add --database postgresql
railway variables --set DEPARTMENT_ID=sales --set DEPARTMENT_NAME="Sales Team"
railway variables --set OPENAI_API_KEY=sk-...
railway up
```

# Gmail AI Assistant

An intelligent Gmail inbox manager with **AI-powered voice analysis**, **priority contact management**, and **workspace-aware context**. Designed to help AI assistants (and humans!) manage email communications effectively.

## 🌟 Key Features

### 1. 🎭 **Writing Voice Analysis**
The system automatically analyzes your sent emails daily to learn your unique writing style:
- Greeting patterns (formal, casual, professional)
- Sentence structure preferences
- Vocabulary level and industry terminology
- Formality, enthusiasm, and directness scores
- Common phrases and sign-offs
- Emoji usage patterns

**Editable Profile**: Users can manually adjust voice characteristics to refine the AI's responses.

### 2. 👑 **Priority Contacts System**
Set up priority contacts with different urgency levels:
- **Critical**: CEO, emergency contacts
- **High**: Direct manager, HR, Finance, Legal
- **Medium**: Key clients, important colleagues
- **Custom**: Define your own urgency levels

Automatic tracking ensures priority emails get immediate attention with configurable response time expectations.

### 3. 🛠️ **Dynamic Response Options**
For every incoming email, the system generates multiple response options based on real-world scenarios:

| Scenario | Options Generated |
|----------|-------------------|
| **Report requested** | "Send existing report" / "I'll need to create it" / "I have it in Power BI instead" |
| **Meeting requested** | "I'm available" / "Suggest alternatives" / "Need to check calendar" |
| **Information needed** | "Send info now" / "Gather from team first" / "Partial info available" |
| **Action requested** | "Will do now" / "Can do tomorrow" / "Need to delegate this" |

Each option includes confidence scores and previews the actual email content.

### 4. 🧠 **Workspace Context Awareness**
A sophisticated context system that learns your organization's unique patterns:

**Software/Platform Mapping:**
```
"When someone asks for an Excel file, I typically send Google Sheets"
"When someone asks for a 'report', I actually send InfoMaker output"
"When someone asks for a dashboard, I send Power BI"
```

**Industry Terminology Tracking:**
The system recognizes terms like "Infomaker", "Power BI", "Salesforce", etc., and knows:
- What data is in each system
- What formats content comes in
- When to suggest alternatives
- How to explain to recipients

### 5. ⏰ **Smart Cron Jobs**
Automated background tasks:

| Task | Schedule | Description |
|------|----------|-------------|
| **Inbox Review** | Every 4 hours | Categorize unread, flag priority contacts |
| **Priority Check** | Hourly | Alert on overdue priority responses |
| **Sorting Suggestions** | Daily 9am | Suggest labels/filters based on patterns |
| **Filter Evaluation** | Weekly Monday | Review filter effectiveness |
| **Voice Update** | Daily 2am | Refresh profile from sent emails |
| **Context Review** | Weekly Sunday | Detect new equivalency patterns |

---

## 🚀 Deployment Options

### Option 1: Railway (Recommended)

1. **Fork/clone this repo**
2. **Connect to Railway:**
   ```bash
   railway login
   railway link
   ```
3. **Add environment variables** in Railway dashboard:
   - `OPENAI_API_KEY`
   - `GMAIL_CREDENTIALS_PATH`
   - `PORT`
4. **Upload Gmail Credentials:**
   - Go to Google Cloud Console > APIs & Services > Credentials
   - Download OAuth 2.0 credentials
   - Upload to Railway volume or use `railway add`

**Advantages:** Persistent storage, easy cron jobs, no code changes needed

### Option 2: AWS Lambda

1. **Install SAM CLI**
2. **Deploy:**
   ```bash
   sam build
   sam deploy --guided
   ```
3. **First-time authentication:**
   - Lambda will generate an OAuth URL
   - Authenticate and paste the token
   - Store in AWS Secrets Manager

**Advantages:** Serverless cost model, auto-scaling, pay-per-use

---

## 🌐 API Endpoints

### REST API

**Emails:**
```
GET  /api/v1/emails/unread           # List unread emails
GET  /api/v1/emails/{email_id}       # Get email details
GET  /api/v1/emails/{id}/thread      # Get conversation thread
POST /api/v1/emails/{id}/analyze     # Analyze & get response options
POST /api/v1/drafts/create           # Create draft from option
POST /api/v1/drafts/{id}/send        # Send draft
```

**Priority Contacts:**
```
GET    /api/v1/contacts              # List priority contacts
POST   /api/v1/contacts              # Add priority contact
DELETE /api/v1/contacts/{email}      # Remove contact
GET    /api/v1/contacts/pending      # Pending responses
```

**Context Management:**
```
GET  /api/v1/context/equivalents     # List equivalencies
POST /api/v1/context/equivalents     # Add equivalency: "Excel" -> "Google Sheets"
GET  /api/v1/context/software         # List workspace software
POST /api/v1/context/software        # Add software info
```

**Voice Profile:**
```
GET  /api/v1/voice/profile           # Get voice profile
POST /api/v1/voice/analyze           # Trigger analysis
POST /api/v1/voice/profile/edit      # Edit profile
```

**Cron Tasks:**
```
GET    /api/v1/cron/tasks            # List scheduled tasks
POST   /api/v1/cron/tasks/{id}/pause
POST   /api/v1/cron/tasks/{id}/resume
POST   /api/v1/cron/tasks/{id}/schedule
```

### MCP (Model Context Protocol)

The server exposes tools compatible with MCP-compliant AI assistants:

**Available Tools:**
- `list_unread_emails` - List unread with priority filtering
- `analyze_email` - Get draft options for an email
- `create_draft` - Create Gmail draft from selected option
- `send_draft` - Send an existing draft
- `add_priority_contact` - Add priority contact
- `add_context_equivalent` - Teach equivalencies
- `add_workspace_software` - Add software context
- `search_emails` - Search with Gmail query syntax
- `modify_email_labels` - Label management

**SSE Endpoint:** `/mcp/sse`

---

## 📝 Setup

### 1. Google Cloud Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the Gmail API
4. Create OAuth 2.0 credentials
5. Download `credentials.json`
6. Add yourself as a test user (for unverified app)

### 2. Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-...
GMAIL_CREDENTIALS_PATH=./credentials/credentials.json

# Optional
GMAIL_TOKEN_PATH=./credentials/token.json
DATA_DIR=./data
CRON_REVIEW_SCHEDULE="0 */4 * * *"
CRON_SORTING_SCHEDULE="0 9 * * *"
CRON_TIMEZONE=UTC
PORT=8000
```

### 3. Local Development

```bash
pip install -r requirements.txt
python -m src.gmail_ai_assistant.main

# First run will prompt for Gmail OAuth
```

---

## 🎨 Workspace Context Examples

### Example: Report Request

**Incoming Email:**
> "Can you send me the sales report?"

**System Context:**
```json
{
  "software_detected": ["InfoMaker", "Power BI"],
  "equivalencies": [
    {"requested": "report", "actually_sends": "InfoMaker export"}
  ]
}
```

**Response Options Generated:**
1. "Here's the InfoMaker sales report" (has it ready)
2. "I have the Power BI dashboard I can share" (alternative)
3. "I'll need to generate that in InfoMaker - give me 1 hour" (need time)
4. "Do you mean the weekly summary or the detailed breakdown?" (clarify)

---

## 📖 Documentation

- [MCP Specification](https://spec.modelcontextprotocol.io/)
- [Gmail API Reference](https://developers.google.com/gmail/api/reference/rest)
- [Railway Docs](https://docs.railway.app/)
- [AWS SAM Docs](https://docs.aws.amazon.com/serverless-application-model/)

---

## 🗄️ Project Structure

```
gmail-ai-assistant/
├── src/
│   └── gmail_ai_assistant/
│       ├── main.py              # FastAPI application
│       ├── config.py            # Settings management
│       ├── api/
│       │   └── routes.py        # REST API endpoints
│       ├── mcp/
│       │   └── server.py        # MCP server
│       ├── services/
│       │   ├── gmail_service.py
│       │   ├── voice_analyzer.py
│       │   ├── context_manager.py
│       │   ├── priority_manager.py
│       │   ├── draft_generator.py
│       │   └── cron_scheduler.py
│       ├── models/
│       └── utils/
├── lambda/                    # AWS Lambda handler
├── railway.yaml              # Railway config
├── template.yaml             # AWS SAM template
├── requirements.txt
├── Procfile
└── README.md
```

---

## 🚨 Security Notes

- Gmail tokens are stored in `credentials/` directory
- In production, use AWS Secrets Manager or Railway volumes
- OAuth consent screen must be configured for production
- Review token scopes before deployment

---

## 🤖 Using with Claude/Cursor/Any MCP Client

1. **Add to Claude Desktop:**
   ```json
   {
     "mcpServers": {
       "gmail-assistant": {
         "command": "npx",
         "args": ["-y", "@anthropic/mcp-proxy", "https://your-app.url/mcp/sse"]
       }
     }
   }
   ```

2. **Or use HTTP transport:**
   Point MCP client to `https://your-app.url/mcp/sse`

3. **Test with:**
   - "List my unread emails"
   - "Analyze the email from my boss"
   - "Create a draft response using option 2"
   - "Show my priority contacts"

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/garrettroi/gmail-ai-assistant/issues)
- **Discussions**: [GitHub Discussions](https://github.com/garrettroi/gmail-ai-assistant/discussions)

---

## 📘 License

MIT License - See LICENSE file

---

**Built with** ❤️ **by the Distributed Developer Cluster**
