import os # used to access API Key and model name

# construct and resolve file and directory paths safely
from pathlib import Path 
from dotenv import load_dotenv # used to load .env file into environment
from langchain_openai import ChatOpenAI # chat model or API endpoint
from langchain.agents import create_agent
from tools import add, get_weather


# Load the shared .env file among sessions 
PROJECT_ROOT = Path(__file__).resolve().parent[1] 
load_dotenv(PROJECT_ROOT/ ".env" )

print(os.getenv("OPENAI_BASE_URL"))



llm = ChatOpenAI(
    model=os.getenv("MODEL", "llama-3.1-8b-instant"),
    temperature=0,# deterministic response 

    #specify the API endpoint to which Langchain sends its requests.
    base_url=os.getenv("OPENAI_BASE_URL"),

    # retrieve the API key from the environment instead of hardcoding it 
    api_key=os.getenv("OPENAI_API_KEY"),

    # stop waiting if API key request takes longer than 30 second.
    timeout=30,

    # don't automatically retry failed requests.          
    max_retries=0,    
)

# create an agent that can use llm model, add, get_weather tools
agent = create_agent(llm, [add, get_weather])

if __name__ == "__main__":

    # send message to the agent and execute its agent loop
    result = agent.invoke(
        {"messages": [("user", "What's 12+30 and the weather in Paris?")]},
        #limit the number of agent iteration 
        config={"recursion_limit": 10},
    )

    # retrieve all messages generated during the agent execution.
    for msg in result["messages"]:
        print(f"[{msg.type}] {msg.content}")

        # check if this message contains tool calls
        for tc in getattr(msg, "tool_calls", None) or []:
            print(f"   -> {tc['name']}({tc['args']})")
