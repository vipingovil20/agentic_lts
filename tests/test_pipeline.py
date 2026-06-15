"""
Test Suite — 6-Agent Agentic Pipeline
=======================================
Tests agent prompt structures, JSON parsing, pipeline chaining,
and output schema validation without making real API calls.

Run with:
    python -m pytest tests/test_pipeline.py -v
    python tests/test_pipeline.py
"""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.agent1_email_parser import EmailParserAgent
from agents.agent2_log_extractor import LogExtractorAgent
from agents.agent3_error_analyzer import ErrorAnalyzerAgent
from agents.agent4_code_investigator import CodeInvestigatorAgent
from agents.agent5_rca_generator import RCAGeneratorAgent
from agents.agent6_action_recommender import ActionRecommenderAgent
from core.base_agent import BaseAgent
from core.pipeline import Pipeline


SAMPLE_EMAIL = """
From: alerts@monitoring.internal
To: oncall@company.com
Subject: [CRITICAL] PaymentService crash - prod
Date: Mon, 15 Jun 2026 03:42:17 +0000

java.lang.NullPointerException at TransactionProcessor.java:142
Log: /var/log/payment-service/error.log
Error code: PSV-5023
Impact: All payments failing
"""

MOCK_AGENT1_OUTPUT = {
    "sender": "alerts@monitoring.internal",
    "timestamp": "2026-06-15T03:42:17Z",
    "urgency_level": "CRITICAL",
    "application_name": "PaymentService",
    "environment": "production",
    "error_codes": ["PSV-5023"],
    "error_messages": ["java.lang.NullPointerException"],
    "log_references": ["/var/log/payment-service/error.log"],
    "affected_components": ["TransactionProcessor"],
    "reported_symptoms": "All payments failing",
    "business_impact": "Revenue loss from failed transactions",
}

MOCK_AGENT2_OUTPUT = {
    "primary_log_sources": [
        {"path": "/var/log/payment-service/error.log", "type": "error_log",
         "format": "plaintext", "priority": "HIGH", "rationale": "Direct error log"}
    ],
    "log_event_categories_of_interest": ["ERROR", "EXCEPTION", "FATAL"],
    "severity_score": 9,
    "analysis_confidence_score": 80,
}

MOCK_AGENT3_OUTPUT = {
    "error_types_identified": [
        {"error_type": "NullPointerException",
         "technical_classification": "null_dereference",
         "evidence": "Stack trace at TransactionProcessor:142"}
    ],
    "primary_fault_point": {
        "component": "TransactionProcessor",
        "error": "NullPointerException",
        "confidence": "HIGH",
        "rationale": "Stack trace points directly to this class"
    },
    "diagnosis_confidence": 85,
}

MOCK_AGENT4_OUTPUT = {
    "implicated_modules": [
        {"module": "TransactionProcessor", "file_path": "TransactionProcessor.java",
         "role": "Processes payment transactions", "investigation_findings": "Null object dereference"}
    ],
    "defect_classification": {
        "primary_type": "CODE_DEFECT",
        "defect_age": "REGRESSION",
        "code_quality_risk": "HIGH"
    },
    "code_investigation_confidence": 80,
}

MOCK_AGENT5_OUTPUT = {
    "root_cause_statement": "NullPointerException in TransactionProcessor due to uninitialized dependency",
    "failure_mode_category": "SOFTWARE_DEFECT",
    "rca_confidence_level": 85,
    "rca_summary_narrative": "Payment service crashed due to null pointer in transaction processing.",
}

MOCK_AGENT6_OUTPUT = {
    "immediate_actions": [
        {"action_id": "IMM-001", "title": "Restart PaymentService",
         "description": "Restart the payment service to restore availability",
         "owner_role": "On-call Engineer", "priority": "CRITICAL",
         "estimated_effort": "15 minutes", "expected_outcome": "Service restored",
         "success_criteria": "Payment transactions succeed", "risk_if_skipped": "Continued outage"}
    ],
    "short_term_actions": [],
    "long_term_actions": [],
    "rollback_plan": {"procedure": ["Redeploy previous version"],
                      "estimated_rollback_time": "30 minutes",
                      "rollback_risk": "LOW", "rollback_verification": "Smoke test"},
    "remediation_confidence_score": 88,
    "total_actions_count": 1,
    "executive_summary": "Immediate restart required; code fix to follow.",
}


