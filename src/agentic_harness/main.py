from openai import OpenAI
import openai

client = OpenAI(
    api_key='local',
    base_url = 'http://localhost:8080/v1',
)

models = client.models.list()
model_id = models.data[0].id

completion = client.chat.completions.create(
    model=model_id,
    messages=[
        {
            'role': 'user',
            'content': 'привет, какая ты модель и что умеешь?',
        }
    ],
)

print(completion.choices[0].message.content)
