import os
from unittest import result
import dotenv
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
dotenv.load_dotenv()


llm = ChatGoogleGenerativeAI(model='gemini-3.5-flash-lite',api_key=os.getenv("GEMINI_API_KEY"))
@tool
def weather_tool(city:str)->str:
    """Check weather in the city  """
    city = city.lower()
    weather={
        "delhi":"temp 23 C sunny",
        "bhopal":"temp 29 c sunny",
        
    }
    return weather.get(city,"city not found")

llm_with_tool = llm.bind_tools([weather_tool])

response = llm_with_tool.invoke("how is the weather in delhi")
for tool_call in response.tool_calls:
    if tool_call['name'] == 'weather_tool':
        result = weather_tool.invoke(tool_call['args'])
    else:
        result='tool not found'    

print(result)
