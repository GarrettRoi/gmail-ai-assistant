# Department Deployment Guide

## Overview
Deploy one Gmail AI Assistant instance per department. Each instance has isolated PostgreSQL database.

## Quick Start

```bash
# 1. Set up environment
export OPENAI_API_KEY=sk-your-key

# 2. Deploy Sales department
railway login
railway init --name gmail-ai-sales --environment production
railway add --database postgresql

# 3. Set variables  
railway variables --set DEPARTMENT_ID=sales
railway variables --set DEPARTMENT_NAME="Sales Team"
railway variables --set OPENAI_API_KEY=$OPENAI_API_KEY

# 4. Deploy
railway up
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| DATABASE_URL | Auto | PostgreSQL connection (Railway auto-sets) |
| OPENAI_API_KEY | Yes | OpenAI API key |
| DEPARTMENT_ID | Yes | Unique dept identifier |
| DEPARTMENT_NAME | Yes | Display name |

## Database Schema

Auto-created tables on first run:
- departments - Department config
- users - Gmail-connected users
- voice_profiles - Voice analysis
- priority_contacts - Priority mappings
- workspace_contexts - Department terminology
- draft_templates - Response templates
- audit_logs - Compliance tracking

## Scaling

| Users | Recommendation |
|-------|---------------|
| 1-20 | One instance |
| 20-50 | Monitor first |
| 50+ | Upgrade plan or split dept |

## Multiple Departments

Deploy separate instances:
- gmail-ai-sales.up.railway.app
- gmail-ai-marketing.up.railway.app
- gmail-ai-support.up.railway.app

Each isolated, independently scalable.
