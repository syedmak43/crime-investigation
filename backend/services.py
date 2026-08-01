from collections.abc import Sequence
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass
from sqlalchemy import select, func, text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession
import aiofiles
import uuid

from config import settings
from database import Repository
from models import Case, Evidence, Suspect, Witness, Contradiction, TimelineEvent, InvestigationReport, AgentLog

@dataclass
class CaseCreate:
    title: str
    case_number: str
    description: str | None = None
    status: str = "open"
    location: str | None = None
    occurred_at: str | None = None

@dataclass
class CaseUpdate:
    title: str | None = None
    description: str | None = None
    status: str | None = None
    location: str | None = None

@dataclass
class EvidenceCreate:
    title: str
    type: str = "physical"
    description: str | None = None
    source: str | None = None

@dataclass
class EvidenceUpdate:
    title: str | None = None
    description: str | None = None
    status: str | None = None

@dataclass
class TimelineEventCreate:
    timestamp: str
    description: str
    event_type: str = "observation"

class NotFoundError(Exception):
    pass

class ConflictError(Exception):
    pass

class CaseService:
    def __init__(self, session: AsyncSession):
        self.repo = Repository(Case, session)
        self.session = session

    async def create_case(self, data: CaseCreate) -> Case:
        existing = await self.repo.list(filters={"case_number": data.case_number})
        if existing:
            raise ConflictError(f"Case with number '{data.case_number}' already exists")
        return await self.repo.create(**{k: v for k, v in data.__dict__.items() if v is not None})

    async def get_case(self, case_id: str) -> Case:
        case = await self.repo.get(case_id)
        if not case:
            raise NotFoundError(f"Case {case_id} not found")
        return case

    async def list_cases(self, skip: int = 0, limit: int = 100) -> Sequence[Case]:
        return await self.repo.list(skip=skip, limit=limit, order_by="created_at desc")

    async def update_case(self, case_id: str, data: CaseUpdate) -> Case:
        kwargs = {k: v for k, v in data.__dict__.items() if v is not None}
        case = await self.repo.update(case_id, **kwargs)
        if not case:
            raise NotFoundError(f"Case {case_id} not found")
        return case

    async def delete_case(self, case_id: str) -> bool:
        return await self.repo.delete(case_id)

    async def get_case_summary(self, case_id: str) -> dict:
        case = await self.get_case(case_id)
        counts = await self.session.execute(
            select(
                func.count(Evidence.id).label("evidence_count"),
                func.count(Suspect.id).label("suspect_count"),
                func.count(Witness.id).label("witness_count"),
                func.count(Contradiction.id).label("contradiction_count"),
                func.count(TimelineEvent.id).label("timeline_event_count"),
            ).select_from(Case)
            .outerjoin(Evidence, Evidence.case_id == Case.id)
            .outerjoin(Suspect, Suspect.case_id == Case.id)
            .outerjoin(Witness, Witness.case_id == Case.id)
            .outerjoin(Contradiction, Contradiction.case_id == Case.id)
            .outerjoin(TimelineEvent, TimelineEvent.case_id == Case.id)
            .where(Case.id == case_id)
        )
        row = counts.one()
        return {
            "id": str(case.id), "title": case.title, "case_number": case.case_number,
            "status": case.status.value if hasattr(case.status, "value") else case.status,
            "evidence_count": row.evidence_count or 0, "suspect_count": row.suspect_count or 0,
            "witness_count": row.witness_count or 0, "contradiction_count": row.contradiction_count or 0,
            "timeline_event_count": row.timeline_event_count or 0,
            "created_at": str(case.created_at), "updated_at": str(case.updated_at),
        }

    async def get_case_stats(self) -> dict:
        result = await self.session.execute(select(func.count(Case.id), Case.status).group_by(Case.status))
        rows = result.all()
        total = sum(r[0] for r in rows)
        by_status = {}
        for status_val, count in rows:
            key = status_val.value if hasattr(status_val, "value") else status_val
            by_status[key] = count
        return {"total_cases": total, "by_status": by_status}

    async def get_global_stats(self) -> dict:
        tables = {
            "total_cases": Case, "total_evidence": Evidence,
            "total_suspects": Suspect, "total_witnesses": Witness,
            "total_contradictions": Contradiction, "total_timeline_events": TimelineEvent,
            "total_agent_runs": AgentLog,
        }
        result = {}
        for key, model in tables.items():
            count = (await self.session.execute(select(func.count(model.id)))).scalar() or 0
            result[key] = count
        status_result = await self.session.execute(select(Case.status, func.count(Case.id)).group_by(Case.status))
        by_status = {}
        for status_val, count in status_result.all():
            key = status_val.value if hasattr(status_val, "value") else status_val
            by_status[key] = count
        result["by_status"] = by_status
        return result

