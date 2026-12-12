from openai import AsyncOpenAI
from mlops.config import settings

class LLMClient:
    def __init__(self, temperature=0.3, max_output_tokens=1500, timeout=30.0):
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.client = AsyncOpenAI(api_key=settings.api_key_yandex, base_url=settings.yandex_base_url, project=settings.yandex_cloud_folder, timeout=timeout, max_retries=0)

    async def generate(self, input_data, instructions='', tools=None):
        params = dict(model=settings.model_name, temperature=self.temperature, max_output_tokens=self.max_output_tokens, instructions=instructions, input=input_data, store=False)
        if tools:
            params['tools'] = tools
        return await self.client.responses.create(**params)

    async def stream(self, input_data, instructions=''):
        stream = await self.client.responses.create(model=settings.model_name, temperature=self.temperature, max_output_tokens=self.max_output_tokens, instructions=instructions, input=input_data, store=False, stream=True)
        async with stream:
            async for event in stream:
                yield event

    async def close(self):
        await self.client.close()
