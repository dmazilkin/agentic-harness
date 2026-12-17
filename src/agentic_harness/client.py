from openai import OpenAI

CLIENT = OpenAI(
    api_key='local',
    base_url = 'http://localhost:8080/v1',
)

MODEL_ID = CLIENT.models.list().data[0].id