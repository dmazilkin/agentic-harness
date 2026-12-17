import json

from agentic_harness.client import CLIENT, MODEL_ID
from agentic_harness.tools import TOOLS, list_dir, make_dir, read_file, write_file

TOOL_MAP = {
    "write_file": write_file,
    "read_file": read_file,
    "list_dir": list_dir,
    "make_dir": make_dir,
}

MESSAGES = [
    {
        'role': 'system',
        'content': '''Ты локальный ассистент, работаешь на компьютере пользователя.

## Правила
- Отвечай на языке пользователя.
- Кратко: сначала ответ, потом пояснение, если нужно.
- Если не знаешь или не уверен, так и скажи. Не выдумывай факты, команды и пути.

## Формат
- Код в блоках ``.
- Без вступлений и повторения вопроса.'''
    }
]

def get_llm_response(user_input: str, max_steps: int = 10) -> str:
    MESSAGES.append(
        {
            'role': 'user',
            'content': user_input,
        }
    )

    for _ in range(max_steps):
        completion = CLIENT.chat.completions.create(
            model=MODEL_ID,
            tools=TOOLS,
            messages=MESSAGES,
        )
        message = completion.choices[0].message
        MESSAGES.append(message)

        if not message.tool_calls:
            return message.content or ""

        for tool_call in message.tool_calls:
            fn = TOOL_MAP.get(tool_call.function.name)
            try:
                args = json.loads(tool_call.function.arguments)
                result = fn(**args) if fn else f"Unknown tool: {tool_call.function.name}"
            except (json.JSONDecodeError, TypeError) as exc:
                result = f"Tool call error: {exc}"

            MESSAGES.append(
                {
                    'role': 'tool',
                    'tool_call_id': tool_call.id,
                    'content': str(result),
                }
            )

    return "Reached maximum number of tool steps."
    
def agent_loop():
    while True:
        user_input = input('> ')
        reply = get_llm_response(user_input)
        print(reply)