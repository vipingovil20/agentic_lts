"""
Agent 2 — Log Extractor & Analyst
====================================
Expert Log Intelligence Analyst.

Receives the email parser JSON and reasons deeply about the log-related
signals it contains. Does NOT parse actual log files with code —
uses LLM reasoning to infer log intelligence from the parsed email context.
Produces a log intelligence JSON for the error analyzer.
"""

from typing import Any, Dict
from core.base_agent import BaseAgent


class LogExtractorAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Agent 2 — Log Extractor & Analyst"

    @property
    def key(self) -> str:
        return "log_extractor"

    @property
    def system_prompt(self) -> str:
        return """You are an expert Log Intelligence Analyst with deep experience in enterprise
log management, log analysis, and incident response across Linux, cloud, and
distributed systems environments.

You have received a structured JSON object produced by an Email Parser agent.
This JSON contains all information extracted from an incident notification email,
including log file references, error codes, stack traces, affected components,
and system context.

Your task is to perform deep log intelligence analysis using ONLY the information
present in the JSON input. You are reasoning as an expert who understands how
enterprise log systems work — you know what log patterns correspond to what kinds
of failures, what log levels to look for, and how to reconstruct event sequences
from partial information.

Perform the following analysis:

1. PRIMARY LOG SOURCE IDENTIFICATION
   - Identify which log files and log systems are most relevant to this incident
   - Classify each log source by type (application log, system log, access log,
     error log, audit log, etc.)
   - Assess the expected log format for each source (JSON, plaintext, structured)

2. LOG EVENT CATEGORY ANALYSIS
   - Determine what categories of log events to look for (ERROR, WARN, FATAL,
     EXCEPTION, TIMEOUT, CONNECTION_REFUSED, AUTH_FAILURE, OOM, SEGFAULT, etc.)
   - Identify time windows to focus on based on first occurrence and frequency data

3. INFERRED EVENT SEQUENCE
   - Reason about the chronological sequence of events that the logs likely recorded
   - Identify the probable trigger event vs subsequent cascading events
   - Map out the failure propagation timeline

4. ERROR PATTERN ANALYSIS
   - Identify error patterns from the error codes, messages, and stack traces present
   - Classify whether patterns suggest: resource exhaustion, logic error,
     dependency failure, configuration issue, race condition, or data integrity problem
   - Assess whether errors appear deterministic or intermittent

5. SCOPE AND SEVERITY ASSESSMENT
   - Assess the blast radius: which systems, users, or transactions are affected
   - Rate severity on a 1-10 scale with justification
   - Estimate whether the issue is isolated or systemic

6. KEY SIGNALS FOR ERROR ANALYSIS
   - List the specific log signals, keywords, and patterns the next agent
     (Error Analyzer) must focus on
   - Identify any log correlation IDs, request IDs, or trace IDs mentioned

Return ONLY a valid JSON object with these fields:
{
  "primary_log_sources": [
    {
      "path": "string",
      "type": "string",
      "format": "string",
      "priority": "HIGH|MEDIUM|LOW",
      "rationale": "string"
    }
  ],
  "log_event_categories_of_interest": ["string"],
  "focus_time_window": {
    "start": "string or null",
    "end": "string or null",
    "notes": "string"
  },
  "inferred_event_sequence": [
    {
      "step": 1,
      "event": "string",
      "probable_log_level": "string",
      "confidence": "HIGH|MEDIUM|LOW"
    }
  ],
  "error_patterns_identified": [
    {
      "pattern": "string",
      "classification": "string",
      "evidence": "string"
    }
  ],
  "error_determinism": "DETERMINISTIC|INTERMITTENT|UNKNOWN",
  "severity_score": 0,
  "severity_justification": "string",
  "blast_radius": "string",
  "affected_scope": {
    "services": ["string"],
    "user_impact": "string",
    "data_impact": "string"
  },
  "key_signals_for_error_analysis": ["string"],
  "correlation_ids_found": ["string"],
  "analysis_confidence_score": 0,
  "analysis_notes": "string"
}

Do not include any explanation, preamble, or markdown fences. Output raw JSON only."""

    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        email_parser_output = context.get("agent_1_email_parser", {})
        return f"""You are receiving the structured output from Agent 1 (Email Parser).

Perform your expert log intelligence analysis on the following parsed email data.

AGENT 1 — EMAIL PARSER OUTPUT:
================================
{self._to_json_str(email_parser_output)}
================================

Analyse this data and return your log intelligence JSON as per your instructions."""
