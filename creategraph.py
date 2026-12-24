from typing import Annotated, TypedDict

from langgraph.graph import StateGraph,START,END, add_messages
from langchain_core.messages import AnyMessage

class State(TypedDict):
    messages: Annotated[list[AnyMessage],add_messages]
    
    
builder = StateGraph(state_schema=State)

def add_hello(state:State):
        return {"messages": "Hello" }
def add_world(state:State):
        return {"messages": "World" }
            
builder.add_node("hello", add_hello)
builder.add_node("world", add_world)

builder.add_edge(START, "hello")
builder.add_edge("hello", "world")
builder.add_edge("world", END) 

graph = builder.compile()


response = graph.invoke({"messages": []})

print(response)   