"""Quick test to find which Groq models work with the API key."""
import urllib.request
import json

api_key = "YOUR_DUMMY_API_KEY_HERE"

models = [
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "llama-3.3-70b-versatile",
    "llama3-70b-8192",
    "llama3-8b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
]

for model in models:
    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "say hi"}],
        "max_tokens": 5,
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"{model}: SUCCESS")
    except Exception as e:
        code = getattr(e, "code", "unknown")
        body = ""
        if hasattr(e, "read"):
            body = e.read().decode("utf-8")[:100]
        print(f"{model}: FAILED ({code}) - {body}")
