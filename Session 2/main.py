
import asyncio
import sys
from pathlib import Path
import os 

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient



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



# 2. Format agent messages for the output report

def format_messages(messages):

    lines = []

    for message in messages:

        message_type = getattr(message, "type", "unknown")
        message_name = getattr(message, "name", None)

        lines.append("\n" + "-" * 50)
        lines.append(f"Message type: {message_type}")

        if message_name:
            lines.append(f"Tool name: {message_name}")

        # Show requested tool calls.
        tool_calls = getattr(message, "tool_calls", [])

        for call in tool_calls:
            lines.append(f"Requested tool: {call.get('name')}")
            lines.append(f"Arguments: {call.get('args')}")

        # Show message content.
        content = getattr(message, "content", "")

        if content:
            lines.append(f"Content:\n{content}")

    return "\n".join(lines)


# 3. Main agent function

async def main():

    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError(
            "GROQ_API_KEY is missing. Check your .env file."
        )

    # Initialize Groq model.
    model = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0
    )

    # Connect to MCP server

    client = MultiServerMCPClient(
        {
            "basic-agent-tools": {
                "command": sys.executable,
                "args": [str(SERVER_PATH)],
                "transport": "stdio",
            }
        }
    )

    # Retrieve tools from MCP server.
    tools = await client.get_tools()

    print("\nTOOLS AVAILABLE TO THE AGENT:")

    for tool in tools:
        print(f"- {tool.name}")

    
    # Create LangChain agent

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=(
            "You are a helpful AI assistant connected to three MCP tools. "
            "You must use the appropriate tool for each requested operation. "
            "Use calculate_discount for discount calculations. "
            "Use count_words for word counting. "
            "Use run_python for Python computations. "
            "Do not calculate the requested results yourself when a tool "
            "is explicitly required. Explain the returned results clearly."
        )
    )

    # Send a task to the agent

    user_task = """
    Please complete all three tasks using the appropriate MCP tools.

    Task 1:
    A product costs $250 and has a 20% discount.
    Use calculate_discount to find its final price.

    Task 2:
    Use count_words to count the words in this sentence:
    "Artificial intelligence is transforming modern computer science."

    Task 3:
    Use run_python to calculate the sum of squares
    of integers from 1 to 10.

    Show me the results of all three tasks.
    """

    print("\nUSER REQUEST:")
    print(user_task)

    # Invoke the agent.
    response = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": user_task
                }
            ]
        }
    )

    # Display complete agent execution

    messages = response["messages"]

    transcript = format_messages(messages)

    print("\nAGENT EXECUTION:")
    print(transcript)

    # Print final response separately.
    final_message = messages[-1]

    print("\nFINAL AGENT ANSWER:")
    print(final_message.content)


    # Save results inside OUTPUT

    output_text = (
        "LANGCHAIN MULTI-AGENT EXECUTION\n"
        "=" * 60
        + "\n"
        + "TOOLS USED:\n"
        + "\n".join(f"- {tool.name}" for tool in tools)
        + "\n\nUSER REQUEST:\n"
        + user_task
        + "\n\nAGENT EXECUTION:\n"
        + transcript
        + "\n\nFINAL ANSWER:\n"
        + str(final_message.content)
    )

    output_file = OUTPUT_DIR / "main_output.txt"

    output_file.write_text(
        output_text,
        encoding="utf-8"
    )

    print(f"\nOutput saved to: {output_file}")


if __name__ == "__main__":
    asyncio.run(main())
