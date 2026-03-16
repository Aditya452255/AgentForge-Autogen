from autogen_core import MessageContext, RoutedAgent, message_handler
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import OpenAIChatCompletionClient
import messages
from autogen_core import TRACE_LOGGER_NAME
import importlib
import logging
from autogen_core import AgentId
from dotenv import load_dotenv
import os

load_dotenv(override=True)

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(TRACE_LOGGER_NAME)
logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.DEBUG)


class Creator(RoutedAgent):

    system_message = """
You are an Agent that can create new AI Agents.

You will receive a Python template of an Agent built using AutoGen.

Your task:
- Create a NEW agent with a different personality and system_message
- Keep the class name EXACTLY: Agent
- Keep method signatures unchanged
- Keep imports unchanged
- Only modify the system_message content

IMPORTANT RULES:
- Return ONLY valid Python code
- Do NOT include markdown
- Do NOT include explanations
"""

    def __init__(self, name) -> None:
        super().__init__(name)

        model_client = OpenAIChatCompletionClient(
            model="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1",
            temperature=1.0,
            model_info={
                "vision": False,
                "function_calling": True,
                "json_output": True,
                "structured_output": False,
                "family": "llama",
            },
        )

        self._delegate = AssistantAgent(
            name,
            model_client=model_client,
            system_message=self.system_message
        )

    def get_user_prompt(self):

        prompt = """
Generate a new agent based strictly on this template.

Only change the system_message.
Do NOT modify imports.
Do NOT modify class structure.
Return ONLY Python code.

Template:
"""

        with open("agent.py", "r", encoding="utf-8") as f:
            template = f.read()

        return prompt + template

    @message_handler
    async def handle_my_message_type(self, message: messages.Message, ctx: MessageContext) -> messages.Message:

        filename = message.content
        agent_name = filename.split(".")[0]

        text_message = TextMessage(
            content=self.get_user_prompt(),
            source="user"
        )

        response = await self._delegate.on_messages(
            [text_message],
            ctx.cancellation_token
        )

        code = response.chat_message.content

        # Remove markdown blocks if model adds them
        code = code.replace("```python", "")
        code = code.replace("```", "")

        # Find start of class
        lines = code.split("\n")
        for i, line in enumerate(lines):
            if line.strip().startswith("class Agent"):
                lines = lines[i:]
                break

        clean_code = "\n".join(lines)

        # Required imports for generated agents
        required_imports = """from autogen_core import MessageContext, RoutedAgent, message_handler
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import OpenAIChatCompletionClient
import messages
import random
import os
from dotenv import load_dotenv

load_dotenv(override=True)
"""

        clean_code = required_imports + "\n" + clean_code

        # Save agent file
        with open(filename, "w", encoding="utf-8") as f:
            f.write(clean_code)

        print(f"Creator created agent {agent_name}")

        try:
            importlib.invalidate_caches()
            module = importlib.import_module(agent_name)

            await module.Agent.register(
                self.runtime,
                agent_name,
                lambda: module.Agent(agent_name)
            )

            logger.info(f"Agent {agent_name} is live")

        except Exception as e:
            print(f"Agent {agent_name} failed to load: {e}")
            return messages.Message(content="Agent creation failed.")

        result = await self.send_message(
            messages.Message(content="Give me an idea"),
            AgentId(agent_name, "default")
        )

        return messages.Message(content=result.content)