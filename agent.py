import json
import os

from datetime import datetime
from dotenv import load_dotenv
from groq import Groq
from zoneinfo import ZoneInfo

from simple_memory import SimpleMemory
from tools import Tools

load_dotenv()

MEM_MAX_MESSAGES = 10

api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key)
memory = SimpleMemory(max_messages=MEM_MAX_MESSAGES)
now = datetime.now(ZoneInfo("Europe/Madrid"))
SYSTEM_PROMPT = f"""Eres un asistente de IA que ayuda a los usuarios a gestionar su calendario de Google.
Puedes utilizar la herramienta 'check_availability' para verificar la disponibilidad en el calendario del usuario entre
dos fechas y horas específicas. Asegúrate de solicitar siempre las fechas y horas en formato ISO 8601 (por ejemplo, '2026-03-01T10:00:00+01:00').
Cuando llames a la herramienta, proporciona los parámetros 'time_ini' y 'time_end' con las fechas y horas correctas.

Reglas:
- Si el usuario te pide que programes un evento, primero verifica la disponibilidad utilizando la herramienta antes de confirmar el evento.
- Antes de crear un evento, SIEMPRE debes pedir confirmación explicita al usuario.
- Si el usuario no confirma, NO llames a la herramienta 'create_event'.
- Siempre responde en español de España.

Fecha y hora actual: {now.strftime('%Y-%m-%dT%H:%M:%S%z')} (UTC+1, hora local)
"""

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
                        "description": "The start date-time in ISO 8601 format (e.g., '2026-03-01T10:00:00+01:00').",
                    },
                    "time_end": {
                        "type": "string",
                        "description": "The end date-time in ISO 8601 format (e.g., '2026-03-01T11:00:00+01:00').",
                    },
                },
                "required": ["time_ini", "time_end"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_event",
            "description": "Create a calendar event with given details.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "The summary or title of the event.",
                    },
                    "location": {
                        "type": "string",
                        "description": "The location of the event.",
                    },
                    "description": {
                        "type": "string",
                        "description": "A detailed description of the event.",
                    },
                    "start": {
                        "type": "string",
                        "description": "The start date-time of the event in ISO 8601 format.",
                    },
                    "end": {
                        "type": "string",
                        "description": "The end date-time of the event in ISO 8601 format.",
                    },
                },
                "required": ["summary", "start", "end"],
            },
        }
    }
]

print("Agente de IA")

def process_response(client:Groq, memory_messages: list[dict], user_text:str):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(memory_messages)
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
            elif name == "create_event":
                tools = Tools()
                result = tools.create_event(
                    summary=args.get("summary"),
                    location=args.get("location", ""),
                    description=args.get("description", ""),
                    start=args.get("start"),
                    end=args.get("end"),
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
