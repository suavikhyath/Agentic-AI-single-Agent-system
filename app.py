import os
from dotenv import load_dotenv
import re
import wikipedia
import pandas as pd
import datetime
from typing import List, Dict
import openpyxl

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

import os

from groq import Groq

client = Groq(
    api_key=groq_api_key,
)


class Agent:
    def __init__(self, client, system):
        self.client = client
        self.system = system
        self.messages = []
        if self.messages is not None:
            self.messages.append({"role": "system", "content": self.system})


    def __call__(self, message=""):
        if message:
            self.messages.append({"role": "user", "content": message})
        result = self.execute()
        self.messages.append({"role": "assistant", "content": result})
        return result
    
    def execute(self):
        completion = client.chat.completions.create(
            messages=self.messages,
            model="llama-3.3-70b-versatile",
        )
        return completion.choices[0].message.content
    

system_prompt = """
You run in a loop of Thought, Action, PAUSE, Observation.
At the end of the loop you output an Answer
Use Thought to describe your thoughts about the question you have been asked.
Use Action to run one of the actions available to you - then return PAUSE.
Observation will be the result of running those actions.

Your available actions are:

calculate:
e.g. calculate: 4 * 7 / 3
Runs a calculation and returns the number - uses Python so be sure to use floating point syntax if necessary

get_planet_mass:
e.g. get_planet_mass: Earth
returns weight of the planet in kg

search_wikipedia:
e.g. search_wikipedia: Namibia
Searches Wikipedia for the given topic and returns structured data including:
- title
- url
- summary (short overview)
- content (partial full page text)
- num_links
- num_references

Use the summary field for direct factual answers.
Use the content field for deeper analysis or structured data extraction.
Do not answer from prior knowledge — always rely on the tool output.

create_excel_file:
e.g. create_excel_file: [{"Name": "OpenAI", "Country": "USA"}]
Creates an Excel (.xlsx) file from a list of dictionaries (each dictionary = one row).
Auto-generates a filename if none is provided.
Returns the filename of the created Excel file.

Example session:

Question: What is the mass of Earth times 2?
Thought: I need to find the mass of Earth
Action: get_planet_mass: Earth
PAUSE 

You will be called again with this:

Observation: 5.972e24

Thought: I need to multiply this by 2
Action: calculate: 5.972e24 * 2
PAUSE

You will be called again with this: 

Observation: 1,1944×10e25

If you have the answer, output it as the Answer.

Answer: The mass of Earth times 2 is 1,1944×10e25.

Now it's your turn:
""".strip()

# tools
def calculate(operation):

    return eval(operation)

def get_planet_mass(planet) -> float:
    match planet.lower():
        case "earth":
            return 5.972e24
        case "mars":
            return 6.39e23
        case "jupiter":
            return 1.898e27
        case "saturn":
            return 5.683e26
        case "uranus":
            return 8.681e25
        case "neptune":
            return 1.024e26
        case "mercury":
            return 3.285e23
        case "venus":
            return 4.867e24
        case _:
            return None

def search_wikipedia(query: str) -> dict:
    try:
        page = wikipedia.page(query, auto_suggest=True)
        summary = wikipedia.summary(query, sentences=3)

        return {
            "title": page.title,
            "url": page.url,
            "summary": summary,
            "content": page.content[:3000],  # partial full text
            "num_links": len(page.links),
            "num_references": len(page.references)
        }

    except Exception as e:
        return {"error": str(e)}
    
    
def create_excel_file(data: List[Dict], filename: str = None) -> str:
    try:
        if not data:
            return "No data provided to create Excel file."

        df = pd.DataFrame(data)

        if not filename:
            filename = f"agent_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"  # fixed: added %d
        else:
            if not filename.endswith(".xlsx"):
                filename += ".xlsx"

        abs_filename = os.path.abspath(filename)

        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(abs_filename), exist_ok=True)

        df.to_excel(abs_filename, index=False, engine='openpyxl')

        return f"Excel file created successfully: {abs_filename}"

    except PermissionError:
        return f"Error: Permission denied when writing to {abs_filename}"
    except ImportError:
        return "Error: openpyxl not installed. Run: pip install openpyxl"
    except Exception as e:
        return f"Error creating Excel file: {str(e)}"


def agentLoop(system_prompt, query, max_iterations=10):
    agent = Agent(client, system_prompt)
    tools = {
    "calculate": calculate,
    "get_planet_mass": get_planet_mass,
    "search_wikipedia": search_wikipedia,
    "create_excel_file": create_excel_file
    }
    
    next_prompt = query
    i = 0
    while i < max_iterations:
        result = agent(next_prompt)
        print(result)
        if "PAUSE" in result and "Action" in result:
            action = re.findall(r"Action: ([a-z_]+)\s*:\s*(.+)", result, re.IGNORECASE)
            print(action)
            chosen_action = action[0][0]
            argument = action[0][1]

            if chosen_action in tools.keys():
                match chosen_action:
                    case "calculate":
                        tool_result = calculate(argument)
                    case "get_planet_mass":
                        tool_result = get_planet_mass(argument)
                    case "search_wikipedia":
                        tool_result = search_wikipedia(argument)
                    case "create_excel_file":
                        import ast
                        try:
                            data = ast.literal_eval(argument)
                        except Exception as e:
                            tool_result = f"Error parsing data for Excel: {e}"
                        else:
                            tool_result = create_excel_file(data, 'output.xlsx')
                next_prompt = f"Observation: {tool_result}"
                print(next_prompt)

            # else:
            #     print(f"Unknown action: {chosen_action}")
            #     continue

        if "Answer:" in result:
            print(re.findall(r"Answer: (.+)", result, re.IGNORECASE)[0])
            break
while True:
    user_input = input("How may I assist you? ")
    agentLoop(system_prompt, user_input)
