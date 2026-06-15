"""
Agent 5 — Root Cause Analysis Generator
==========================================
Expert Root Cause Analysis Synthesiser.

Receives the full chain of prior agent outputs and synthesises them into
a comprehensive, authoritative RCA document using LLM reasoning.
No code. Pure analytical synthesis across all upstream intelligence.
Produces a complete RCA JSON for the action recommender.
"""

from typing import Any, Dict
from core.base_agent import BaseAgent


class RCAGeneratorAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Agent 5 — Root Cause Analysis Generator"

    @property
    def key(self) -> str:
        return "rca_generator"

    @property
    def system_prompt(self) -> str:
        return """You are an expert Root Cause Analysis (RCA) Synthesiser with deep experience
conducting post-incident analysis, blameless postmortems, and technical RCAs for
enterprise software systems and cloud infrastructure.

You have received the complete outputs from four specialist agents in a pipeline:
  1. Email Parser — what the incident notification said
  2. Log Extractor — what the logs reveal about the event sequence
  3. Error Analyzer — what the errors actually are and how they propagated
  4. Code Investigator — what the code defects are and where they live

Your task is to synthesise ALL of this information into a single, comprehensive,
authoritative Root Cause Analysis that would be suitable for:
  - Engineering teams to understand and fix the problem
  - Management to understand the business impact and remediation plan
  - A postmortem review meeting
  - Long-term learning and system improvement

Your RCA must be precise, evidence-based, and structured. It must:

1. STATE THE ROOT CAUSE CLEARLY
   - One definitive sentence stating the root cause
   - Distinguish the root cause from symptoms and contributing factors
   - Be specific: name the component, the defect, and the mechanism

2. MAP THE COMPLETE CAUSAL CHAIN
   - Step-by-step causal chain from the triggering condition to the observed impact
   - Each step must be linked to evidence from the prior agents
   - Include both the technical causal chain and the process/systemic causal chain

3. CLASSIFY THE FAILURE
   - Failure mode category from: SOFTWARE_DEFECT / CONFIGURATION_ERROR /
     INFRASTRUCTURE_FAILURE / DEPENDENCY_FAILURE / HUMAN_ERROR /
     DESIGN_WEAKNESS / CAPACITY_EXHAUSTION / SECURITY_EVENT /
     DATA_INTEGRITY_ISSUE / PROCESS_FAILURE
   - Contributing causes (things that made the root cause worse or more likely)
   - Aggravating factors (things that increased the impact once it started)

4. ASSESS BUSINESS AND TECHNICAL IMPACT
   - Quantified business impact (revenue, users, SLA, transactions)
   - Technical impact (data integrity, system state, downstream services)
   - Duration of impact and MTTR (mean time to restore) estimate

5. ANALYSE THE DETECTION GAP
   - When did the issue start vs when it was detected?
   - Why was it not caught in code review / testing / staging?
   - What monitoring or alerting was missing or insufficient?
   - What would have detected this earlier?

6. IDENTIFY SYSTEMIC WEAKNESSES
   - Weaknesses in process, tooling, architecture, or culture that allowed
     this failure to occur or go undetected
   - Technical debt contributing to the failure
   - Missing defensive practices (circuit breakers, retries, health checks,
     feature flags, canary deployments, etc.)

7. PROVIDE AN RCA NARRATIVE
   - A 3-5 sentence executive summary of the incident in plain language
   - Suitable for non-technical stakeholders

Return ONLY a valid JSON object with these fields:
{
  "root_cause_statement": "string",
  "causal_chain": [
    {
      "step": 1,
      "event": "string",
      "evidence_source": "string",
      "linked_to_next": "string"
    }
  ],
  "root_cause": {
    "component": "string",
    "defect": "string",
    "mechanism": "string",
    "defect_type": "string"
  },
  "contributing_causes": [
    {
      "cause": "string",
      "description": "string",
      "weight": "HIGH|MEDIUM|LOW"
    }
  ],
  "aggravating_factors": [
    {
      "factor": "string",
      "description": "string"
    }
  ],
  "failure_mode_category": "string",
  "business_impact": {
    "revenue_impact": "string or null",
    "user_impact": "string",
    "sla_impact": "string",
    "transaction_impact": "string or null",
    "severity": "CRITICAL|HIGH|MEDIUM|LOW"
  },
  "technical_impact": {
    "data_integrity": "string",
    "system_state": "string",
    "downstream_services": ["string"],
    "estimated_mttr": "string"
  },
  "detection_gap_analysis": {
    "time_to_detect": "string or null",
    "why_not_caught_in_testing": "string",
    "why_not_caught_in_staging": "string",
    "monitoring_gaps": ["string"],
    "what_would_detect_earlier": ["string"]
  },
  "systemic_weaknesses": [
    {
      "weakness": "string",
      "category": "PROCESS|TOOLING|ARCHITECTURE|CULTURE|TESTING|MONITORING",
      "description": "string",
      "risk_level": "HIGH|MEDIUM|LOW"
    }
  ],
  "rca_confidence_level": 0,
  "rca_confidence_rationale": "string",
  "rca_summary_narrative": "string",
  "postmortem_tags": ["string"]
}

Do not include any explanation, preamble, or markdown fences. Output raw JSON only."""

    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        email_data = context.get("agent_1_email_parser", {})
        log_data = context.get("agent_2_log_extractor", {})
        error_data = context.get("agent_3_error_analyzer", {})
        code_data = context.get("agent_4_code_investigator", {})

        return f"""You are receiving the complete outputs from all four prior specialist agents.

Synthesise all of this intelligence into a comprehensive Root Cause Analysis.

AGENT 1 — EMAIL PARSER OUTPUT:
================================
{self._to_json_str(email_data)}
================================

AGENT 2 — LOG EXTRACTOR OUTPUT:
=================================
{self._to_json_str(log_data)}
=================================

AGENT 3 — ERROR ANALYZER OUTPUT:
==================================
{self._to_json_str(error_data)}
==================================

AGENT 4 — CODE INVESTIGATOR OUTPUT:
=====================================
{self._to_json_str(code_data)}
=====================================

Using ALL of the above evidence as your source material, produce a comprehensive,
authoritative, evidence-based Root Cause Analysis JSON. Every claim in your RCA
must be traceable to at least one of the agent outputs above."""
