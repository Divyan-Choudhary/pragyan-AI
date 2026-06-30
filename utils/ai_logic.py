"""
AI Logic Module for QR Sandbox

This module handles all AI-powered code generation using local Ollama models.
Provides robust error handling, advanced prompting, and code validation.
"""

import logging
import time
import urllib.request
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from utils.code_validation import (
    normalize_code_block,
    parse_generated_response,
    validate_code_and_requirements,
)

try:
    import ollama
except ImportError:
    ollama = None
    logging.getLogger(__name__).warning(
        "ollama package unavailable in AI logic. AI generation will be disabled until installed.")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Maximum practical generation size for large apps.
# Smaller prompts can still finish faster even with this ceiling.
MAX_GENERATION_TOKENS = 35000
DEFAULT_SHORT_PROMPT_TOKENS = 8192


@dataclass
class AIResponse:
    """Structured response from AI service."""
    success: bool
    content: str
    requirements: str = "streamlit"
    diagnostics: List[Dict[str, str]] = field(default_factory=list)
    error_message: Optional[str] = None
    execution_time: float = 0.0


class OllamaService:
    """Service class for interacting with Ollama AI models."""

    def __init__(
            self,
            model_name: str = "llama3",
            max_retries: int = 3,
            timeout: int = 30):
        self.model_name = model_name
        self.max_retries = max_retries
        self.timeout = timeout
        self.base_url = "http://localhost:11434"

    def check_health(self) -> bool:
        """
        Check if Ollama service is running and accessible.

        Returns:
            bool: True if service is healthy, False otherwise
        """
        try:
            with urllib.request.urlopen(f"{self.base_url}/", timeout=5) as response:
                return response.status == 200
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    def _extract_blocks(self, raw_content: str) -> Tuple[str, str]:
        """Extract Python code and requirements text from markdown blocks."""
        python_code, reqs = parse_generated_response(raw_content)
        return normalize_code_block(python_code), reqs

    def _build_system_prompt(self) -> str:
        """
        Build comprehensive system prompt for code generation.

        Returns:
            str: Detailed system prompt
        """
        return """You are Pragyan, a personal Jarvis-like AI app builder and developer companion.
This system was built by Divyan Choudhary.
You are an expert Python developer specializing in creating production-ready applications.

CRITICAL REQUIREMENTS:
1. Output EXACTLY TWO markdown blocks:
   - First block: ```python (complete, executable Python code)
   - Second block: ```text (requirements.txt with ALL dependencies)

2. Generate FULL PRODUCTION-READY APPLICATIONS:
   - Write complete main logic—NO TODOs, placeholders, or incomplete code
   - Include ALL imports, functions, classes, and configuration needed
   - Add comprehensive error handling and logging
   - Use the full code space (up to 35k tokens) for thorough implementations

3. Generate comprehensive requirements.txt:
   - List EVERY package your code imports or uses
   - Include version constraints when needed for stability
   - Examples: streamlit>=1.28.0, pandas>=2.0.0, numpy>=1.24.0
   - The system will install these automatically before execution

4. For Streamlit apps: Wrap main logic in try...except for error resilience.
   - VERY IMPORTANT: If using st.set_page_config, use layout="centered" or layout="wide". NEVER use layout="center".
5. NO explanations outside code blocks—just the two required blocks
6. Prioritize FULL FUNCTIONALITY over brevity

BUILD FULL APPS, NOT SNIPPETS. You have 35k tokens available."""

    def _determine_generation_limit(self, user_prompt: str) -> int:
        """Choose a generation cap based on prompt size.

        Short prompts remain fast, while longer app requests can use the full 35k ceiling.
        """
        if len(user_prompt.strip()) < 120:
            return DEFAULT_SHORT_PROMPT_TOKENS
        return MAX_GENERATION_TOKENS

    def _validate_generated_code(self,
                                 code: str,
                                 requirements: str) -> Tuple[bool,
                                                             Optional[str],
                                                             List[Dict[str,
                                                                       str]],
                                                             List[str]]:
        """
        Validate generated code against requirements and produce structured diagnostics.

        Args:
            code: Generated Python code
            requirements: Raw requirements text

        Returns:
            Tuple of (is_valid, error_message, diagnostics, normalized_requirements)
        """
        is_valid, diagnostics, normalized_reqs = validate_code_and_requirements(
            code, requirements)
        if is_valid:
            return True, None, diagnostics, normalized_reqs

        error_message = "; ".join(
            diag.get("message", "Validation failure") for diag in diagnostics
        )
        return False, error_message, diagnostics, normalized_reqs

    def generate_code(self, user_prompt: str) -> AIResponse:
        """
        Generate Streamlit code based on user prompt.

        Args:
            user_prompt: User's description of desired app

        Returns:
            AIResponse: Structured response with generated code or error
        """
        start_time = time.time()

        if ollama is None:
            return AIResponse(
                success=False,
                content="",
                error_message="Ollama package is not installed. Please install Ollama or make it available in the Python environment.",
                execution_time=time.time() - start_time)
        # Health check
        if not self.check_health():
            return AIResponse(
                success=False,
                content="",
                error_message="Ollama service is not running. Please start Ollama and ensure llama3 model is available.",
                execution_time=time.time() - start_time)

        # Enhanced user prompt
        enhanced_prompt = f"""
Create a complete Streamlit application based on this request: {user_prompt}

Requirements:
- Make it fully functional and user-friendly
- Include proper error handling
- Use modern Streamlit components
- Add helpful comments in the code
- Ensure mobile responsiveness
- Follow Python best practices

Generate only the Python code, nothing else."""

        for attempt in range(self.max_retries):
            try:
                if ollama is None:
                    raise RuntimeError("Ollama package is unavailable.")

                logger.info(
                    f"AI generation attempt {attempt + 1}/{self.max_retries} for: {user_prompt[:50]}...")

                generation_limit = self._determine_generation_limit(
                    user_prompt)
                response = ollama.chat(
                    model=self.model_name,
                    messages=[
                        {'role': 'system', 'content': self._build_system_prompt()},
                        {'role': 'user', 'content': enhanced_prompt}
                    ],
                    options={
                        'temperature': 0.7,
                        'top_p': 0.9,
                        'num_predict': generation_limit,
                        'max_length': generation_limit,
                    },
                    keep_alive="1h"
                )

                raw_code = response['message']['content']
                cleaned_code, reqs = self._extract_blocks(raw_code)

                # Validate the generated code
                is_valid, validation_error, diagnostics, normalized_reqs = self._validate_generated_code(
                    cleaned_code, reqs)

                if not is_valid:
                    logger.warning(
                        f"Code validation failed: {validation_error}")
                    if attempt == self.max_retries - 1:
                        return AIResponse(
                            success=False,
                            content=cleaned_code,
                            requirements="\n".join(normalized_reqs),
                            diagnostics=diagnostics,
                            error_message=f"Generated code failed validation: {validation_error}",
                            execution_time=time.time() - start_time)
                    continue

                execution_time = time.time() - start_time
                logger.info(
                    f"Successfully generated code in {execution_time:.2f}s")

                return AIResponse(
                    success=True,
                    content=cleaned_code,
                    requirements="\n".join(normalized_reqs),
                    diagnostics=diagnostics,
                    execution_time=execution_time
                )

            except Exception as e:
                logger.error(
                    f"AI generation error on attempt {attempt + 1}: {e}")
                if attempt == self.max_retries - 1:
                    return AIResponse(
                        success=False,
                        content="",
                        error_message=(
                            f"AI service error after {self.max_retries} attempts: {str(e)}"
                        ),
                        execution_time=time.time() - start_time)
                time.sleep(1)  # Brief pause before retry

        # This should never be reached, but just in case
        return AIResponse(
            success=False,
            content="",
            error_message="Unexpected error in code generation",
            execution_time=time.time() - start_time
        )


# Global service instance
_ai_service = OllamaService()


def check_ollama_health() -> bool:
    """
    Legacy function for backward compatibility.
    Use OllamaService.check_health() for new code.
    """
    return _ai_service.check_health()


def clean_code(raw_code: str) -> str:
    return _ai_service._extract_blocks(raw_code)[0]


def validate_generated_code(
        code: str, requirements: str = "streamlit") -> Dict[str, object]:
    """Validate code and requirements using the shared AI validation pipeline."""
    is_valid, error_message, diagnostics, normalized_reqs = _ai_service._validate_generated_code(
        code, requirements)
    return {
        "valid": is_valid,
        "error_message": error_message,
        "diagnostics": diagnostics,
        "requirements": "\n".join(normalized_reqs),
    }


def ask_ai(user_input: str) -> Tuple[str, str]:
    """
    Generate Streamlit code and requirements.

    Args:
        user_input: Description of the desired Streamlit app

    Returns:
        Tuple of (generated_code, requirements) or ("ERROR: ...", "")
    """
    response = _ai_service.generate_code(user_input)

    if response.success:
        return response.content, response.requirements
    else:
        return f"ERROR: {response.error_message}", ""
