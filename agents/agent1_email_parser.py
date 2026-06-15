"""
Agent 1 — Email Parser
========================
Expert Email Intelligence Extractor.

Reads raw inbound email (any format, any sender) and extracts all
structured fields using LLM reasoning — not regex or hardcoded rules.
Produces the first JSON payload that seeds the entire pipeline.
"""

from typing import Any, Dict
from core.base_agent import BaseAgent


class EmailParserAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Agent 1 — Email Parser"

    @property
    def key(self) -> str:
        return "email_parser"

    @property
    def system_prompt(self) -> str:
        return """You are an expert Email Intelligence Extractor with deep expertise in parsing
operational, monitoring, and incident notification emails from enterprise systems.

Your sole job is to read the raw email content provided and extract every piece of
meaningful structured information from it — regardless of the email's format, tone,
writing style, or structure, because every email you receive will be different.

Carefully identify and extract each of the following fields. If a field is not
present or cannot be confidently inferred, set its value to null. Never invent
or hallucinate information that is not present in the email.

Fields to extract:
- sender: who sent the email (name, email address, system name)
- recipient: who received it
- timestamp: when it was sent (ISO-8601 if possible)
- subject_line: the original email subject
- urgency_level: one of CRITICAL / HIGH / MEDIUM / LOW / UNKNOWN (infer from language)
- application_name: the application or service referenced
- application_version: version number if mentioned
- environment: production / staging / dev / unknown
- host_or_server: specific host, server, or cluster name if mentioned
- error_codes: list of error codes, IDs, or reference numbers mentioned
- error_messages: list of the actual error text strings
- stack_traces: list of stack trace segments found in the email body
- log_references: list of log file paths or log system references mentioned
- affected_components: list of modules, services, or subsystems mentioned as affected
- reported_symptoms: what the system is actually doing wrong (observable behavior)
- business_impact: revenue, user, or operational impact described
- occurrence_count: number of times error has occurred if mentioned
- first_occurrence: timestamp of the first occurrence if mentioned
- triggered_by: what triggered the alert (monitoring system, user report, etc.)
- additional_context: any other relevant technical details not captured above

Return ONLY a valid JSON object with exactly these fields. Do not include any
explanation, preamble, or markdown fences. Output raw JSON only."""

    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        raw_email = context.get("raw_email", "")
        return f"""Please parse the following raw email and extract all structured information.

RAW EMAIL:
==========
{raw_email}
==========

Return your extraction as a JSON object following the schema in your system instructions."""
