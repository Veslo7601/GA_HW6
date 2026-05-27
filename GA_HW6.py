import os
import uuid
from langchain_core.tools import tool, BaseTool
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.store.memory import InMemoryStore
from langgraph.config import get_store

from pydantic import BaseModel, Field
from typing import Optional, Type

from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")

class AddTaskSchema(BaseModel):
    description: str = Field(default="Опис завдання", description="Опис завдання, яке потрібно додати до списку справ")

class DeleteTaskSchema(BaseModel):
    task_id: str = Field(default="ID завдання", description="ID завдання, яке потрібно видалити зі списку справ")


# TODO: Створіть інструмент для додавання завдань
class AddTask(BaseTool):

    name: str = "add_task"
    description: str = "Додає завдання до списку справ"
    args_schemas: Type[BaseModel] = AddTaskSchema

    def _run(self, task_description: str) -> str:
        task_id = str(uuid.uuid4())
        store = get_store()
        store.put(("todo",), task_id, {"description": task_description})
        return f"Завдання {task_description} успішно додано з ID {task_id}"
    
# TODO: Створіть інструмент для видалення завдання
class DeleteTask(BaseTool):

    name: str = "delete_task"
    description: str = "Видаляє завдання зі списку справ"
    args_schemas: Type[BaseModel] = DeleteTaskSchema

    def _run(self, task_id: str) -> str:
        store = get_store()
        exsist = store.get(("todo",), task_id)

        if exsist is None:
            return f"Завдання з ID {task_id} не знайдено"
        
        store.delete(("todo",), task_id)
        return f"Завдання з ID {task_id} успішно видалено"


# TODO: Створіть інструмент для перегляду всіх завдань
class ViewTasks(BaseTool):

    name: str = "view_tasks"
    description: str = "Показує всі завдання у списку справ"

    def _run(self) -> str:

        store = get_store()
        tasks = store.search(("todo",))
        if not tasks:
            return "Список справ порожній"
        
        result = "Список завдань:\n"
        counter = 1

        for item in tasks:
            result += f"{counter}. ID: {item.key}, Опис: {item.value['description']}\n"
            counter += 1
        return result

# TODO: Створіть агента з інструментами та store

class ToDoAgent:

    def __init__(self, model_name: str):
        self.store = InMemoryStore()
        self.tools = [AddTask(), DeleteTask(), ViewTasks()]
        self.llm = ChatOpenAI(model=model_name, temperature=0, api_key=API_KEY, base_url="https://openrouter.ai/api/v1")

        self.system_prompt = (
            "Ти - TODO-агент. Спілкуйся виключно українською мовою. "
            "Керуй завданнями за допомогою наданих інструментів."
        )

        self.agent = create_agent(model=self.llm, tools=self.tools, store=self.store, system_prompt=self.system_prompt)

    def send_message(self, message: str) -> str:
        response = self.agent.invoke({
            "messages": [
                {"role": "user", "content": message}
            ]
        })

        return response["messages"][-1].content
    

# if __name__ == "__main__":

#     tests = [
#         "Додай: купити хліб",
#         "Додай: подзвонити лікарю",
#         "Покажи всі завдання",
#         "Видали завдання про хліб",
#         "Що залишилось?"
#     ]

#     agent = ToDoAgent(model_name="gpt-4o-mini")

#     for i, test in enumerate(tests, 1):
#         print(f"\n{'='*50}")
#         print(f"TEST {i}: {test}")
#         print('='*50)
#         # TODO: викличте агента та виведіть відповідь
#         response = agent.send_message(test)
#         print(f"Відповідь: {response}")
