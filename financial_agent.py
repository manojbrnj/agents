
from ast import Try
from csv import Error
from pprint import pprint
from turtle import mode

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import ToolRuntime
from dataclasses import dataclass
from langchain.agents import create_agent
from langchain_core.messages import ToolMessage,AIMessage
from langchain_core.tools import tool
import dotenv,os
from langchain.tools.tool_node import ToolCallRequest
from langchain.chat_models import init_chat_model
from langchain.agents.middleware import wrap_model_call,ModelRequest,ModelResponse,dynamic_prompt,wrap_tool_call
dotenv.load_dotenv()

standard_model = init_chat_model(model="google_genai:gemini-3.5-flash-lite",max_output_tokens=512, temperature=0.3,api_key=os.getenv("GEMINI_API_KEY"))
premium_model = init_chat_model(model="google_genai:gemini-4-hydrogen",max_output_tokens=2048, temperature=0.2,api_key=os.getenv("GEMINI_API_KEY"))
gold_model = init_chat_model(model="google_genai:gemini-4-carbon",api_key=os.getenv("GEMINI_API_KEY"))
# define middlewares
@wrap_model_call
def dynamic_model_selector(request:ModelRequest,handler)->ModelResponse:
    """ Select model based on user tier
    """
    tier = request.runtime.context.membership #standard premimum gold
    if tier =="standard":
        request.override(model=standard_model)
    elif tier == "premium":
        request.override(model=premium_model)
    elif tier == "gold":
        request.override(model=gold_model)
    else:
        request.override(model=standard_model)            
    return  handler(request)

@dynamic_prompt
def tier_based_prompt(request:ModelRequest)->str:
    tier = request.runtime.context.membership
    user_name = request.runtime.context.name
  
    base_prompt = (
        f"You are a personal finance assistant helping {user_name}.\n"
        "Capabilities:\n"
        "- Check account balances\n"
        "- View recent transactions\n"
        "- Calculate budget recommendations\n"
        "- Provide personalized greetings\n"
        "Core Rules:\n"
        "- Always greet the user first\n"
        "- Always use tools to get accurate user data before responding\n"
        "- If you don't know, clearly say so\n"
        "- Format monetary values clearly\n"
    )

    if tier == "gold":
        return base_prompt + (
            "\nGold Member Guidelines:\n"
            "- Provide detailed, comprehensive financial analysis\n"
            "- Offer proactive suggestions for wealth growth and optimization\n"
            "- Include relevant market insights when useful\n"
            "- Be thorough and consultative, explaining complex concepts clearly\n"
        )

    if tier == "premium":
        return base_prompt + (
            "\nPremium Member Guidelines:\n"
            "- Provide helpful explanations with your responses\n"
            "- Offer practical tips for financial improvement\n"
            "- Balance detail with clarity in a friendly, informative tone\n"
        )

    # Default: standard (safe fallback for 512 token cap)
    return base_prompt + (
        "\nStandard Member Guidelines:\n"
        "- Be concise, clear, and direct\n"
        "- Focus strictly on the specific request\n"
        "- Keep responses brief and helpful\n"
    )
       
    
@dataclass
class UserContext:
    name:str
    user_id:str
    membership:str
    currency:str

alex=UserContext('sarah','user_003','gold','inr')


