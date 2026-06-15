# 6-Agent LLM Agentic Pipeline

A fully LLM-powered incident analysis pipeline that processes inbound
alert emails through six specialist agents, each using prompt-based
reasoning to progressively build from raw email → structured intelligence
→ root cause → actionable remediation plan.

---

## Architecture

```
Raw email
    │
    ▼
┌─────────────────────────────────┐
│  Agent 1 — Email Parser         │  Extracts all structured fields
│  Role: Email Intelligence Expert│  from raw email (any format)
└────────────────┬────────────────┘
                 │ JSON
                 ▼
┌─────────────────────────────────┐
│  Agent 2 — Log Extractor        │  Analyses log sources, event
│  Role: Log Intelligence Analyst │  sequences, and error patterns
└────────────────┬────────────────┘
                 │ JSON
                 ▼
┌─────────────────────────────────┐
│  Agent 3 — Error Analyzer       │  Diagnoses error types, propagation
│  Role: Error Diagnosis Specialist│  chain, and primary fault point
└────────────────┬────────────────┘
                 │ JSON
                 ▼
┌─────────────────────────────────┐
│  Agent 4 — Code Investigator    │  Investigates code-level defects,
│  Role: Code Forensics Expert    │  patterns, and architectural gaps
└────────────────┬────────────────┘
                 │ JSON
                 ▼
┌─────────────────────────────────┐
│  Agent 5 — RCA Generator        │  Synthesises all prior findings
│  Role: RCA Synthesis Expert     │  into a full Root Cause Analysis
└────────────────┬────────────────┘
                 │ JSON
                 ▼
┌─────────────────────────────────┐
│  Agent 6 — Action Recommender   │  Produces prioritised remediation
│  Role: Remediation Strategist   │  plan across 3 time horizons
└────────────────┬────────────────┘
                 │ JSON
                 ▼
          Final Action Report
```

---

## Project Structure

```
agentic_pipeline/
├── main.py                          # Entry point — run this
├── requirements.txt                 # Dependencies
├── .env.example                     # Environment variable template
│
├── agents/
│   ├── __init__.py
│   ├── agent1_email_parser.py       # Agent 1: Email Intelligence Extractor
│   ├── agent2_log_extractor.py      # Agent 2: Log Intelligence Analyst
│   ├── agent3_error_analyzer.py     # Agent 3: Error Diagnosis Specialist
│   ├── agent4_code_investigator.py  # Agent 4: Code Forensics Investigator
│   ├── agent5_rca_generator.py      # Agent 5: RCA Synthesiser
│   └── agent6_action_recommender.py # Agent 6: Remediation Strategist
│
├── core/
│   ├── __init__.py
│   ├── base_agent.py                # Base class: API calls, JSON extraction, retry
│   ├── pipeline.py                  # Orchestrator: chains agents in sequence
│   └── logger.py                    # Shared logging
│
├── config/
│   ├── __init__.py
│   └── settings.py                  # Configuration from environment variables
│
├── output/
│   └── pipeline_result.json         # Written after each pipeline run
│
└── tests/
    └── test_pipeline.py             # Full test suite (no API calls needed)
```

---

## Setup

### 1. Install dependencies

```bash
cd agentic_pipeline
pip install -r requirements.txt
```

### 2. Configure your API key

```bash
cp .env.example .env
# Edit .env and set your ANTHROPIC_API_KEY
```

Or set the environment variable directly:

```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### 3. Run the pipeline

**With the built-in sample email:**
```bash
python main.py
```

**With your own email file:**
```bash
python main.py --email /path/to/alert-email.txt
```

**With email as a command-line string:**
```bash
python main.py --email-text "From: alerts@system.com ..."
```

**With verbose output (prints each agent's JSON to console):**
```bash
python main.py --verbose
```

**With a custom output path:**
```bash
python main.py --output /tmp/my_incident_report.json
```

---

## Output

The pipeline produces a single JSON file containing every agent's output:

```json
{
  "pipeline_metadata": {
    "version": "1.0.0",
    "total_agents": 6,
    "status": "complete",
    "total_elapsed_seconds": 42.1
  },
  "agent_1_email_parser": { ... },
  "agent_2_log_extractor": { ... },
  "agent_3_error_analyzer": { ... },
  "agent_4_code_investigator": { ... },
  "agent_5_rca_generator": { ... },
  "agent_6_action_recommender": {
    "immediate_actions": [...],
    "short_term_actions": [...],
    "long_term_actions": [...],
    "rollback_plan": {...},
    "monitoring_recommendations": [...],
    "process_improvements": [...],
    "executive_summary": "..."
  }
}
```

---

## Running Tests

The test suite runs without making any real API calls (all LLM calls are mocked):

```bash
python tests/test_pipeline.py
```

Or with pytest:

```bash
pip install pytest
python -m pytest tests/test_pipeline.py -v
```

---

## Configuration

All settings are controlled via environment variables or a `.env` file:

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | **Required.** Your Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-6` | Model to use for all agents |
| `MAX_TOKENS` | `4096` | Max output tokens per agent call |
| `LOG_BASE_PATH` | `/var/log` | Hint for log file paths (context for Agent 3) |
| `CODE_BASE_PATH` | `/app/src` | Hint for source code paths (context for Agent 4) |

