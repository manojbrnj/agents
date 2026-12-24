from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
import dotenv
import os 

dotenv.load_dotenv()

model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))

message = HumanMessage(content="Diffrence Between message prompt and template")

response = model.invoke(message)
print(response.content)
