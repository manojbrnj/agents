from email import message

from httpx2 import query
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage,SystemMessage
from langchain_core.prompts import ChatPromptTemplate
import dotenv
import os

from regex import template 

dotenv.load_dotenv()

model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))

template = ChatPromptTemplate([("system","you are a good assistant, generate answer in roman hindi, if dont know say so"),("human","{query}")])
prompt = template.format(query="tell me about template formating kya return karta hai uska propmt bol sakte hai? ")
response = model.invoke(prompt)
print(response.content)