from fastapi import FastAPI


app = FastAPI(title="Архитектор процессов")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
