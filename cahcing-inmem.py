import dotenv
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.globals import set_llm_cache
from langchain_core.caches import InMemoryCache
from langchain_community.cache import SQLiteCache


import os,dotenv

dotenv.load_dotenv()


set_llm_cache(SQLiteCache(database_path=".mycache.db"))

model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))

template = ChatPromptTemplate([("system","you are a very good assistant , generate answers in roman hinglish , if dont know say so"),("human","{query}")])
prompt = template.format(query="india ka krishi mantri kon hai ?")


with get_usage_metadata_callback() as cb:
    response1 = model.invoke(prompt)
    print(response1.content[0]["text"])
    print(cb.usage_metadata["gemini-3.5-flash-lite"]["total_tokens"])    
  
