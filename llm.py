"""Optional LLM integration. Adapted from the Ollama streaming pattern in
rakeshsoniiii/LLMs/ch07/01_main-chapter-code/ollama_evaluate.py.
Original: Copyright (c) Sebastian Raschka, Apache License 2.0.
Changes: standard-library HTTP, JSON evidence selection, Gemini support.
"""
import json
import os
import urllib.request

def post(url, payload, headers=None):
    return urllib.request.urlopen(urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type":"application/json", **(headers or {})}), timeout=45)

def generator():
    mode = os.getenv("STUDY_MODEL", "offline").lower()
    if mode == "ollama":
        def generate(prompt):
            data = {"model":os.getenv("OLLAMA_MODEL","llama3.2"),"messages":[{"role":"user","content":prompt}],
                    "options":{"seed":123,"temperature":0,"num_ctx":4096},"stream":True}
            with post("http://localhost:11434/api/chat",data) as response:
                text = "".join(json.loads(line).get("message",{}).get("content","") for line in response if line.strip())
            return json.loads(text.strip().removeprefix("```json").removesuffix("```").strip())
        return generate
    if mode == "gemini":
        def generate(prompt):
            key = os.environ["GEMINI_API_KEY"]
            model = os.getenv("GEMINI_MODEL","gemini-2.5-flash")
            if not model.replace("-","").replace(".","").isalnum():
                raise ValueError("Invalid model name")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            with post(url, {"contents":[{"parts":[{"text":prompt}]}],
                             "generationConfig":{"temperature":0,"responseMimeType":"application/json"}},
                      {"x-goog-api-key":key}) as response:
                data = json.load(response)
            return json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
        return generate
    return None
