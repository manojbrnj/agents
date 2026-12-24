from asyncio import graph
from operator import add
import random

from langgraph.graph import StateGraph,START,END
from langgraph.types import RetryPolicy
from typing import TypedDict,Annotated

from sqlalchemy import true

class WeatherState(TypedDict):
      city:str
      tempratures:float
      conditions:str
      
class APIError(Exception):
    pass
def fetch_weather(state:WeatherState):
    city = state['city']
    if random.random() <0.7:
       print(f"X-API call failed for {city}")
       raise APIError(f"Weather API timout of {city}")
    print(f"Successfully fetched weather for {city}")
    temp = round(random.uniform(15,30),1)
    conditions = random.choice(['Sunny','Cloudy','Partially Cloudy'])
    return{
        "tempratures":temp,
        "conditions":conditions
    }
def format_result(state:WeatherState):
    print(f"\n Weather Report for {state['city']}")
    print(f"Temprature: {state['tempratures']} degrees")
    print(f"Conditions: {state['conditions']}")    
            
builder = StateGraph(state_schema=WeatherState)

builder.add_node("fetch_weather",fetch_weather,retry_policy=RetryPolicy(max_attempts=5,initial_interval=1,backoff_factor=2,max_interval=128,jitter=true,retry_on=APIError))
builder.add_node("format_result",format_result)
builder.add_edge(START,'fetch_weather')
builder.add_edge('fetch_weather','format_result')
builder.add_edge('format_result',END)

graph = builder.compile()
try:
    result = graph.invoke({
        "city":"san francisco",
        "temprature":0.0,
        "conditions":""
    })
    print(f"\n Final Result : {result}")
except Exception as e:
    print(f"\n All retry attempts exhausted:{e}")    
      
      

      