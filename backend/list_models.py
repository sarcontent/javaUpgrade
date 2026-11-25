import sys
sys.path.insert(0, '.')
from utils.config import get_settings
from groq import Groq

s = get_settings()
client = Groq(api_key=s.groq_api_key)
models = client.models.list()
print("Available models:")
for m in models.data:
    print(" -", m.id)
