from fastapi import FastAPI

app = FastAPI(title="Naira-USD Finance API")

@app.get("/health")
def health_check():
    return {"status": "OK"}