DATA_BASE = {
    "user_001": {
        "name": "alex",
        "user_id": "user_001",
        "membership": "standard",
        "currency": "inr",
        "balances": {
            "saving": 4000,
            "current": 50000,
            "investment": 80000
        },
        "transactions": {
            "saving": [
                {"date": "28-03-1991", "description": "water heater purchased", "amount": 10000},
                {"date": "28-03-1991", "description": "water cooler purchased", "amount": 30000},
                {"date": "26-03-1992", "description": "almirah purchased", "amount": 10000},
                {"date": "28-03-1993", "description": "laptop purchased", "amount": 10000},
                {"date": "21-03-1994", "description": "tv purchased", "amount": 40000},
                {"date": "28-03-1995", "description": "geagure purchased", "amount": 10000},
                {"date": "24-03-1996", "description": "sofa purchased", "amount": 70000}
            ],
            "current": [
                {"date": "28-03-1991", "description": "water heater purchased", "amount": 10000},
                {"date": "28-03-1991", "description": "water cooler purchased", "amount": 30000},
                {"date": "26-03-1992", "description": "almirah purchased", "amount": 10000},
                {"date": "28-03-1993", "description": "laptop purchased", "amount": 10000},
                {"date": "21-03-1994", "description": "tv purchased", "amount": 40000},
                {"date": "28-03-1995", "description": "geagure purchased", "amount": 10000},
                {"date": "24-03-1996", "description": "sofa purchased", "amount": 70000}
            ],
            "investments": [
                {"date": "28-03-1991", "description": "water heater purchased", "amount": 10000},
                {"date": "28-03-1991", "description": "water cooler purchased", "amount": 30000},
                {"date": "26-03-1992", "description": "almirah purchased", "amount": 10000},
                {"date": "28-03-1993", "description": "laptop purchased", "amount": 10000},
                {"date": "21-03-1994", "description": "tv purchased", "amount": 40000},
                {"date": "28-03-1995", "description": "geagure purchased", "amount": 10000},
                {"date": "24-03-1996", "description": "sofa purchased", "amount": 70000}
            ]
        }
    },

    "user_002": {
        "name": "john",
        "user_id": "user_002",
        "membership": "premium",
        "currency": "usd",
        "balances": {
            "saving": 25000,
            "current": 75000,
            "investment": 150000
        },
        "transactions": {
            "saving": [
                {"date": "10-01-2026", "description": "salary credited", "amount": 50000},
                {"date": "12-01-2026", "description": "grocery purchased", "amount": 5000},
                {"date": "15-01-2026", "description": "electricity bill", "amount": 2000}
            ],
            "current": [
                {"date": "11-01-2026", "description": "office supplies", "amount": 10000},
                {"date": "16-01-2026", "description": "business payment", "amount": 25000}
            ],
            "investments": [
                {"date": "05-01-2026", "description": "stock investment", "amount": 50000},
                {"date": "20-01-2026", "description": "mutual fund", "amount": 30000}
            ]
        }
    },

    "user_003": {
        "name": "sarah",
        "user_id": "user_003",
        "membership": "gold",
        "currency": "eur",
        "balances": {
            "saving": 12000,
            "current": 35000,
            "investment": 95000
        },
        "transactions": {
            "saving": [
                {"date": "02-02-2026", "description": "salary credited", "amount": 4000},
                {"date": "05-02-2026", "description": "shopping", "amount": 800},
                {"date": "10-02-2026", "description": "rent paid", "amount": 1200}
            ],
            "current": [
                {"date": "12-02-2026", "description": "restaurant payment", "amount": 500},
                {"date": "15-02-2026", "description": "insurance premium", "amount": 1000}
            ],
            "investments": [
                {"date": "01-02-2026", "description": "gold investment", "amount": 5000},
                {"date": "18-02-2026", "description": "mutual fund", "amount": 3000}
            ]
        }
    },

    "user_004": {
        "name": "michael",
        "user_id": "user_004",
        "membership": "standard",
        "currency": "gbp",
        "balances": {
            "saving": 8000,
            "current": 22000,
            "investment": 45000
        },
        "transactions": {
            "saving": [
                {"date": "03-03-2026", "description": "salary credited", "amount": 6000},
                {"date": "07-03-2026", "description": "mobile purchased", "amount": 500},
                {"date": "12-03-2026", "description": "food purchased", "amount": 300}
            ],
            "current": [
                {"date": "05-03-2026", "description": "fuel purchased", "amount": 200},
                {"date": "15-03-2026", "description": "car insurance", "amount": 1500}
            ],
            "investments": [
                {"date": "02-03-2026", "description": "stock investment", "amount": 10000},
                {"date": "17-03-2026", "description": "bond investment", "amount": 5000}
            ]
        }
    },

    "user_005": {
        "name": "emma",
        "user_id": "user_005",
        "membership": "platinum",
        "currency": "inr",
        "balances": {
            "saving": 150000,
            "current": 250000,
            "investment": 750000
        },
        "transactions": {
            "saving": [
                {"date": "01-04-2026", "description": "salary credited", "amount": 100000},
                {"date": "05-04-2026", "description": "house rent", "amount": 25000},
                {"date": "10-04-2026", "description": "shopping", "amount": 15000}
            ],
            "current": [
                {"date": "02-04-2026", "description": "business income", "amount": 80000},
                {"date": "12-04-2026", "description": "office expenses", "amount": 20000}
            ],
            "investments": [
                {"date": "03-04-2026", "description": "mutual fund", "amount": 100000},
                {"date": "15-04-2026", "description": "fixed deposit", "amount": 200000}
            ]
        }
    },

    "user_006": {
        "name": "david",
        "user_id": "user_006",
        "membership": "premium",
        "currency": "usd",
        "balances": {
            "saving": 18000,
            "current": 42000,
            "investment": 110000
        },
        "transactions": {
            "saving": [
                {"date": "01-05-2026", "description": "salary credited", "amount": 12000},
                {"date": "04-05-2026", "description": "online shopping", "amount": 1500},
                {"date": "09-05-2026", "description": "internet bill", "amount": 100}
            ],
            "current": [
                {"date": "02-05-2026", "description": "business income", "amount": 20000},
                {"date": "14-05-2026", "description": "office rent", "amount": 3000}
            ],
            "investments": [
                {"date": "03-05-2026", "description": "stock investment", "amount": 25000},
                {"date": "18-05-2026", "description": "mutual fund", "amount": 15000}
            ]
        }
    }
}