class TestBaseAgentJsonExtraction(unittest.TestCase):
    """Test the JSON extraction logic in BaseAgent."""

    def setUp(self):
        # Use EmailParserAgent as a concrete implementation for testing base
        with patch("core.base_agent.anthropic.Anthropic"):
            with patch("core.base_agent.Settings") as mock_settings:
                mock_settings.return_value.anthropic_api_key = "test-key"
                mock_settings.return_value.model = "claude-sonnet-4-6"
                mock_settings.return_value.max_tokens = 4096
                self.agent = EmailParserAgent()

    def test_extract_raw_json(self):
        raw = '{"key": "value", "num": 42}'
        result = self.agent._extract_json(raw)
        self.assertEqual(result["key"], "value")
        self.assertEqual(result["num"], 42)

    def test_extract_fenced_json(self):
        raw = '```json\n{"key": "fenced"}\n```'
        result = self.agent._extract_json(raw)
        self.assertEqual(result["key"], "fenced")

    def test_extract_json_from_prose(self):
        raw = 'Here is the result:\n{"key": "embedded"}\nThank you.'
        result = self.agent._extract_json(raw)
        self.assertEqual(result["key"], "embedded")

    def test_extract_json_failure_returns_raw(self):
        raw = "This is not JSON at all."
        result = self.agent._extract_json(raw)
        self.assertIn("raw_response", result)
        self.assertIn("parse_error", result)

    def test_to_json_str(self):
        obj = {"a": 1, "b": [1, 2, 3]}
        result = BaseAgent._to_json_str(obj)
        parsed = json.loads(result)
        self.assertEqual(parsed["a"], 1)
        self.assertEqual(parsed["b"], [1, 2, 3])


class TestAgentPrompts(unittest.TestCase):
    """Test that each agent has valid prompts and builds user prompts correctly."""

    def _make_agent(self, AgentClass):
        with patch("core.base_agent.anthropic.Anthropic"):
            with patch("core.base_agent.Settings") as mock_settings:
                mock_settings.return_value.anthropic_api_key = "test-key"
                mock_settings.return_value.model = "claude-sonnet-4-6"
                mock_settings.return_value.max_tokens = 4096
                return AgentClass()

    def test_agent1_has_system_prompt(self):
        agent = self._make_agent(EmailParserAgent)
        self.assertIsInstance(agent.system_prompt, str)
        self.assertGreater(len(agent.system_prompt), 100)

    def test_agent1_user_prompt_contains_email(self):
        agent = self._make_agent(EmailParserAgent)
        ctx = {"raw_email": SAMPLE_EMAIL}
        prompt = agent.build_user_prompt(ctx)
        self.assertIn("PaymentService", prompt)

    def test_agent2_user_prompt_contains_agent1_output(self):
        agent = self._make_agent(LogExtractorAgent)
        ctx = {"agent_1_email_parser": MOCK_AGENT1_OUTPUT}
        prompt = agent.build_user_prompt(ctx)
        self.assertIn("PaymentService", prompt)
        self.assertIn("PSV-5023", prompt)

    def test_agent3_user_prompt_contains_agent2_output(self):
        agent = self._make_agent(ErrorAnalyzerAgent)
        ctx = {
            "agent_1_email_parser": MOCK_AGENT1_OUTPUT,
            "agent_2_log_extractor": MOCK_AGENT2_OUTPUT,
        }
        prompt = agent.build_user_prompt(ctx)
        self.assertIn("error.log", prompt)

    def test_agent4_user_prompt_contains_agent3_output(self):
        agent = self._make_agent(CodeInvestigatorAgent)
        ctx = {
            "agent_1_email_parser": MOCK_AGENT1_OUTPUT,
            "agent_2_log_extractor": MOCK_AGENT2_OUTPUT,
            "agent_3_error_analyzer": MOCK_AGENT3_OUTPUT,
        }
        prompt = agent.build_user_prompt(ctx)
        self.assertIn("TransactionProcessor", prompt)

    def test_agent5_user_prompt_contains_agent4_output(self):
        agent = self._make_agent(RCAGeneratorAgent)
        ctx = {
            "agent_1_email_parser": MOCK_AGENT1_OUTPUT,
            "agent_2_log_extractor": MOCK_AGENT2_OUTPUT,
            "agent_3_error_analyzer": MOCK_AGENT3_OUTPUT,
            "agent_4_code_investigator": MOCK_AGENT4_OUTPUT,
        }
        prompt = agent.build_user_prompt(ctx)
        self.assertIn("CODE_DEFECT", prompt)

    def test_agent6_user_prompt_contains_rca(self):
        agent = self._make_agent(ActionRecommenderAgent)
        ctx = {
            "agent_1_email_parser": MOCK_AGENT1_OUTPUT,
            "agent_4_code_investigator": MOCK_AGENT4_OUTPUT,
            "agent_5_rca_generator": MOCK_AGENT5_OUTPUT,
        }
        prompt = agent.build_user_prompt(ctx)
        self.assertIn("NullPointerException", prompt)

    def test_all_agents_have_keys(self):
        for AgentClass in [EmailParserAgent, LogExtractorAgent, ErrorAnalyzerAgent,
                            CodeInvestigatorAgent, RCAGeneratorAgent, ActionRecommenderAgent]:
            agent = self._make_agent(AgentClass)
            self.assertIsInstance(agent.name, str)
            self.assertIsInstance(agent.key, str)
            self.assertGreater(len(agent.name), 0)
            self.assertGreater(len(agent.key), 0)