class EvidenceService:
    def __init__(self, session: AsyncSession):
        self.repo = Repository(Evidence, session)

    async def create_evidence(self, case_id: str, data: EvidenceCreate) -> Evidence:
        return await self.repo.create(case_id=case_id, **{k: v for k, v in data.__dict__.items() if v is not None})

    async def get_evidence(self, evidence_id: str) -> Evidence:
        ev = await self.repo.get(evidence_id)
        if not ev:
            raise NotFoundError(f"Evidence {evidence_id} not found")
        return ev

    async def list_evidence(self, case_id: str, skip: int = 0, limit: int = 100) -> Sequence[Evidence]:
        return await self.repo.list(skip=skip, limit=limit, filters={"case_id": case_id})

    async def update_evidence(self, evidence_id: str, data: EvidenceUpdate) -> Evidence:
        kwargs = {k: v for k, v in data.__dict__.items() if v is not None}
        ev = await self.repo.update(evidence_id, **kwargs)
        if not ev:
            raise NotFoundError(f"Evidence {evidence_id} not found")
        return ev

    async def delete_evidence(self, evidence_id: str) -> bool:
        return await self.repo.delete(evidence_id)

    async def count_by_case(self, case_id: str) -> int:
        return await self.repo.count(filters={"case_id": case_id})

class TimelineService:
    def __init__(self, session: AsyncSession):
        self.repo = Repository(TimelineEvent, session)
        self.session = session

    async def create_event(self, case_id: str, data: TimelineEventCreate) -> TimelineEvent:
        return await self.repo.create(case_id=case_id, **{k: v for k, v in data.__dict__.items() if v is not None})

    async def list_events(self, case_id: str, skip: int = 0, limit: int = 100) -> Sequence[TimelineEvent]:
        return await self.repo.list(skip=skip, limit=limit, filters={"case_id": case_id}, order_by="timestamp asc")

    async def get_event(self, event_id: str) -> TimelineEvent:
        ev = await self.repo.get(event_id)
        if not ev:
            raise NotFoundError(f"Timeline event {event_id} not found")
        return ev

    async def delete_events_for_case(self, case_id: str) -> None:
        stmt = select(TimelineEvent).where(TimelineEvent.case_id == case_id)
        result = await self.session.execute(stmt)
        for ev in result.scalars().all():
            await self.session.delete(ev)
        await self.session.commit()

class ReportService:
    def __init__(self, session: AsyncSession):
        self.repo = Repository(InvestigationReport, session)
        self.session = session

    async def get_latest_report(self, case_id: str) -> InvestigationReport | None:
        stmt = (select(InvestigationReport).where(InvestigationReport.case_id == case_id)
                .order_by(InvestigationReport.version.desc()).limit(1))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_report(self, case_id: str, **kwargs) -> InvestigationReport:
        return await self.repo.create(case_id=case_id, **kwargs)

    async def list_reports(self, case_id: str) -> list[InvestigationReport]:
        stmt = (select(InvestigationReport).where(InvestigationReport.case_id == case_id)
                .order_by(InvestigationReport.version.desc()))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_report(self, report_id: str) -> InvestigationReport:
        report = await self.repo.get(report_id)
        if not report:
            raise NotFoundError(f"Report {report_id} not found")
        return report

class UploadService:
    ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv", ".jpg", ".jpeg", ".png", ".mp4", ".mov", ".wav", ".mp3", ".docx", ".xlsx"}
    MAX_FILE_SIZE = 50 * 1024 * 1024

    def __init__(self):
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def validate_file(self, filename: str, size: int) -> None:
        ext = Path(filename).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            raise ValueError(f"File type '{ext}' not allowed")
        if size > self.MAX_FILE_SIZE:
            raise ValueError(f"File size exceeds maximum")

    async def save_file(self, case_id: str, filename: str, content: bytes) -> str:
        ext = Path(filename).suffix.lower()
        unique_name = f"{uuid.uuid4()}{ext}"
        case_dir = self.upload_dir / case_id
        case_dir.mkdir(parents=True, exist_ok=True)
        file_path = case_dir / unique_name
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)
        return str(file_path)

    async def delete_file(self, file_path: str) -> None:
        p = Path(file_path)
        if p.exists():
            p.unlink()
