import os
import sys

# Load env vars from .env
with open('.env', 'r') as f:
    for line in f:
        if line.strip() and not line.startswith('#'):
            key, val = line.strip().split('=', 1)
            os.environ[key] = val

sys.path.append(os.getcwd())
from backend.core.llm_providers import call_gemini, call_qwen, call_openrouter, call_llm

messages = [{"role": "user", "content": "Reply with 'OK' if you can read this."}]

print("--- Testing Gemini ---")
try:
    res = call_gemini(messages)
    print("Gemini result:", res)
except Exception as e:
    print("Gemini exception:", e)

print("\n--- Testing OpenRouter ---")
try:
    res = call_openrouter(messages)
    print("OpenRouter result:", res)
except Exception as e:
    print("OpenRouter exception:", e)

print("\n--- Testing Qwen ---")
try:
    res = call_qwen(messages)
    print("Qwen result:", res)
except Exception as e:
    print("Qwen exception:", e)

print("\n--- Testing Auto Fallback ---")
try:
    res = call_llm(messages, target_ai="auto")
    print("Auto Fallback result:", res)
except Exception as e:
    print("Auto exception:", e)
