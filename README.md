# Study AI — AI Study & Knowledge Assistant
Skill Nexis | Generative AI & LLM Development | Week 4 Major Project
Prepared for Aakash K, AI & DS.

## Features
- Three original educational TXT documents included; upload additional text-based PDF, Markdown or TXT notes.
- Gradio chat, source/page references, source-scoped chat history, selected-document summaries and five practice questions.
- IDF-weighted retrieval + optional Gemini or local Ollama LLM evidence selection. Extractive mode is the default, has no API fees and does not pretend to be an LLM.
- Conservative missing-information handling, checks for obvious prompt injection, file size/format validation and scope changes clearing chat memory.
- FastAPI health, JSON and server-sent-event routes, configurable authentication, per-session latency and approximate token metrics.
- Docker deployment configuration and 20-question reproducible evaluation (10 direct, 5 multi-passage, 5 unsupported).

## Run
Python 3.11–3.13 recommended. In PowerShell:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python app.py

Open http://localhost:7860. API docs: http://localhost:7860/docs.
No key is required for offline mode. To use Gemini, set environment variables in your terminal (do not commit credentials):

    $env:STUDY_MODEL = "gemini"
    $env:GEMINI_API_KEY = "YOUR_KEY"
    $env:GEMINI_MODEL = "gemini-2.5-flash"
    python app.py

For local Ollama, install Ollama, pull a supported model, set STUDY_MODEL=ollama and OLLAMA_MODEL=llama3.2. Start Ollama first. The optional models select evidence IDs only; the program renders the verified excerpts itself rather than accepting invented claims. No external model request was used in the recorded offline evaluation.

## Architecture
    TXT/PDF/MD -> page extraction -> passage chunks -> scope filter
      -> IDF-weighted retrieval -> optional LLM evidence selection
      -> citation rendering -> verified response stream
      -> Gradio chat / FastAPI API -> session statistics

TXT/MD page numbering uses form-feed separators; otherwise page 1. PDF page numbers are actual pages. Uploads stay in session state. HTTP API routes use only bundled sample notes; no cross-user shared uploads.

## Evaluate
    python -m unittest discover -s tests -v
    python evaluation/evaluate.py

See evaluation/REPORT.md and evaluation/results.csv. Run independent tests on unfamiliar notes before production use.

## API
GET /health returns status. POST /api/ask returns JSON with answer, source list, declined status and latency. POST /api/stream streams verified answer chunks using SSE. Example body:
    {"question":"What is RAG?","document":"All documents"}

## Deploy (optional)
    docker build -t study-ai .
    docker run --rm -p 7860:7860 study-ai

On Railway or another container host, use this Dockerfile and the platform PORT variable. Set STUDY_USERNAME and STUDY_PASSWORD as secret variables before exposing publicly. When both are set, the Gradio UI and ask endpoints require credentials; do not use a public deployment without HTTPS. The health endpoint is intentionally public. Do not upload private notes to an external model without permission.

## Limitations
This is an internship prototype. The lexical retrieval baseline can miss paraphrases, translations, implicit reasoning or partial answers. Pattern-based prompt injection filtering and citation validation are not complete security guarantees. Scores are from a small controlled test. The default mode is extractive; LLM integration needs a configured model, and streaming is verified answer chunk streaming, not live raw model-token streaming. Token counts are character-based estimates, not billed usage. Scanned PDFs and image uploads are not supported (text-based documents are the PDF assignment requirement). Cost/billing monitoring and cloud hosting are not verified. 

## References
- Skill Nexis Week 4 assignment PDF, AI Study & Knowledge Assistant.
- Provided course repository: https://github.com/rakeshsoniiii/LLMs
- Ollama integration adapted from ch07/01_main-chapter-code/ollama_evaluate.py under Apache-2.0, originally by Sebastian Raschka (https://github.com/rasbt/LLMs-from-scratch). See LICENSE.txt.
- Conceptual continuation of Week 2 Cite-AI: https://github.com/Aakash-436/Cite-AI

## Demo
See DEMO.md for a 2–3 minute recording walkthrough.
