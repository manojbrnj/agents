from urllib import response

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
import dotenv
import os

from openai import api_key
dotenv.load_dotenv()

model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))
@tool
def get_weather(city:str)->str:
    """Get current weather for city"""
    return f"{city}: 32'C sunny"

tool_model = model.bind_tools([get_weather])

response = tool_model.invoke("what is the weather of delhi")
print(response.tool_calls)
