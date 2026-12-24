from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import os
load_dotenv()
model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0,api_key=os.environ.get("GEMINI_API_KEY"))
response = model.batch(["where is statue of liberty","why  statue of liberty is there","who build  statue of liberty"])

for i,msg in enumerate(response):
    print(i,".",msg.content[0]["text"],"\n\n")