import asyncio
from langchain_core.tracers.schemas import Run
from langchain_core.runnables import RunnableLambda,RunnableParallel
from langchain_core.runnables import chain

import  asyncio 
@chain
def multipky(x:int)->int:
    return x*2
@chain
def reversestr(text :str)->str:
    text = text[::-1]
    return text
@chain
def upperstr(text :list[str])->list[str]:
    item_list=[]
    for item in text:
        item_list.append(item.upper())
    return item_list    
        

parallel = RunnableParallel({"reversestr":reversestr,"upperstr":upperstr})
def on_start(run:Run):
    print(f"parallel started {run.id} $ {run.name}  ")
def on_end(run:Run):
    print(f"parallel ended {run.id} $ {run.name}  ")
    
def on_error(run:Run,e:Exception):
    print(f"parallel error {run.id} $ {run.name}  ",e)       
parallet_withlistner=parallel.with_listeners(on_start=on_start,on_end=on_end,on_error=on_error)

response = parallet_withlistner.invoke(["hello","kaise","ho"])
print(response)
