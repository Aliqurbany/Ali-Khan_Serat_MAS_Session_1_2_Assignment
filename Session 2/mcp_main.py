
import asyncio
import sys # Access python interpreter information 
from pathlib import Path

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# 1. Project paths and environment variables

CURRENT_DIR = Path(__file__).resolve().parent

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

SERVER_PATH = CURRENT_DIR / "mcp_server.py"

OUTPUT_DIR = PROJECT_ROOT / "OUTPUT"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. Configure MCP server connection

server_params = StdioServerParameters(
    command=sys.executable,
    args=[str(SERVER_PATH)]
)


# 3. Format MCP results

def format_result(result):

    messages = []

    for item in result.content:

        if hasattr(item, "text"):
            messages.append(item.text)

    return "\n".join(messages)


# 4. Main client function

async def main():

    report = []

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            # Initialize MCP connection.
            await session.initialize()

            report.append("MCP SERVER TEST")
            report.append("=" * 50)

            # Discover tools.
            tools = await session.list_tools()

            report.append("\nAVAILABLE TOOLS:")

            for tool in tools.tools:
                report.append(f"- {tool.name}: {tool.description}")

            # Test 1: Calculate discount

            report.append("\n" + "=" * 50)
            report.append("TEST 1: CALCULATE DISCOUNT")

            result = await session.call_tool(
                "calculate_discount",
                {
                    "price": 200,
                    "discount_percent": 15
                }
            )

            report.append(format_result(result))

        
            # Test 2: Count words

            report.append("\n" + "=" * 50)
            report.append("TEST 2: COUNT WORDS")

            result = await session.call_tool(
                "count_words",
                {
                    "text": "I am learning LangChain and MCP."
                }
            )

            report.append(format_result(result))

        
            # Test 3: Remote Python execution

            report.append("\n" + "=" * 50)
            report.append("TEST 3: REMOTE PYTHON EXECUTION")

            code = """
numbers = [10, 20, 30, 40, 50]

average = sum(numbers) / len(numbers)

print("Numbers:", numbers)
print("Average:", average)
"""

            result = await session.call_tool(
                "run_python",
                {"code": code}
            )

            report.append(format_result(result))

            report.append("\n" + "=" * 50)
            report.append("MCP TESTING COMPLETED")


    # Display results

    final_report = "\n".join(report)

    print(final_report)

    # Save results inside OUTPUT.
    output_file = OUTPUT_DIR / "mcp_main_output.txt"

    output_file.write_text(
        final_report,
        encoding="utf-8"
    )

    print(f"\nOutput saved to: {output_file}")


if __name__ == "__main__":
    asyncio.run(main())
