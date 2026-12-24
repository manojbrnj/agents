from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.callbacks import get_usage_metadata_callback
import os,dotenv
from pydantic import BaseModel, Field
dotenv.load_dotenv()

model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))

template = ChatPromptTemplate({("system","you are a good assistant,generate answers in roman hindi, if dont know say so"),("human","{query}")})
prompt = template.format(query="amazon par best shoes ke bare me batao latest shoes size 8 uk ")

class Product_details(BaseModel):
    name:str
    price:int
    size:int
    description:str
    company:str
    release_date:str = Field(description="dd-MMMM-yyyy")
    
llm_structure = model.with_structured_output(Product_details)
with get_usage_metadata_callback() as cb:
    response = llm_structure.invoke(prompt)
    print(response)
    
# response = model.invoke(prompt)    
print(cb.usage_metadata)