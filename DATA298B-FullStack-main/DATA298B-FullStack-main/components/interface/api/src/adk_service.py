# ============================================
# adk_service.py — Fixed Async Session Creation (Generic ADK Pipeline)
# ============================================

import json
import sys
import asyncio
from google.adk.agents.llm_agent import LlmAgent
from google.adk.agents.sequential_agent import SequentialAgent
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types as genai_types

MODEL = "gemini-2.0-flash"


async def run_pipeline_async(user_message: str):
    # Create async in-memory session
    session_service = InMemorySessionService()

    # ✅ Await session creation (fixes coroutine warning + missing session)
    await session_service.create_session(
        app_name="node_adk_bridge",
        user_id="node_user",
        session_id="adk_session",
    )

    # --- Define Agents ---
    business = LlmAgent(
        name="BusinessAgent",
        model=MODEL,
        description="Analyzes and structures the user's goal or project idea.",
        instruction=(
            "Understand the user's request and produce structured requirements.\n"
            "- Describe goals and objectives.\n"
            "- Identify deliverables or outputs.\n"
            "- Mention dependencies or constraints if relevant.\n"
            "Output in Markdown format."
        ),
        output_key="requirements",
    )

    coder = LlmAgent(
        name="CreatorAgent",
        model=MODEL,
        description="Creates a runnable solution or structured output.",
        instruction=(
            "Based on the requirements, generate the appropriate solution.\n"
            "If it's a coding task, provide runnable code in one Markdown block.\n"
            "If it's analytical, provide structured reasoning or workflow.\n"
            "Ensure outputs are self-contained and ready to use."
        ),
        output_key="solution",
    )

    reviewer = LlmAgent(
        name="ReviewerAgent",
        model=MODEL,
        description="Validates or reviews the generated solution.",
        instruction=(
            "Review the solution for correctness and completeness.\n"
            "- Suggest improvements.\n"
            "- If code, add 3–5 test cases using Given/When/Then style.\n"
            "Output as Markdown text."
        ),
        output_key="validation",
    )

    # --- Create Sequential Pipeline ---
    root = SequentialAgent(
        name="ADK_Generic_Pipeline",
        sub_agents=[business, coder, reviewer],
    )

    runner = Runner(
        agent=root,
        app_name="node_adk_bridge",
        session_service=session_service,
    )

    # Prepare user message
    message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=user_message)],
    )

    outputs = []

    # Run the pipeline
    async for event in runner.run_async(
        user_id="node_user",
        session_id="adk_session",
        new_message=message,
    ):
        if event.is_final_response() and hasattr(event.content, "parts"):
            for part in event.content.parts:
                if hasattr(part, "text"):
                    outputs.append(part.text)

    return outputs


def run_pipeline(user_message: str):
    """Entry point that runs the async ADK pipeline synchronously."""
    return asyncio.run(run_pipeline_async(user_message))


if __name__ == "__main__":
    msg = sys.argv[1] if len(sys.argv) > 1 else "Help me create something new"
    result = run_pipeline(msg)
    print(json.dumps(result))
