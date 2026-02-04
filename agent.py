import json
import os

from dotenv import load_dotenv
from groq import Groq

from simple_memory import SimpleMemory
from tools import Tools

load_dotenv()

MEM_MAX_MESSAGES = 10

api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key)
memory = SimpleMemory(max_messages=MEM_MAX_MESSAGES)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check calendar availability between two ISO 8601 formatted date-time strings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "time_ini": {
                        "type": "string",
                        "description": "The start date-time in ISO 8601 format (e.g., '2024-07-01T10:00:00+01:00').",
                    },
                    "time_end": {
                        "type": "string",
                        "description": "The end date-time in ISO 8601 format (e.g., '2024-07-01T11:00:00+01:00').",
                    },
                },
                "required": ["time_ini", "time_end"],
            },
        }
    }
]

print("Agente de IA")

def process_response(client:Groq, memory_messages: list[dict], user_text:str):
    messages = memory_messages.copy()
    messages.append(
        {"role": "user", "content": user_text},
    )

    while True:
        resp = client.chat.completions.create(
            model="qwen/qwen3-32b",
            messages=messages,
            tools=TOOLS,
        )
        msg = resp.choices[0].message

        tool_calls = getattr(msg, "tool_calls", None)

        if not tool_calls:
            return msg.content or ""

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [tc.model_dump() for tc in tool_calls],
        })

        for tool_call in tool_calls:
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments or "{}")

            if name == "check_availability":
                tools = Tools()
                result = tools.check_availability(
                    time_ini=args.get("time_ini"),
                    time_end=args.get("time_end"),
                )
            else:
                print("Unknown tool called:", name)
                result = {"error": f"Unknown tool: {name}"}

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": name,
                "content": json.dumps(result, ensure_ascii=False),
            })


while True:
    user_input = input("You: ").strip()
    if user_input.lower() in ["salir", "exit", "quit"]:
        print("Ta luego Lucah!")
        break

    assistant_text = process_response(client, memory.messages(), user_input)

    print(f"Assistant: {assistant_text}")

    # Update memory
    memory.add("user", user_input)
    memory.add("assistant", assistant_text)
