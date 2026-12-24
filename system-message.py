from tempfile import tempdir

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage,SystemMessage
from langchain_core.prompts import ChatPromptTemplate
import dotenv
import os 

dotenv.load_dotenv()

model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))


system_messsage = SystemMessage(content="you are a good assitant, generate answer in roman hindi , if dont know please say so")

message = "prompt engineering kya hai  "

template = ChatPromptTemplate([system_messsage,message])

prompt = template.format()

response = model.invoke(prompt)

print(response.content[0]["text"])