"""
Pipeline Orchestrator
======================
Chains all 6 agents in sequence, passing JSON between them.
Each agent's output becomes the next agent's input context.
"""

import json
import time
from typing import Any, Dict

from core.logger import get_logger
from agents.agent1_email_parser import EmailParserAgent
from agents.agent2_log_extractor import LogExtractorAgent
from agents.agent3_error_analyzer import ErrorAnalyzerAgent
from agents.agent4_code_investigator import CodeInvestigatorAgent
from agents.agent5_rca_generator import RCAGeneratorAgent
from agents.agent6_action_recommender import ActionRecommenderAgent

logger = get_logger("pipeline")


class Pipeline:
    """
    Orchestrates the 6-agent chain.

    Agent flow:
        raw_email
            -> Agent1 (Email Parser)      -> parsed_email_json
            -> Agent2 (Log Extractor)     -> log_intelligence_json
            -> Agent3 (Error Analyzer)    -> error_analysis_json
            -> Agent4 (Code Investigator) -> code_investigation_json
            -> Agent5 (RCA Generator)     -> rca_json
            -> Agent6 (Action Recommender)-> action_report_json
    """

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.agents = [
            EmailParserAgent(),
            LogExtractorAgent(),
            ErrorAnalyzerAgent(),
            CodeInvestigatorAgent(),
            RCAGeneratorAgent(),
            ActionRecommenderAgent(),
        ]

    def run(self, raw_email: str) -> Dict[str, Any]:
        """
        Execute the full pipeline.

        Args:
            raw_email: Raw email string (any format).

        Returns:
            Full pipeline result dict containing every agent's output
            keyed by agent name, plus pipeline metadata.
        """
        pipeline_start = time.time()

        # Accumulated context passed forward through the chain
        context: Dict[str, Any] = {"raw_email": raw_email}

        full_result: Dict[str, Any] = {
            "pipeline_metadata": {
                "version": "1.0.0",
                "total_agents": len(self.agents),
                "status": "running",
            }
        }

        for i, agent in enumerate(self.agents, start=1):
            agent_name = agent.name
            agent_key = f"agent_{i}_{agent.key}"

            logger.info(f"[{i}/{len(self.agents)}] Running {agent_name}...")
            agent_start = time.time()

            try:
                agent_output = agent.run(context)
                elapsed = round(time.time() - agent_start, 2)

                context[agent_key] = agent_output
                full_result[agent_key] = agent_output

                logger.info(f"  -> {agent_name} completed in {elapsed}s")

                if self.verbose:
                    self._print_agent_output(agent_name, agent_output)

            except Exception as e:
                elapsed = round(time.time() - agent_start, 2)
                error_payload = {
                    "error": str(e),
                    "agent": agent_name,
                    "status": "failed",
                }
                context[agent_key] = error_payload
                full_result[agent_key] = error_payload
                logger.error(f"  -> {agent_name} FAILED after {elapsed}s: {e}")

        total_elapsed = round(time.time() - pipeline_start, 2)
        full_result["pipeline_metadata"].update({
            "status": "complete",
            "total_elapsed_seconds": total_elapsed,
        })

        logger.info(f"Pipeline finished in {total_elapsed}s")
        return full_result

    def _print_agent_output(self, name: str, output: Dict[str, Any]) -> None:
        print(f"\n{'─' * 50}")
        print(f"  {name} Output")
        print("─" * 50)
        print(json.dumps(output, indent=2))
