from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse

app = FastAPI()

@app.get("/metrics")
async def metrics():
    return PlainTextResponse("ok")

@app.get("/")
async def root():
    return HTMLResponse("<h1>AusNet Process Intelligence Platform</h1><p>App is running.</p>")

@app.get("/health")
async def health():
    return {"status": "ok"}
