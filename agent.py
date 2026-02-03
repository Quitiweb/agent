import os
from dotenv import load_dotenv
from groq import Groq

from simple_memory import SimpleMemory

load_dotenv()

MEM_MAX_MESSAGES = 10

api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key)
memory = SimpleMemory(max_messages=MEM_MAX_MESSAGES)

print("Agente de IA")

while True:
    user_input = input("You: ").strip()
    if user_input.lower() in ["salir", "exit", "quit"]:
        print("Ta luego Lucah!")
        break

    messages = memory.messages()
    messages.append(
        {"role": "system", "content": user_input},
    )

    resp = client.chat.completions.create(
        model="qwen/qwen3-32b",
        messages=messages,
    )

    msg = resp.choices[0].message
    assistant_text = msg.content or ""
    print(f"Assistant: {assistant_text}")
    memory.add("user", user_input)
    memory.add("assistant", assistant_text)
