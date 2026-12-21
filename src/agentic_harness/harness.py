import json

from opentelemetry.trace import SpanKind, Status, StatusCode

from agentic_harness.client import CLIENT, MODEL_ID
from agentic_harness.telemetry import get_tracer
from agentic_harness.tools import TOOLS, list_dir, make_dir, read_file, write_file

tracer = get_tracer(__name__)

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
    MESSAGES.append({'role': 'user', 'content': user_input})

    with tracer.start_as_current_span("agent.turn") as turn_span:
        turn_span.set_attributes({"user.input": user_input, "agent.max_steps": max_steps})

        for step in range(1, max_steps + 1):
            with tracer.start_as_current_span("llm.completion", kind=SpanKind.CLIENT) as llm_span:
                llm_span.set_attributes({
                    "gen_ai.system": "openai",
                    "gen_ai.request.model": MODEL_ID,
                    "agent.step": step,
                    "llm.messages.count": len(MESSAGES),
                })
                try:
                    completion = CLIENT.chat.completions.create(
                        model=MODEL_ID,
                        tools=TOOLS,
                        messages=MESSAGES,
                    )
                except Exception as exc:
                    llm_span.record_exception(exc)
                    llm_span.set_status(Status(StatusCode.ERROR, str(exc)))
                    turn_span.record_exception(exc)
                    turn_span.set_status(Status(StatusCode.ERROR, str(exc)))
                    raise

                choice = completion.choices[0]
                message = choice.message
                attrs = {}
                if completion.model:
                    attrs["gen_ai.response.model"] = completion.model
                if choice.finish_reason:
                    attrs["gen_ai.response.finish_reasons"] = [choice.finish_reason]
                if completion.usage:
                    attrs.update({
                        "gen_ai.usage.input_tokens": completion.usage.prompt_tokens,
                        "gen_ai.usage.output_tokens": completion.usage.completion_tokens,
                        "gen_ai.usage.total_tokens": completion.usage.total_tokens,
                    })
                if message.content is not None:
                    attrs["llm.response.content"] = message.content
                if message.tool_calls:
                    attrs["llm.response.tool_calls"] = json.dumps(
                        [
                            {"id": tc.id, "name": tc.function.name, "arguments": tc.function.arguments}
                            for tc in message.tool_calls
                        ],
                        ensure_ascii=False,
                    )
                llm_span.set_attributes(attrs)
                llm_span.set_status(Status(StatusCode.OK))

            MESSAGES.append(message)

            if not message.tool_calls:
                reply = message.content or ""
                turn_span.set_attributes({"agent.output": reply, "agent.steps": step})
                turn_span.set_status(Status(StatusCode.OK))
                return reply

            for tool_call in message.tool_calls:
                with tracer.start_as_current_span("tool.execute") as tool_span:
                    tool_span.set_attributes({
                        "gen_ai.tool.name": tool_call.function.name,
                        "gen_ai.tool.call.id": tool_call.id,
                        "gen_ai.tool.arguments": tool_call.function.arguments,
                    })
                    fn = TOOL_MAP.get(tool_call.function.name)
                    try:
                        args = json.loads(tool_call.function.arguments)
                        if fn:
                            result = fn(**args)
                            tool_span.set_status(Status(StatusCode.OK))
                        else:
                            result = f"Unknown tool: {tool_call.function.name}"
                            tool_span.set_status(Status(StatusCode.ERROR, result))
                    except (json.JSONDecodeError, TypeError) as exc:
                        result = f"Tool call error: {exc}"
                        tool_span.record_exception(exc)
                        tool_span.set_status(Status(StatusCode.ERROR, str(exc)))

                    tool_span.set_attribute("gen_ai.tool.result", str(result))

                MESSAGES.append({
                    'role': 'tool',
                    'tool_call_id': tool_call.id,
                    'content': str(result),
                })

        reply = "Reached maximum number of tool steps."
        turn_span.set_attributes({"agent.output": reply, "agent.steps": max_steps})
        turn_span.set_status(Status(StatusCode.ERROR, "max_steps_reached"))
        return reply
    
def agent_loop():
    while True:
        user_input = input('> ')
        reply = get_llm_response(user_input)
        print(reply)