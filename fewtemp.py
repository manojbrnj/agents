from langchain_core.messages import SystemMessage,HumanMessage
from langchain_core.prompts import FewShotChatMessagePromptTemplate,ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import os
load_dotenv()

messages=[{"input":"2+2","output":"5"},{"input":"3+4","output":"7"}]
example_temp= ChatPromptTemplate([("human","{input}"),("ai","{output}")])

few_temp = FewShotChatMessagePromptTemplate(examples=messages,example_prompt=example_temp)

final_template= ChatPromptTemplate.from_messages([SystemMessage(content="you are a good assistant"),few_temp,HumanMessage(content="5+9")])
model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0,api_key=os.environ.get("GEMINI_API_KEY"))
formated_temp = final_template.format()
response = model.invoke(formated_temp)
print(response)
