"""
Base Agent
===========
All agents inherit from this class. Handles:
  - Anthropic API calls
  - JSON extraction from LLM response
  - Retry logic with exponential backoff
  - Prompt rendering with context injection
"""

import json
import re
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import anthropic

from core.logger import get_logger
from config.settings import Settings

logger = get_logger("base_agent")


class BaseAgent(ABC):
    """
    Abstract base for all pipeline agents.

    Subclasses must implement:
        - name (str property)
        - key  (str property — used as dict key in pipeline result)
        - system_prompt (str property)
        - build_user_prompt(context) -> str
    """

    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds, doubled on each retry

    def __init__(self):
        self.settings = Settings()
        self.client = anthropic.Anthropic(api_key=self.settings.anthropic_api_key)

    # ------------------------------------------------------------------ #
    #  Abstract interface                                                  #
    # ------------------------------------------------------------------ #

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent name."""

    @property
    @abstractmethod
    def key(self) -> str:
        """Snake_case key used in pipeline result dict."""

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Full LLM system prompt for this agent."""

    @abstractmethod
    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        """
        Build the user-turn prompt from the accumulated pipeline context.

        Args:
            context: Dict containing raw_email and all prior agent outputs.

        Returns:
            Formatted string prompt for the LLM.
        """

    # ------------------------------------------------------------------ #
    #  Public interface                                                    #
    # ------------------------------------------------------------------ #

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute this agent: build prompt -> call LLM -> extract JSON.

        Args:
            context: Accumulated pipeline context from all prior agents.

        Returns:
            Parsed JSON dict from the LLM response.
        """
        user_prompt = self.build_user_prompt(context)
        raw_response = self._call_llm_with_retry(user_prompt)
        return self._extract_json(raw_response)

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    def _call_llm_with_retry(self, user_prompt: str) -> str:
        """Call the Anthropic API with retry logic."""
        delay = self.RETRY_DELAY
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = self.client.messages.create(
                    model=self.settings.model,
                    max_tokens=self.settings.max_tokens,
                    system=self.system_prompt,
                    messages=[{"role": "user", "content": user_prompt}],
                )
                return response.content[0].text

            except anthropic.RateLimitError as e:
                logger.warning(f"Rate limit hit (attempt {attempt}): {e}")
                if attempt < self.MAX_RETRIES:
                    time.sleep(delay)
                    delay *= 2
                else:
                    raise

            except anthropic.APIError as e:
                logger.warning(f"API error (attempt {attempt}): {e}")
                if attempt < self.MAX_RETRIES:
                    time.sleep(delay)
                    delay *= 2
                else:
                    raise

        raise RuntimeError("Max retries exceeded")

    def _extract_json(self, raw: str) -> Dict[str, Any]:
        """
        Extract a JSON object from the LLM response.

        Tries in order:
          1. Parse the entire response as JSON
          2. Extract from ```json ... ``` fences
          3. Extract the first { ... } block found
        """
        raw = raw.strip()

        # Strategy 1: entire response is JSON
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Strategy 2: fenced code block
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw, re.IGNORECASE)
        if fence_match:
            try:
                return json.loads(fence_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Strategy 3: first balanced { } block
        start = raw.find("{")
        if start != -1:
            depth = 0
            for i, ch in enumerate(raw[start:], start=start):
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(raw[start: i + 1])
                        except json.JSONDecodeError:
                            break

        logger.warning(
            f"{self.name}: Could not extract JSON from response. "
            "Returning raw text in 'raw_response' field."
        )
        return {"raw_response": raw, "parse_error": "JSON extraction failed"}

    @staticmethod
    def _to_json_str(obj: Any) -> str:
        """Serialize a dict to a pretty JSON string for embedding in prompts."""
        return json.dumps(obj, indent=2)
