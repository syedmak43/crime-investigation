import uuid
import enum
import json
from datetime import datetime
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, ForeignKey, Enum as SAEnum, TypeDecorator, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB as PG_JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class CompatUUID(TypeDecorator):
    impl = String(36)
    cache_ok = True
    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))
    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return str(value)
    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return uuid.UUID(value) if isinstance(value, str) else value

class CompatJSON(TypeDecorator):
    impl = String
    cache_ok = True
    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_JSONB())
        return dialect.type_descriptor(String)
    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return json.dumps(value)
    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return json.loads(value) if isinstance(value, str) else value

class Base(DeclarativeBase):
    pass

class BaseModelMixin:
    id: Mapped[uuid.UUID] = mapped_column(CompatUUID, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

class CaseStatus(str, enum.Enum):
    OPEN = "open"; ACTIVE = "active"; CLOSED = "closed"; ARCHIVED = "archived"

class Case(Base, BaseModelMixin):
    __tablename__ = "cases"
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    case_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[CaseStatus] = mapped_column(SAEnum(CaseStatus, name="case_status"), default=CaseStatus.OPEN, nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=True)
    occurred_at: Mapped[str] = mapped_column(String(50), nullable=True)
    suspects = relationship("Suspect", back_populates="case", cascade="all, delete-orphan")
    witnesses = relationship("Witness", back_populates="case", cascade="all, delete-orphan")
    evidence = relationship("Evidence", back_populates="case", cascade="all, delete-orphan")
    statements = relationship("Statement", back_populates="case", cascade="all, delete-orphan")
    phone_records = relationship("PhoneRecord", back_populates="case", cascade="all, delete-orphan")
    cctv_events = relationship("CctvEvent", back_populates="case", cascade="all, delete-orphan")
    timeline_events = relationship("TimelineEvent", back_populates="case", cascade="all, delete-orphan")
    contradictions = relationship("Contradiction", back_populates="case", cascade="all, delete-orphan")
    reports = relationship("InvestigationReport", back_populates="case", cascade="all, delete-orphan")
    agent_logs = relationship("AgentLog", back_populates="case", cascade="all, delete-orphan")
    uploads = relationship("Upload", back_populates="case", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="case", cascade="all, delete-orphan")

class EvidenceType(str, enum.Enum):
    PHYSICAL = "physical"; DOCUMENT = "document"; PHOTO = "photo"; VIDEO = "video"; AUDIO = "audio"; DIGITAL = "digital"; OTHER = "other"

class Evidence(Base, BaseModelMixin):
    __tablename__ = "evidence"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[EvidenceType] = mapped_column(SAEnum(EvidenceType, name="evidence_type"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    file_path: Mapped[str] = mapped_column(String(512), nullable=True)
    source: Mapped[str] = mapped_column(String(255), nullable=True)
    collected_by: Mapped[str] = mapped_column(String(255), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    chain_of_custody: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="collected")
    case = relationship("Case", back_populates="evidence")
    upload = relationship("Upload", back_populates="evidence", uselist=False)

class Suspect(Base, BaseModelMixin):
    __tablename__ = "suspects"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    age: Mapped[int] = mapped_column(Integer, nullable=True)
    occupation: Mapped[str] = mapped_column(String(255), nullable=True)
    address: Mapped[str] = mapped_column(Text, nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=True)
    relationship_to_case: Mapped[str] = mapped_column(String(255), nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    case = relationship("Case", back_populates="suspects")

class Witness(Base, BaseModelMixin):
    __tablename__ = "witnesses"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    age: Mapped[int] = mapped_column(Integer, nullable=True)
    occupation: Mapped[str] = mapped_column(String(255), nullable=True)
    relationship_to_case: Mapped[str] = mapped_column(String(255), nullable=True)
    credibility_score: Mapped[float] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    case = relationship("Case", back_populates="witnesses")
    statements = relationship("Statement", back_populates="witness", cascade="all, delete-orphan")

class EventType(str, enum.Enum):
    STATEMENT = "statement"; PHONE_CALL = "phone_call"; CCTV = "cctv"; EVIDENCE = "evidence"; OBSERVATION = "observation"; OTHER = "other"

class TimelineEvent(Base, BaseModelMixin):
    __tablename__ = "timeline_events"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    event_type: Mapped[EventType] = mapped_column(SAEnum(EventType, name="event_type"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_evidence_id: Mapped[uuid.UUID | None] = mapped_column(CompatUUID, nullable=True)
    source_type: Mapped[str] = mapped_column(String(50), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    case = relationship("Case", back_populates="timeline_events")

class ContradictionSeverity(str, enum.Enum):
    LOW = "low"; MEDIUM = "medium"; HIGH = "high"; CRITICAL = "critical"

class ContradictionType(str, enum.Enum):
    STATEMENT_CONFLICT = "statement_conflict"; TIMELINE_CONFLICT = "timeline_conflict"; EVIDENCE_INCONSISTENCY = "evidence_inconsistency"; PHONE_RECORD_MISMATCH = "phone_record_mismatch"; CCTV_DISCREPANCY = "cctv_discrepancy"

class Contradiction(Base, BaseModelMixin):
    __tablename__ = "contradictions"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[ContradictionType] = mapped_column(SAEnum(ContradictionType, name="contradiction_type"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    item_a_id: Mapped[str] = mapped_column(String(255), nullable=True)
    item_a_type: Mapped[str] = mapped_column(String(50), nullable=True)
    item_a_summary: Mapped[str] = mapped_column(Text, nullable=True)
    item_b_id: Mapped[str] = mapped_column(String(255), nullable=True)
    item_b_type: Mapped[str] = mapped_column(String(50), nullable=True)
    item_b_summary: Mapped[str] = mapped_column(Text, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[ContradictionSeverity] = mapped_column(SAEnum(ContradictionSeverity, name="contradiction_severity"), default=ContradictionSeverity.MEDIUM)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    case = relationship("Case", back_populates="contradictions")

class AgentStatus(str, enum.Enum):
    PENDING = "pending"; RUNNING = "running"; COMPLETED = "completed"; FAILED = "failed"

class AgentLog(Base, BaseModelMixin):
    __tablename__ = "agent_logs"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    run_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, nullable=False, index=True)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    input: Mapped[dict] = mapped_column(CompatJSON, nullable=True)
    output: Mapped[dict] = mapped_column(CompatJSON, nullable=True)
    tools_called: Mapped[list] = mapped_column(CompatJSON, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    status: Mapped[AgentStatus] = mapped_column(SAEnum(AgentStatus, name="agent_status"), default=AgentStatus.PENDING)
    error: Mapped[str] = mapped_column(Text, nullable=True)
    case = relationship("Case", back_populates="agent_logs")

class CctvEvent(Base, BaseModelMixin):
    __tablename__ = "cctv_events"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    camera_id: Mapped[str] = mapped_column(String(100), nullable=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    person_identified: Mapped[str] = mapped_column(String(255), nullable=True)
    vehicle_plate: Mapped[str] = mapped_column(String(50), nullable=True)
    file_path: Mapped[str] = mapped_column(String(512), nullable=True)
    case = relationship("Case", back_populates="cctv_events")

class MessageRole(str, enum.Enum):
    USER = "user"; AGENT = "agent"; SYSTEM = "system"; TOOL = "tool"

class Message(Base, BaseModelMixin):
    __tablename__ = "messages"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[MessageRole] = mapped_column(SAEnum(MessageRole, name="message_role"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=True)
    msg_metadata: Mapped[dict] = mapped_column("metadata", CompatJSON, nullable=True)
    case = relationship("Case", back_populates="messages")

class CallType(str, enum.Enum):
    INCOMING = "incoming"; OUTGOING = "outgoing"; MISSED = "missed"; SMS = "sms"

class PhoneRecord(Base, BaseModelMixin):
    __tablename__ = "phone_records"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    caller_number: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    receiver_number: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    call_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=True)
    call_type: Mapped[CallType] = mapped_column(SAEnum(CallType, name="call_type"), nullable=False)
    tower_location: Mapped[str] = mapped_column(String(255), nullable=True)
    case = relationship("Case", back_populates="phone_records")

class ReportStatus(str, enum.Enum):
    DRAFT = "draft"; FINAL = "final"; ARCHIVED = "archived"

class InvestigationReport(Base, BaseModelMixin):
    __tablename__ = "investigation_reports"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(default=1)
    status: Mapped[ReportStatus] = mapped_column(SAEnum(ReportStatus, name="report_status"), default=ReportStatus.DRAFT)
    content: Mapped[dict] = mapped_column(CompatJSON, nullable=True)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)
    generated_by: Mapped[str] = mapped_column(String(255), nullable=True)
    case = relationship("Case", back_populates="reports")

class PersonType(str, enum.Enum):
    SUSPECT = "suspect"; WITNESS = "witness"; VICTIM = "victim"

class Statement(Base, BaseModelMixin):
    __tablename__ = "statements"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    witness_id: Mapped[uuid.UUID | None] = mapped_column(CompatUUID, ForeignKey("witnesses.id", ondelete="SET NULL"), nullable=True, index=True)
    person_name: Mapped[str] = mapped_column(String(255), nullable=False)
    person_type: Mapped[PersonType] = mapped_column(SAEnum(PersonType, name="person_type"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    date_given: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    context: Mapped[str] = mapped_column(Text, nullable=True)
    credibility_score: Mapped[float] = mapped_column(Float, nullable=True)
    case = relationship("Case", back_populates="statements")
    witness = relationship("Witness", back_populates="statements")

class UploadStatus(str, enum.Enum):
    PENDING = "pending"; PROCESSING = "processing"; COMPLETED = "completed"; FAILED = "failed"

class Upload(Base, BaseModelMixin):
    __tablename__ = "uploads"
    case_id: Mapped[uuid.UUID] = mapped_column(CompatUUID, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    evidence_id: Mapped[uuid.UUID | None] = mapped_column(CompatUUID, ForeignKey("evidence.id", ondelete="SET NULL"), nullable=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=True)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=True)
    status: Mapped[UploadStatus] = mapped_column(SAEnum(UploadStatus, name="upload_status"), default=UploadStatus.PENDING)
    case = relationship("Case", back_populates="uploads")
    evidence = relationship("Evidence", back_populates="upload")
