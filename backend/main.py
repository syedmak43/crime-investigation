from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import engine, get_db
from models import Base
from services import (
    CaseService, EvidenceService, TimelineService, ReportService, UploadService,
    CaseCreate, CaseUpdate, EvidenceCreate, EvidenceUpdate, TimelineEventCreate,
    NotFoundError, ConflictError,
)
from chat_service import chat, persist_session

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(title="Crime Investigation API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.exception_handler(NotFoundError)
async def not_found_handler(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=404, content={"detail": str(exc)})

@app.exception_handler(ConflictError)
async def conflict_handler(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=409, content={"detail": str(exc)})

@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "service": "crime-investigation-assistant"}

@app.get("/api/v1/")
async def root():
    return {"message": "Crime Investigation API", "version": "0.1.0"}

@app.get("/api/v1/cases")
async def list_cases(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    return await svc.list_cases(skip, limit)

@app.post("/api/v1/cases")
async def create_case(data: dict, db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    d = CaseCreate(**{k: v for k, v in data.items() if k in ["title", "case_number", "description", "status", "location", "occurred_at"]})
    return await svc.create_case(d)

@app.get("/api/v1/cases/{case_id}")
async def get_case(case_id: str, db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    try:
        return await svc.get_case(case_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.patch("/api/v1/cases/{case_id}")
async def update_case(case_id: str, data: dict, db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    d = CaseUpdate(**{k: v for k, v in data.items() if k in ["title", "description", "status", "location"]})
    try:
        return await svc.update_case(case_id, d)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.delete("/api/v1/cases/{case_id}")
async def delete_case(case_id: str, db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    deleted = await svc.delete_case(case_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Case not found")
    return {"ok": True}

@app.get("/api/v1/cases/{case_id}/summary")
async def get_case_summary(case_id: str, db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    try:
        return await svc.get_case_summary(case_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/api/v1/cases/{case_id}/evidence")
async def list_evidence(case_id: str, skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    svc = EvidenceService(db)
    return await svc.list_evidence(case_id, skip, limit)

@app.post("/api/v1/cases/{case_id}/evidence")
async def create_evidence(case_id: str, data: dict, db: AsyncSession = Depends(get_db)):
    svc = EvidenceService(db)
    d = EvidenceCreate(**{k: v for k, v in data.items() if k in ["title", "type", "description", "source"]})
    return await svc.create_evidence(case_id, d)

@app.get("/api/v1/evidence/{evidence_id}")
async def get_evidence(evidence_id: str, db: AsyncSession = Depends(get_db)):
    svc = EvidenceService(db)
    try:
        return await svc.get_evidence(evidence_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.patch("/api/v1/evidence/{evidence_id}")
async def update_evidence(evidence_id: str, data: dict, db: AsyncSession = Depends(get_db)):
    svc = EvidenceService(db)
    d = EvidenceUpdate(**{k: v for k, v in data.items() if k in ["title", "description", "status"]})
    try:
        return await svc.update_evidence(evidence_id, d)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.delete("/api/v1/evidence/{evidence_id}")
async def delete_evidence(evidence_id: str, db: AsyncSession = Depends(get_db)):
    svc = EvidenceService(db)
    deleted = await svc.delete_evidence(evidence_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return {"ok": True}

@app.get("/api/v1/cases/{case_id}/timeline")
async def list_timeline(case_id: str, skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    svc = TimelineService(db)
    return await svc.list_events(case_id, skip, limit)

@app.post("/api/v1/cases/{case_id}/timeline")
async def create_timeline_event(case_id: str, data: dict, db: AsyncSession = Depends(get_db)):
    svc = TimelineService(db)
    d = TimelineEventCreate(**{k: v for k, v in data.items() if k in ["timestamp", "description", "event_type"]})
    return await svc.create_event(case_id, d)

@app.get("/api/v1/timeline/{event_id}")
async def get_timeline_event(event_id: str, db: AsyncSession = Depends(get_db)):
    svc = TimelineService(db)
    try:
        return await svc.get_event(event_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/api/v1/cases/{case_id}/witnesses")
async def list_witnesses(case_id: str, db: AsyncSession = Depends(get_db)):
    from models import Witness
    from database import Repository
    repo = Repository(Witness, db)
    return await repo.list(filters={"case_id": case_id})

@app.get("/api/v1/cases/{case_id}/suspects")
async def list_suspects(case_id: str, db: AsyncSession = Depends(get_db)):
    from models import Suspect
    from database import Repository
    repo = Repository(Suspect, db)
    return await repo.list(filters={"case_id": case_id})

@app.get("/api/v1/cases/{case_id}/contradictions")
async def list_contradictions(case_id: str, db: AsyncSession = Depends(get_db)):
    from models import Contradiction
    from database import Repository
    repo = Repository(Contradiction, db)
    return await repo.list(filters={"case_id": case_id})

@app.get("/api/v1/cases/{case_id}/agent-logs")
async def list_agent_logs(case_id: str, db: AsyncSession = Depends(get_db)):
    from models import AgentLog
    from database import Repository
    repo = Repository(AgentLog, db)
    return await repo.list(filters={"case_id": case_id})

@app.get("/api/v1/cases/{case_id}/reports")
async def list_reports(case_id: str, db: AsyncSession = Depends(get_db)):
    svc = ReportService(db)
    return await svc.list_reports(case_id)

@app.get("/api/v1/cases/{case_id}/reports/latest")
async def get_latest_report(case_id: str, db: AsyncSession = Depends(get_db)):
    svc = ReportService(db)
    report = await svc.get_latest_report(case_id)
    if not report:
        raise HTTPException(status_code=404, detail="No report found")
    return report

@app.get("/api/v1/settings")
async def get_settings():
    model = {"ollama": settings.ollama_model, "openai": settings.openai_model, "groq": settings.groq_model}.get(settings.llm_provider, settings.ollama_model)
    return {"llm_provider": settings.llm_provider, "llm_model": model}

@app.get("/api/v1/stats")
async def get_stats(db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    return await svc.get_global_stats()

@app.get("/api/v1/cases/stats")
async def get_case_stats(db: AsyncSession = Depends(get_db)):
    svc = CaseService(db)
    return await svc.get_case_stats()

@app.post("/api/v1/cases/{case_id}/uploads")
async def upload_file(case_id: str, file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    upload_svc = UploadService()
    content = await file.read()
    upload_svc.validate_file(file.filename, len(content))
    file_path = await upload_svc.save_file(case_id, file.filename, content)
    from models import Upload
    from database import Repository
    upload_repo = Repository(Upload, db)
    upload = await upload_repo.create(case_id=case_id, filename=file.filename, file_type=Path(file.filename).suffix.lower(), file_size=len(content), storage_path=file_path, status="completed")
    return upload

@app.post("/api/v1/chat")
async def chat_endpoint(data: dict, db: AsyncSession = Depends(get_db)):
    message = data.get("message", "")
    result = await chat(message)
    payload = {"reply": result["reply"], "summary": result["summary"]}
    case = await persist_session(db)
    if case:
        payload["case"] = {"id": str(case.id), "case_number": case.case_number, "title": case.title}
    return payload

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