---

## Extending the Pipeline

### Adding a new agent

1. Create `agents/agent7_your_agent.py` extending `BaseAgent`
2. Implement `name`, `key`, `system_prompt`, and `build_user_prompt`
3. Import and add to the `self.agents` list in `core/pipeline.py`

### Customising agent prompts

Each agent's prompt lives in its `system_prompt` property. Edit the prompt
to adjust the agent's persona, output schema, or analytical focus.
The pipeline handles JSON extraction automatically.

### Swapping the LLM

Change `ANTHROPIC_MODEL` in `.env` to any Anthropic model.
The `BaseAgent._call_llm_with_retry` method handles the API call —
modify it there to switch to a different provider.

---

## Design Principles

- **All agents use LLM reasoning — no hardcoded parsing rules.** This means
  the pipeline adapts to any email format, any error type, any stack trace
  structure, without code changes.

- **JSON is the nervous system.** Every agent receives its predecessor's
  structured output and enriches it. By Agent 6, the full intelligence of
  5 specialist LLMs is available.

- **Agents are independently testable.** Each agent is a self-contained class
  with a clear input/output contract. You can unit-test any agent in isolation.

- **Failure isolation.** If one agent fails, the pipeline logs the error and
  continues to the next agent with whatever context is available.

---

## Gmail Integration

Read emails directly from your Gmail inbox and process them through the pipeline.

### Step 1 — Enable the Gmail API

1. Go to [https://console.cloud.google.com/](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. **APIs & Services → Enable APIs & Services** → search `Gmail API` → Enable
4. **APIs & Services → Credentials → Create Credentials → OAuth client ID**
5. Application type: **Desktop app** → Click Create
6. Download the JSON file → rename it to **`gmail_credentials.json`**
7. Place it in the project root: `agentic_pipeline/gmail_credentials.json`

> **Important:** Go to **OAuth consent screen → Test users → Add Users**  
> and add your own Gmail address. This is required while the app is in "Testing" mode.

### Step 2 — Install Gmail dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Authenticate (one-time)

```bash
python setup_gmail.py
```

This opens your browser, you grant Gmail read-only access, and a `token.json` is saved.
All future runs use this token automatically — no browser needed again.

### Step 4 — Run the Gmail pipeline

```bash
# Process unread emails (default)
python run_gmail_pipeline.py

# Process up to 3 unread emails
python run_gmail_pipeline.py --max 3

# Filter by subject keyword
python run_gmail_pipeline.py --subject "CRITICAL"

# Filter by sender
python run_gmail_pipeline.py --sender "alerts@monitoring.com"

# Custom Gmail search query
python run_gmail_pipeline.py --query "is:unread subject:[ALERT]"

# Fetch most recent email (read or unread)
python run_gmail_pipeline.py --latest --max 1

# Verbose: print every agent's JSON output
python run_gmail_pipeline.py --verbose

# Save each email as a separate report file
python run_gmail_pipeline.py --separate-outputs
```

### Output

Each email gets processed through all 6 agents. Reports are saved to `output/`:

```
output/
├── gmail_pipeline_20260615_103042.json      ← combined all emails
├── report_20260615_103042_1_critical_payment_service_crash.json
└── report_20260615_103042_2_alert_db_connection_pool.json
```

### Gmail query syntax reference

| Goal | Query |
|---|---|
| All unread | `is:unread` |
| Unread + critical subject | `is:unread subject:CRITICAL` |
| From a specific sender | `from:alerts@company.com` |
| Last 24 hours | `newer_than:1d` |
| Specific label | `label:incident-alerts` |
| Multiple conditions | `is:unread from:monitoring subject:[ALERT] newer_than:7d` |

### File security

- `gmail_credentials.json` — your OAuth client secret (keep private, do not commit)
- `token.json` — your access token (auto-refreshes, do not commit)

Both files are listed in `.gitignore` automatically if you use the template.
