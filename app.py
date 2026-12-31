"""Gradio UI and FastAPI routes; run python app.py."""
import os
import json
import secrets
from dataclasses import asdict
import gradio as gr
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from study import *
from llm import generator

def config_auth():
    u,p = os.getenv("STUDY_USERNAME"),os.getenv("STUDY_PASSWORD")
    if bool(u) != bool(p):
        raise RuntimeError("Set both STUDY_USERNAME and STUDY_PASSWORD")
    return (u,p) if u else None

AUTH = config_auth()
security = HTTPBasic(auto_error=False)
def authorize(creds: HTTPBasicCredentials | None = Depends(security)):
    if AUTH and (not creds or not secrets.compare_digest(creds.username.encode(),AUTH[0].encode()) or not secrets.compare_digest(creds.password.encode(),AUTH[1].encode())):
        raise HTTPException(401, "Authentication required",headers={"WWW-Authenticate":"Basic"})

def reset_session():
    passages=sample_passages()
    return passages, gr.update(choices=["All documents"]+document_names(passages),value="All documents"), [], [], [], "Loaded 3 sample documents.", "0 requests"

def upload(files, passages):
    updated=list(passages)
    notes=[]
    for path in (files or []):
        try:
            new=load_document(path)
            updated=[p for p in updated if p.document!=new[0].document]+new
            notes.append(f"Loaded {new[0].document}.")
        except Exception as ex:
            notes.append(f"Skipped {Path(path).name}: {type(ex).__name__}. Check file format and text content.")
    return updated,gr.update(choices=["All documents"]+document_names(updated),value="All documents"),[],[],[], " ".join(notes) or "No files selected.", "0 requests"

def reply(question,chat,passages,document,history,metrics):
    chat=list(chat or [])
    history=list(history or [])
    metrics=list(metrics or [])
    if not question.strip():
        yield "",chat,history,metrics,stats(metrics)
        return
    result=ask(question,passages,document,history,generator())
    history.append(question)
    metrics.append(asdict(result))
    chat += [{"role":"user","content":question},{"role":"assistant","content":""}]
    content=result.answer+f"\n\n*{result.mode} · {result.latency_ms:.1f} ms*"
    # Stream verified output in display-sized chunks, not unverified raw model tokens.
    for offset in range(0,len(content),60):
        chat[-1]={"role":"assistant","content":content[:offset+60]}
        yield "",list(chat),history,metrics,stats(metrics)

def stats(metrics):
    if not metrics:return "0 requests"
    return (f"**{len(metrics)} requests** · {sum(x['refused'] for x in metrics)} declined · "
            f"Average latency: {sum(x['latency_ms'] for x in metrics)/len(metrics):.1f} ms · "
            f"Estimated input/output tokens: {sum(x['input_tokens'] for x in metrics)}/{sum(x['output_tokens'] for x in metrics)}")

with gr.Blocks(title="Study AI | Knowledge assistant") as demo:
    gr.Markdown("# Study AI\nLearn from your notes with page-level evidence.")
    passages=gr.State(sample_passages())
    history=gr.State([])
    metrics=gr.State([])
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Document library")
            files=gr.File(label="Add PDF, TXT or Markdown",file_count="multiple",type="filepath",file_types=[".pdf",".txt",".md"])
            load=gr.Button("Load documents",variant="primary")
            reset=gr.Button("Restore sample notes")
            status=gr.Markdown("3 sample documents loaded.")
            document=gr.Dropdown(["All documents"]+document_names(sample_passages()),value="All documents",label="Document scope")
            analytics=gr.Markdown("0 requests")
        with gr.Column(scale=3):
            with gr.Tab("Ask"):
                chat=gr.Chatbot(label="Conversation",height=440,type="messages")
                prompt=gr.Textbox(label="Question",placeholder="What is tokenization?")
                with gr.Row():
                    send=gr.Button("Ask Study AI",variant="primary")
                    clear=gr.Button("Clear conversation")
            with gr.Tab("Study tools"):
                gr.Markdown("Choose a single document from the library.")
                summary=gr.Button("Summarize document")
                practice=gr.Button("Generate 5 practice questions")
                out=gr.Markdown()
    inputs=[prompt,chat,passages,document,history,metrics]
    outputs=[prompt,chat,history,metrics,analytics]
    prompt.submit(reply,inputs,outputs)
    send.click(reply,inputs,outputs)
    clear.click(lambda: ([],[]),outputs=[chat,history])
    document.change(lambda: ([],[], ""),outputs=[chat,history,out])
    load.click(upload,[files,passages],[passages,document,chat,history,metrics,status,analytics])
    reset.click(reset_session,outputs=[passages,document,chat,history,metrics,status,analytics])
    summary.click(summarize,[passages,document],out)
    practice.click(quiz,[passages,document],out)

api=FastAPI(title="Study AI API",version="1.0")
class Question(BaseModel):
    question:str=Field(min_length=1,max_length=2000)
    document:str="All documents"

@api.get("/health")
def health():return {"status":"ok"}

@api.post("/api/ask",dependencies=[Depends(authorize)])
def api_ask(body:Question):
    return asdict(ask(body.question,sample_passages(),body.document,generator=generator()))

@api.post("/api/stream",dependencies=[Depends(authorize)])
def api_stream(body:Question):
    def events():
        response=api_ask(body)
        for offset in range(0,len(response["answer"]),60):
            yield "data: "+json.dumps({"text":response["answer"][offset:offset+60]})+"\n\n"
        yield "data: "+json.dumps({"done":True,"sources":response["sources"],"latency_ms":response["latency_ms"]})+"\n\n"
    return StreamingResponse(events(),media_type="text/event-stream")

app=gr.mount_gradio_app(api,demo.queue(),path="/",auth=AUTH)
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="0.0.0.0",port=int(os.getenv("PORT","7860")))
