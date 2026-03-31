import os
from dotenv import load_dotenv
print("AGENT SPUŠTĚN")
load_dotenv()
print("OPENAI_API_KEY:", os.getenv("OPENAI_API_KEY"))
print("GITHUB_TOKEN:", os.getenv("GITHUB_TOKEN"))