# financialAgent = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))
model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",api_key=os.getenv("GEMINI_API_KEY"))
@tool
def get_balance(account_type:str,runtime:ToolRuntime[UserContext]=None)->str:
    """Check account balance"""
    user_id = runtime.context.user_id
    name = runtime.context.name
    user_data = DATA_BASE.get(user_id,{})
    print(user_data)
    account_key = account_type.strip().lower()
    if account_key == "savings":
       account_key = "saving"
    balances= user_data.get("balances",{}).get(account_key)
    if not balances:
        return f"{account_type} account not exist"
    currency = runtime.context.currency
    if currency =='inr':
       balances = balances *100 
        
    result = balances
    return f"Account Balance is rupees {result}"
        
   
@tool
def get_transactions(account_type:str,limit:int=4,runtime:ToolRuntime[UserContext]=None)->str:
    """Collect account transaction details

    Args:
        account_type: Type of account - saving,current,investment
        limit (int, optional): _description_. Defaults to 4.

    Returns:
        str: _description_
    """
    user_id = runtime.context.user_id
    name = runtime.context.name
    transactions = DATA_BASE.get(user_id,{}).get("transactions",{})
    
    
    account_transaction = transactions.get(account_type.lower(),[])[:limit]
    if not account_transaction:
        return f"No transaction found for {account_type} account"
    result=f"Recent transaction for {account_type} \n\n"
    for item in account_transaction:
        result += f"\n {item["date"]}|{item["description"]}|{item["amount"]} \n "
    return result  

@tool 
def calculate_budget(salary_amount:int,expense_category:str):
    """Calculate budget based on salary"""
    allocation={
        "housing":0.15,
        "petrol":0.05,
        "grocery":0.10,
        "health":0.20
    }
    
    if not allocation.get(expense_category,0) :
       return f"{expense_category} not found" 
        
    expense_percent =  salary_amount * allocation.get(expense_category,0)
    return f" \n Expense percentage for {expense_category} is {expense_percent} \n"
@tool 
def greet_user(runtime:ToolRuntime[UserContext]=None):
    """Greet User Before doing anything"""
    user_id = runtime.context.user_id
    name = runtime.context.name
    return f"Hello {name } welcome to BASIC_FINANCIAL_AGENT"
@tool
def transfer_money(amount:int,from_account:str,to_account:str,runtime:ToolRuntime[UserContext]=None):
    """ Transfer amount between accounts 
    """
    user_name = runtime.context.name
    user_data = DATA_BASE.get(runtime.context.user_id)
    debit_from = user_data.get("balances",{}).get(from_account,{})
    if not debit_from:
        raise ValueError(f"{from_account} not exist in the DB")
    elif amount > debit_from:
        raise  ValueError(f"Insufficiant fund in {from_account} account")
    deposite_to = user_data.get("balances",{}).get(to_account,{})
    if not deposite_to:
            raise ValueError(f"{deposite_to} not exist in the DB")
    
    return f"Successfull amount transfered"
@wrap_tool_call
def handle_tool_error(request:ToolCallRequest,handler)->ToolMessage:
    """Gracefully handle toolexecution error"""
    tool_name = request.tool_call["name"]
    try:
        handler(request)
    except ValueError as e:
        error_message= f"{tool_name} failed {str(e)}"
        print(f"[Error Handler] cought ValueError{str(e)}")
        return ToolMessage(content=error_message,tool_call_id=request.tool_call["id"],tool_name=tool_name)
    

    
SYSTEM_PROMPT = """ Role; you are a helpful assistant.
                    Task:
                    - Check account balance 
                    - View recent transactions
                    - calculate budget recommandation
                    Instructions:
                    - First greet user
                    - Be helpful and informatiove
                    - if dont know say so
                    - use tool to get accurate information before response
                    - Formate monetry values clearly
                  
                     """

financialAgent = create_agent(model=standard_model,tools=[get_balance,get_transactions,calculate_budget,greet_user,transfer_money],context_schema=UserContext,middleware=[dynamic_model_selector,tier_based_prompt])

def main():
    print("="*60)
    print("STAGE 1 FINANCIAL ASSITANT")
    print("=" * 60)
    
    balance_check = "transfer 100 from saving to current account "
    
    pprint(f"\n Query : {balance_check}")
    response = financialAgent.invoke({"messages":[{"role":"user","content":balance_check}]},context=alex)
    pprint(f"Agent :{response['messages'][-1].content}")
    
if __name__ == "__main__":
    main()    


