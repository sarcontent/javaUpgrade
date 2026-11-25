import sys
sys.path.insert(0, '.')
from utils.config import get_settings
get_settings.cache_clear()
s = get_settings()
print("Model:", s.groq_model_id)
from groq import Groq
client = Groq(api_key=s.groq_api_key)
resp = client.chat.completions.create(
    model=s.groq_model_id,
    messages=[{"role": "user", "content": "Say: OK"}],
    max_tokens=10
)
print("Response:", resp.choices[0].message.content)
