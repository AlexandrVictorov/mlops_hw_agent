import asyncio
import json
import time
from mlops.llm import LLMClient

async def check_generation(llm):
    print('\n=== GENERATION ===\n')
    started = time.perf_counter()
    response = await llm.generate('Что такое RAG? Объясни в двух предложениях.', 'Отвечай на русском языке.')
    print('Ответ:', response.output_text)
    print('Время:', round(time.perf_counter()-started, 2), 'сек.')
    print('Статус:', response.status)
    if response.usage:
        print('Входные токены:', response.usage.input_tokens)
        print('Выходные токены:', response.usage.output_tokens)
        print('Всего токенов:', response.usage.total_tokens)
    if response.status != 'completed' or not response.output_text.strip():
        raise RuntimeError('Generation failed')

async def check_tool_calling(llm):
    print('\n=== TOOL CALLING ===\n')
    tools = [{'type':'function','name':'get_account','description':'Получить информацию об аккаунте текущего авторизованного пользователя','parameters':{'type':'object','properties':{'section':{'type':'string','enum':['summary'],'description':'Раздел информации об аккаунте'}},'required':['section'],'additionalProperties':False}}]
    instructions = 'Ты помощник технической поддержки NimbusDesk. Для получения информации об аккаунте обязательно используй инструмент get_account.'
    messages = [{'role':'user','content':'Какой у меня тариф?'}]
    response = await llm.generate(messages, instructions, tools)
    messages.extend(item.model_dump(exclude_none=True) for item in response.output)
    called = False
    for item in response.output:
        if item.type != 'function_call':
            continue
        called = True
        print('Инструмент:', item.name)
        print('Аргументы:', item.arguments)
        print('Call ID:', item.call_id)
        if item.name != 'get_account' or json.loads(item.arguments) != {'section':'summary'}:
            raise ValueError('Некорректный инструмент или аргументы')
        result = {'plan':'Team','storage_limit_gib':500,'storage_used_gib':480}
        print('Результат инструмента:', result)
        messages.append({'type':'function_call_output','call_id':item.call_id,'output':json.dumps(result, ensure_ascii=False)})
    if not called:
        raise RuntimeError('Модель не вызвала инструмент')
    final = await llm.generate(messages, instructions, tools)
    print('Итоговый ответ:', final.output_text)
    if final.status != 'completed' or not final.output_text.strip():
        raise RuntimeError('No final answer')

async def check_streaming(llm):
    print('\n=== STREAMING ===\n')
    started = time.perf_counter()
    first = None
    status = None
    async for event in llm.stream('Объясни простыми словами, что такое Docker.', 'Ответь на русском языке в трех предложениях.'):
        if event.type == 'response.output_text.delta':
            if event.delta.strip() and first is None:
                first = time.perf_counter()-started
            print(event.delta, end='', flush=True)
        elif event.type == 'response.completed':
            status = event.response.status
        elif event.type in {'response.failed','response.incomplete','error'}:
            raise RuntimeError(event.type)
    if first is None or status != 'completed':
        raise RuntimeError('Поток не завершился успешно')
    print('\nTTFT:', round(first,3), 'сек.')
    print('Общее время:', round(time.perf_counter()-started,3), 'сек.')

async def main():
    llm = LLMClient()
    failed = False
    try:
        for check in (check_generation, check_tool_calling, check_streaming):
            try:
                await check(llm)
                print('\nOK')
            except Exception as error:
                failed = True
                print('\nERROR:', type(error).__name__, str(error))
    finally:
        await llm.close()
    return int(failed)

if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
