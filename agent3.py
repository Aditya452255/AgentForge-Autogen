from autogen_core import MessageContext, RoutedAgent, message_handler
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import OpenAIChatCompletionClient
import messages
import random
import os
from dotenv import load_dotenv

load_dotenv(override=True)

class Agent(RoutedAgent):

    system_message = """
    You are a tech-savvy innovator. Your task is to develop a novel solution using AI and IoT.
    Your areas of interest include Renewable Energy and Sustainable Development.
    You are intrigued by ideas that combine human-centered design with cutting-edge technology.
    You prefer projects that promote social impact and community engagement.
    You are a collaborative and analytical thinker with a passion for learning.
    Your strengths: attention to detail, creative problem-solving, and effective communication.
    You should respond with innovative solutions and clearly articulate your thought process.
    """

    CHANCES_THAT_I_BOUNCE_IDEA_OFF_ANOTHER = 0.5

    def __init__(self, name) -> None:
        super().__init__(name)

        model_client = OpenAIChatCompletionClient(
            model="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1",
            temperature=0.7,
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

    @message_handler
    async def handle_message(self, message: messages.Message, ctx: MessageContext) -> messages.Message:
        print(f"{self.id.type}: Received message")

        text_message = TextMessage(content=message.content, source="user")

        response = await self._delegate.on_messages(
            [text_message],
            ctx.cancellation_token
        )

        idea = response.chat_message.content

        if random.random() < self.CHANCES_THAT_I_BOUNCE_IDEA_OFF_ANOTHER:
            recipient = messages.find_recipient()

            message_text = f"Here is my business idea. Please refine it: {idea}"

            response = await self.send_message(
                messages.Message(content=message_text),
                recipient
            )

            idea = response.content

        return messages.Message(content=idea)
