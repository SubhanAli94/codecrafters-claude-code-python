import argparse
import os
import sys
import json
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[{
            "type": "function",
            "function": {
                "name": "read",
                "description":"Read and return the contents of a file",
                "parameters":{
                    "type": "object",
                    "properties":{
                        "file_path":{
                            "type": "string",
                            "description": "The path to the file to read"
                        }
                    },
                    "required": ["file_path"]
                }
            }
        }]
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")
    
    choice = chat.choices[0]
    if choice.message.tool_calls and len(choice.message.tool_calls) > 0:
        tool_calls = choice.message.tool_calls
        for tool_call in tool_calls:
            if tool_call.function.name == "read":
                
                arg_json = tool_call.function.arguments
                # arguments is a JSON string, so we need to parse it
                
                args = json.loads(arg_json)
                file_path = args.get("file_path")

                with open(file_path, "r") as f:
                    file_contents = f.read()
                    print(f"Contents of {file_path}:\n{file_contents}")
                

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the following line to pass the first stage
    print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
