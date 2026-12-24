from langgraph.graph import add_messages
from langgraph.graph import StateGraph,START,END
from langgraph.types import Send
from typing import TypedDict,Annotated
from operator import add

class OverallState(TypedDict):
      topics:list[str]
      subtopics:list[str]
      final_result:Annotated[list[str],add_messages]
      
class SubTopicState(TypedDict):
      subtopics:str
      research_result:str      
def research_topic(state:SubTopicState):
    subtopic = state['subtopics']
    return {"final_result": f"{subtopic} reasearch complete"}
def add_subtopics(state:OverallState):
    subtopics = ["AI - subtopic","Longterm- subtopic","short term subtopic"]
    return {"subtopics":subtopics}   

def startresearch(state:OverallState):
    topic = state["topics"]
    return [Send("research_topic",{"subtopics":s}) for s in state["subtopics"]]    

builder = StateGraph(state_schema=OverallState)
builder.add_node("add_subtopics",add_subtopics)
builder.add_node("research_topic",research_topic)
builder.add_edge(START,"add_subtopics")
builder.add_conditional_edges("add_subtopics",startresearch)
builder.add_edge("research_topic",END)

graph = builder.compile()
initial_state={
          "topics":"Ai reasearch",
          "subtopics":[],
          "final_result":[],
}
response = graph.invoke(initial_state)
print(response)