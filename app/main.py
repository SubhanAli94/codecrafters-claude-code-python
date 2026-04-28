import argparse
import os
import sys
import json
from openai import OpenAI
import subprocess

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

tools = [{
        "type": "function",
        "function": {
            "name": "Read",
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
        },
        {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to"
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file"
                        }
                    }
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                        "type": "string",
                        "description": "The command to execute"
                        }
                    }
                }
            }
        }]

def execute_tool_call(tool_call):
    if tool_call.function.name == "Read":
        arg_json = json.loads(tool_call.function.arguments)
        file_path = arg_json.get("file_path")

        with open(file_path, "r") as f:
            file_contents = f.read()
            return file_contents
    elif tool_call.function.name == "Write":
        arg_json = json.loads(tool_call.function.arguments)
        file_path = arg_json.get("file_path")
        content = arg_json.get("content")

        with open(file_path, "w") as f:
            f.write(content)
            return f"Wrote to {file_path}"
    elif tool_call.function.name == "Bash":
        arg_json = json.loads(tool_call.function.arguments)
        command = arg_json.get("command")
        result = subprocess.run(command, shell=True, capture_output=True, text=True)

        return result.stdout if result.returncode == 0 else result.stderr
    else:
        raise RuntimeError(f"Unknown tool call: {tool_call.function.name}")

def api_call(messages):

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    return client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools
        )

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    messages = [{"role": "user", "content": args.p}]
    while True:
        chat = api_call(messages)

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        
        #append the assistant's message to the messages list
        messages.append({
            "role": "assistant",
            "tool_calls": chat.choices[0].message.tool_calls,
            "content": chat.choices[0].message.content,
        })
        
        choice = chat.choices[0]
        if choice.message.tool_calls and len(choice.message.tool_calls) > 0:
            tool_calls = choice.message.tool_calls
            for tool_call in tool_calls:
                result = execute_tool_call(tool_call)
                messages.append({
                    "role": "tool", 
                    "tool_call_id": tool_call.id,
                    "content": result
                })
        else:
            print(chat.choices[0].message.content)
            break


if __name__ == "__main__":
    main()
