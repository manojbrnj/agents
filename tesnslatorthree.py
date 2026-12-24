from asyncio import graph
from langgraph.types import Send
from typing import TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI
import os,dotenv
from langgraph.graph import END, START, StateGraph


dotenv.load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))

class StepState(TypedDict):
      paragraph:str
      hindi:str
      french:str
      dutch:str
      
      
builder = StateGraph(state_schema=StepState)

def Translate_Hindi(state:StepState)->dict:
    """Translate From English to  Roman Hindi text """
    response = llm.invoke(f"'{state['paragraph']}' translate this paragraph in roman hindi")      
    return {"hindi":response.content}
def Translate_Dutch(state:StepState)->dict:
    """Translate From English to  Roman Hindi text """
    response = llm.invoke(f"'{state['paragraph']}' translate this paragraph in dutch")      
    return {"dutch":response.content}
def Translate_French(state:StepState)->dict:
    """Translate From English to  Roman Hindi text """
    response = llm.invoke(f"'{state['paragraph']}' translate this paragraph in french")      
    return {"french":response.content}

# def Translate_Paragraph(state:StepState):
#     """Traslate this paragraph in english
#     """
#     text = [state["dutch"],state['french'],state["hindi"]]
#     return [Send("Translate_Paragraph",{"paralist": s for s in text})]
builder.add_node("Translate_Hindi",Translate_Hindi)
builder.add_node("Translate_Dutch",Translate_Dutch)
builder.add_node("Translate_French",Translate_French)

builder.add_edge(START,"Translate_Hindi")
builder.add_edge(START,"Translate_Dutch")
builder.add_edge(START,"Translate_French")
builder.add_edge("Translate_Hindi",END)
builder.add_edge("Translate_French",END)
builder.add_edge("Translate_Dutch",END)

graph = builder.compile()

response = graph.invoke({"paragraph":"my name is manoj"},config={"max_concurrency":5})

print(response["paragraph"],"\n\n")
print(response["hindi"],"\n\n")
print(response["french"],"\n\n")
print(response["dutch"],"\n\n")


