
from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from onlinecompiler import OnlineCompiler
from pydantic import Field



# 1. Load environment variables

CURRENT_DIR = Path(__file__).resolve().parent

# Find the repository root.
PROJECT_ROOT = next(
    (
        folder
        for folder in [CURRENT_DIR, *CURRENT_DIR.parents]
        if (folder / ".git").exists()
        or (folder / ".env").exists()
    ),
    CURRENT_DIR.parent if CURRENT_DIR.name.lower().startswith("session")
    else CURRENT_DIR,
)

load_dotenv(PROJECT_ROOT / ".env")


# 2. Initialize MCP server

mcp = FastMCP("basic-agent-tools")


# 3. Tool 1: Calculate discount

@mcp.tool()
def calculate_discount(
    price: Annotated[
        float,
        Field(description="Original product price")
    ],
    discount_percent: Annotated[
        float,
        Field(description="Discount percentage between 0 and 100")
    ],
) -> float:
    """Calculate the final price after applying a discount."""

    if price < 0:
        raise ValueError("Price cannot be negative.")

    if not 0 <= discount_percent <= 100:
        raise ValueError("Discount must be between 0 and 100.")

    final_price = price * (1 - discount_percent / 100)

    return round(final_price, 2)


# 4. Tool 2: Count words

@mcp.tool()
def count_words(
    text: Annotated[
        str,
        Field(description="Text whose words should be counted")
    ]
) -> int:
    """Count the number of words in a text."""

    words = text.split()

    return len(words)


# 5. Tool 3: Execute Python in remote sandbox

@mcp.tool()
def run_python(
    code: Annotated[
        str,
        Field(description="Python code to execute remotely")
    ]
) -> str:
    """Execute Python code in an isolated OnlineCompiler sandbox.

    Use this tool for nontrivial Python computations.
    Do not use it for discount calculations or word counting.
    """

    api_key = os.getenv("ONLINECOMPILER_API_KEY")

    if not api_key:
        return "ERROR: ONLINECOMPILER_API_KEY is missing from .env."

    if not code.strip():
        return "ERROR: No Python code was provided."

    if len(code) > 20000:
        return "ERROR: Code is too long. Maximum length is 20,000 characters."

    try:
        # Create the OnlineCompiler API client.
        client = OnlineCompiler(api_key=api_key)

        # Send Python code to the remote sandbox.
        result = client.run(
            "python-3.14",
            code
        )

        # Extract execution information.
        output = result.get("output", "")
        error = result.get("error", "")
        status = result.get("status", "unknown")
        exit_code = result.get("exit_code", "unknown")
        execution_time = result.get("time", "unknown")
        memory = result.get("memory", "unknown")

        return (
            f"Execution status: {status}\n"
            f"Exit code: {exit_code}\n"
            f"Execution time: {execution_time} seconds\n"
            f"Memory usage: {memory} KB\n\n"
            f"Output:\n{output}\n"
            f"Errors:\n{error}"
        )

    except Exception as exc:
        return f"Remote sandbox error: {type(exc).__name__}: {exc}"


# 6. Start MCP server

if __name__ == "__main__":
    mcp.run()