class TestPipelineOrchestration(unittest.TestCase):
    """Test the pipeline chains agents correctly and handles outputs."""

    def _make_pipeline(self):
        with patch("core.base_agent.anthropic.Anthropic"):
            with patch("core.base_agent.Settings") as mock_settings:
                mock_settings.return_value.anthropic_api_key = "test-key"
                mock_settings.return_value.model = "claude-sonnet-4-6"
                mock_settings.return_value.max_tokens = 4096
                return Pipeline(verbose=False)

    def test_pipeline_has_six_agents(self):
        pipeline = self._make_pipeline()
        self.assertEqual(len(pipeline.agents), 6)

    def test_pipeline_run_returns_all_agent_keys(self):
        pipeline = self._make_pipeline()

        mock_outputs = [
            MOCK_AGENT1_OUTPUT, MOCK_AGENT2_OUTPUT, MOCK_AGENT3_OUTPUT,
            MOCK_AGENT4_OUTPUT, MOCK_AGENT5_OUTPUT, MOCK_AGENT6_OUTPUT,
        ]

        for i, (agent, mock_out) in enumerate(zip(pipeline.agents, mock_outputs)):
            agent.run = MagicMock(return_value=mock_out)

        result = pipeline.run(SAMPLE_EMAIL)

        expected_keys = [
            "agent_1_email_parser",
            "agent_2_log_extractor",
            "agent_3_error_analyzer",
            "agent_4_code_investigator",
            "agent_5_rca_generator",
            "agent_6_action_recommender",
        ]
        for key in expected_keys:
            self.assertIn(key, result, f"Missing key: {key}")

    def test_pipeline_metadata_present(self):
        pipeline = self._make_pipeline()
        for agent in pipeline.agents:
            agent.run = MagicMock(return_value={"test": True})

        result = pipeline.run(SAMPLE_EMAIL)
        self.assertIn("pipeline_metadata", result)
        self.assertEqual(result["pipeline_metadata"]["status"], "complete")
        self.assertEqual(result["pipeline_metadata"]["total_agents"], 6)

    def test_pipeline_continues_on_agent_failure(self):
        pipeline = self._make_pipeline()

        pipeline.agents[0].run = MagicMock(side_effect=Exception("Agent 1 failed"))
        for agent in pipeline.agents[1:]:
            agent.run = MagicMock(return_value={"test": True})

        result = pipeline.run(SAMPLE_EMAIL)

        self.assertIn("agent_1_email_parser", result)
        self.assertEqual(result["agent_1_email_parser"]["status"], "failed")
        self.assertIn("agent_2_log_extractor", result)


class TestAgentOutputSchemas(unittest.TestCase):
    """Validate that mock outputs match expected schema shapes."""

    def test_agent1_schema_fields(self):
        required = ["sender", "urgency_level", "application_name",
                    "error_codes", "log_references", "affected_components"]
        for field in required:
            self.assertIn(field, MOCK_AGENT1_OUTPUT)

    def test_agent3_has_primary_fault_point(self):
        self.assertIn("primary_fault_point", MOCK_AGENT3_OUTPUT)
        fp = MOCK_AGENT3_OUTPUT["primary_fault_point"]
        self.assertIn("component", fp)
        self.assertIn("confidence", fp)

    def test_agent5_has_rca_fields(self):
        required = ["root_cause_statement", "failure_mode_category",
                    "rca_confidence_level", "rca_summary_narrative"]
        for field in required:
            self.assertIn(field, MOCK_AGENT5_OUTPUT)

    def test_agent6_has_three_horizons(self):
        self.assertIn("immediate_actions", MOCK_AGENT6_OUTPUT)
        self.assertIn("short_term_actions", MOCK_AGENT6_OUTPUT)
        self.assertIn("long_term_actions", MOCK_AGENT6_OUTPUT)

    def test_agent6_immediate_action_schema(self):
        action = MOCK_AGENT6_OUTPUT["immediate_actions"][0]
        required = ["action_id", "title", "description", "owner_role",
                    "priority", "estimated_effort", "expected_outcome",
                    "success_criteria", "risk_if_skipped"]
        for field in required:
            self.assertIn(field, action)


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(TestBaseAgentJsonExtraction))
    suite.addTests(loader.loadTestsFromTestCase(TestAgentPrompts))
    suite.addTests(loader.loadTestsFromTestCase(TestPipelineOrchestration))
    suite.addTests(loader.loadTestsFromTestCase(TestAgentOutputSchemas))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
