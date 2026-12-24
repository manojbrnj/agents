from langchain_core.tools import tool
from typing import Literal, TypedDict
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
import dotenv
import os
dotenv.load_dotenv()

class ArticleState(TypedDict):
    topic:str
    outline:str
    draft:str
    final_draft:str

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv('GEMINI_API_KEY'))
def get_text(response) -> str:
    """Safely extract plain string whether content is str or list of blocks."""
    if isinstance(response.content, str):
        return response.content
    if isinstance(response.content, list):
        return "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in response.content
        )
    return str(response.content)   

def Generate_outline(state:ArticleState)->dict:
    """Generate outline in an order to create story for given topic  
    """
    response = llm.invoke(f"'{state['topic']}' atleast generate 4 outline on this topic ")
    return {"outline":get_text(response)}
    

def Generate_draft(state:ArticleState)->dict:
    """Generate complete esay to understand and relatively simple story based  draft for given topic
    """
    response = llm.invoke(f" Is outline bassis par story likho \n'{state["outline"]}' ")
    return {"draft":response.content}
    

def Select_Node(state:ArticleState)-> Literal["Generate_outline","Generate_draft"]:
    """ Simple deterministic gate : if ouline is not enough or less to create a story this node behave as router to select node accordint to condition """
    if len(state["outline"].strip())<104:
        return "Generate_outline"
    return "Generate_draft"    
    

def Generate_final_draft(state:ArticleState)->dict:
    """ Check grammer and mistakes in give draft make it esay to understand """
    response = llm.invoke(f"'{state['draft']}' check story should be relatively simple and should be outlines relative to each other,check grammer mistakes and relationsship ")
    return {"final_draft":response.content}

builder = StateGraph(state_schema=ArticleState)

builder.add_node("Generate_outline",Generate_outline)
builder.add_node("Generate_draft",Generate_draft)
builder.add_node("Generate_final_draft",Generate_final_draft)

builder.add_edge(START,"Generate_outline")
builder.add_conditional_edges("Generate_outline",Select_Node,{"Generate_outline":"Generate_outline","Generate_draft":"Generate_draft"})
builder.add_edge("Generate_draft","Generate_final_draft")
builder.add_edge("Generate_final_draft",END)
graph = builder.compile()
response = graph.invoke({"topic":"graph invoke se kya kya hota kya direct state update bhi hota hai ek puri kahanni bana do ispe hinglish me"},config={"recursion_limit":5})
print(f"'{"*" * 40 }' \n\n")
print(f"'{response['outline']}' \n\n")
print(f"'{response['final_draft']}'")
print("*" * 40 )