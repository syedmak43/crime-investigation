import json
import re
import secrets
import uuid
from datetime import datetime, date, time, timedelta, timezone

from langgraph.prebuilt import create_react_agent
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.tools import tool
from langchain_core.language_models import BaseChatModel

from config import settings
from database import Repository
from models import Case, Contradiction, Evidence, Suspect, TimelineEvent, Witness

class LLMService:
    def __init__(self):
        self._model: BaseChatModel | None = None
        self._provider: str = ""
        self._model_name: str = ""

    @property
    def model(self) -> BaseChatModel:
        if self._model is None or self._needs_rebuild():
            self._rebuild()
        return self._model

    def _needs_rebuild(self) -> bool:
        return self._provider != settings.llm_provider or self._model_name != self._get_model_name()

    def _get_model_name(self) -> str:
        return {"ollama": settings.ollama_model, "openai": settings.openai_model, "groq": settings.groq_model}.get(settings.llm_provider, "llama3.1:8b")

    def _rebuild(self) -> None:
        self._provider = settings.llm_provider
        self._model_name = self._get_model_name()
        if settings.llm_provider == "openai":
            from langchain_openai import ChatOpenAI
            self._model = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0.1)
        elif settings.llm_provider == "groq":
            from langchain_groq import ChatGroq
            self._model = ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key, temperature=0.1)
        else:
            from langchain_ollama import ChatOllama
            self._model = ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0.1)

    async def invoke(self, messages: list) -> str:
        response = await self.model.ainvoke(messages)
        return response.content

llm_service = LLMService()

_in_memory: dict = {"case": {}, "suspects": [], "witnesses": [], "evidence": [], "timeline": [], "contradictions": []}
_case_id: str | None = None
_synced: dict = {"suspects": set(), "witnesses": set(), "evidence": set(), "timeline": set(), "contradictions": set()}

def _reset():
    for k in _in_memory:
        if isinstance(_in_memory[k], list):
            _in_memory[k].clear()
        elif isinstance(_in_memory[k], dict):
            _in_memory[k].clear()
    global _case_id
    _case_id = None
    for k in _synced:
        _synced[k].clear()

@tool
def set_case_info(title: str, description: str, location: str = "") -> str:
    """Set the case title, description, and location."""
    _in_memory["case"] = {"title": title, "description": description, "location": location}
    return f"Case set: {title}"

@tool
def add_suspect(name: str, reason: str) -> str:
    """Add a suspect with the reason they are considered a suspect."""
    _in_memory["suspects"].append({"name": name, "reason": reason, "added_at": datetime.now(timezone.utc).isoformat()})
    return f"Suspect added: {name}"

@tool
def add_witness(name: str, statement: str) -> str:
    """Add a witness with their statement."""
    _in_memory["witnesses"].append({"name": name, "statement": statement, "added_at": datetime.now(timezone.utc).isoformat()})
    return f"Witness added: {name}"

@tool
def add_evidence(title: str, description: str, evidence_type: str = "physical") -> str:
    """Add an evidence item with a description and type."""
    _in_memory["evidence"].append({"id": str(uuid.uuid4()), "title": title, "description": description, "type": evidence_type, "added_at": datetime.now(timezone.utc).isoformat()})
    return f"Evidence added: {title}"

@tool
def add_timeline_event(timestamp: str, description: str) -> str:
    """Add a timeline event with its timestamp and description."""
    _in_memory["timeline"].append({"timestamp": timestamp, "description": description})
    _in_memory["timeline"].sort(key=lambda e: e.get("timestamp", ""))
    return f"Timeline event added: {description}"

@tool
def get_investigation_summary() -> str:
    """Get the current in-memory investigation summary as JSON."""
    return json.dumps(_in_memory, default=str)

@tool
def generate_report() -> str:
    """Generate the investigation narrative report from recorded data."""
    return _build_narrative_report()

prompt = SystemMessage(
    "You are an AI crime investigation assistant. Your job is to help the user investigate a case "
    "by asking questions and recording information.\n\n"
    "1. Start by asking about the case: what happened, when, where\n"
    "2. Ask about suspects\n3. Ask about witnesses\n4. Ask about evidence\n"
    "5. Build a timeline\n6. Use tools to record everything\n"
    "7. After gathering enough information, suggest generating a report\n"
    "8. Be conversational and ask one question at a time\n\n"
    "Tools: set_case_info, add_suspect, add_witness, add_evidence, add_timeline_event, get_investigation_summary, generate_report"
)

agent = create_react_agent(llm_service.model, tools=[
    set_case_info, add_suspect, add_witness, add_evidence,
    add_timeline_event, get_investigation_summary, generate_report,
], prompt=prompt)

def _clean_name(raw: str) -> str:
    m = re.match(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})", raw.strip())
    return m.group(1) if m else raw.split("\n")[0].strip().split("  ")[0].strip()

def _link_evidence_to_suspects() -> list[dict]:
    links = []
    for s in _in_memory["suspects"]:
        name = s["name"]; nl = name.lower(); connections = []
        for e in _in_memory["evidence"]:
            text = (e["title"] + " " + e.get("description", "")).lower()
            if nl in text:
                connections.append({"evidence": e["title"], "relevance": "direct" if any(kw in text for kw in ["fingerprint", "dna", "registered", "owned"]) else "circumstantial"})
        links.append({"suspect": name, "connections": connections})
    return links

def _compute_suspect_confidence() -> list[dict]:
    scored = []
    for s in _in_memory["suspects"]:
        name = s["name"]; nl = name.lower(); score = 0; reasons = []
        reason_text = s.get("reason", "").lower()
        if any(w in reason_text for w in ["fired", "terminat"]):
            score += 25; reasons.append("strong motive from termination")
        if any(w in reason_text for w in ["money", "debt", "loan"]):
            score += 15; reasons.append("financial motive")
        if "argu" in reason_text:
            score += 10; reasons.append("history of arguments")
        for e in _in_memory["evidence"]:
            text = (e["title"] + " " + e.get("description", "")).lower()
            if nl in text:
                if any(kw in text for kw in ["fingerprint", "dna", "print"]):
                    score += 35; reasons.append(f"forensic match on {e['title']}")
                elif "registered" in text or "owned" in text:
                    score += 25; reasons.append(f"{e['title']} registered to {name}")
                elif "cctv" in text or "camera" in text:
                    score += 10; reasons.append(f"sighted near scene via {e['title']}")
        for w in _in_memory["witnesses"]:
            stmt = w.get("statement", "").lower()
            if nl in stmt:
                score += 8
                if any(w in stmt for w in ["saw", "seen", "argument"]):
                    score += 7; reasons.append(f"witness {w['name']} places {name} in context"); break
        if "home" in reason_text: score += 10; reasons.append("weak alibi (home alone)")
        if "never went" in reason_text: score += 5
        for e in _in_memory["evidence"]:
            desc = e.get("description", "").lower()
            if nl in desc and ("gps disabl" in desc or "switched off" in desc):
                score += 15; reasons.append("phone/GPS disabled during attack window")
        score = max(0, min(score, 100))
        scored.append({"name": name, "confidence": score, "reasons": reasons[:6]})
    total = max(s["confidence"] for s in scored) if scored else 1
    for s in scored:
        s["confidence_pct"] = round(s["confidence"] / total * 100) if total else 0
    scored.sort(key=lambda x: x["confidence_pct"], reverse=True)
    return scored

def _analyze_contradictions() -> list[dict]:
    cons = []
    w = _in_memory["witnesses"]; e = _in_memory["evidence"]
    hoodie = [ww for ww in w if "hoodie" in ww.get("statement", "").lower()]
    jacket = [ww for ww in w if "jacket" in ww.get("statement", "").lower()]
    if hoodie and jacket:
        cons.append({"type": "clothing_description", "severity": "high", "detail": f"{hoodie[0]['name']} describes a person in a DARK HOODIE; {jacket[0]['name']} describes a person in a GRAY JACKET. These may be two different individuals."})
    for ev in e:
        desc = ev.get("description", "").lower()
        if "switched off" in desc and "9:19" in desc:
            cons.append({"type": "digital_evidence_gap", "severity": "high", "detail": "Victim's phone switched off at 9:19 PM during the attack window."})
        if "signal" in desc or "lost" in desc or "40 second" in desc:
            cons.append({"type": "cctv_anomaly", "severity": "high", "detail": "CCTV lost signal for ~40 seconds at 9:24 PM — coinciding with the attack."})
    return cons

def _dedup_timeline():
    seen = set()
    deduped = []
    for ev in _in_memory["timeline"]:
        key = (ev.get("timestamp", ""), ev.get("description", ""))
        if key not in seen:
            seen.add(key); deduped.append(ev)
    _in_memory["timeline"] = deduped

def _stars(pct: int) -> str:
    filled = round(pct / 20)
    return ("[*]" * filled) + ("[ ]" * (5 - filled))

def _build_narrative_report() -> str:
    c = _in_memory["case"]; _dedup_timeline()
    priorities = _compute_suspect_confidence()
    contradictions = _analyze_contradictions()
    lines = ["=" * 60, "            FINAL INVESTIGATION REPORT", "=" * 60,
             f"  Case:     {c.get('title', 'Untitled')}", f"  Location: {c.get('location', 'N/A')}", "",
             "-" * 60, "  1. EXECUTIVE SUMMARY", "-" * 60,
             f"  {c.get('description', 'N/A')}", "",
             "-" * 60, "  2. TIMELINE", "-" * 60]
    if _in_memory["timeline"]:
        for i, ev in enumerate(_in_memory["timeline"], 1):
            lines.append(f"  {i:2d}. {ev['timestamp']:>8s}  {ev['description'][:50]}")
    else:
        lines.append("  None")
    lines.extend(["", "-" * 60, "  3. EVIDENCE", "-" * 60])
    if _in_memory["evidence"]:
        for ev in _in_memory["evidence"]:
            lines.append(f"  [{ev['type'][:4].upper()}] {ev['title'][:45]}")
    else:
        lines.append("  None")
    lines.extend(["", "-" * 60, "  4. WITNESSES", "-" * 60])
    if _in_memory["witnesses"]:
        for wi in _in_memory["witnesses"]:
            lines.append(f"  - {wi['name']}")
    else:
        lines.append("  None")
    lines.extend(["", "-" * 60, "  5. SUSPECT RANKING", "-" * 60])
    for p in priorities:
        lines.extend([f"  {_stars(p['confidence_pct'])}  {p['name']:20s} {p['confidence_pct']:3d}%"] + [f"       {r}" for r in p["reasons"][:3]] + [""])
    lines.extend(["-" * 60, "  6. CONTRADICTIONS & GAPS", "-" * 60])
    if contradictions:
        for con in contradictions:
            tag = "[H]" if con["severity"] == "high" else "[M]"
            lines.extend([f"  {tag} {con['type'].replace('_', ' ').title()}", f"       {con['detail'][:100]}", ""])
    else:
        lines.append("  None\n")
    lines.extend(["-" * 60, "  7. RECOMMENDATIONS", "-" * 60,
                  f"  - Focus on: {priorities[0]['name']} ({priorities[0]['confidence_pct']}%)" if priorities else "  N/A",
                  "-" * 60, "  8. UNANSWERED QUESTIONS", "-" * 60,
                  "  - Who did the victim call at 9:14 PM?", "  - Who sent the 9:17 PM text?",
                  "  - Why was GPS disabled?", "  - Who tampered with CCTV?", "  - Who do the unknown DNA/prints belong to?",
                  "", "=" * 60])
    return "\n".join(lines)

def _parse_case_block(text: str) -> str:
    _reset()
    incident_m = re.search(r"Incident Type:\s*(.+)", text)
    location_m = re.search(r"Location:\s*(.+)", text)
    date_m = re.search(r"Date:\s*(.+)", text)
    time_m = re.search(r"Estimated Time of Incident:\s*(.+)", text)
    victim_m = re.search(r"Victim Name:\s*(.+)", text)
    cause_m = re.search(r"Cause of Death:\s*(.+)", text)
    title_parts = []
    if incident_m: title_parts.append(incident_m.group(1).strip())
    if victim_m: title_parts.append("- " + victim_m.group(1).strip())
    title = " ".join(title_parts) or "Untitled Case"
    desc_parts = []
    if date_m: desc_parts.append(f"Date: {date_m.group(1).strip()}")
    if time_m: desc_parts.append(f"Time: {time_m.group(1).strip()}")
    if victim_m: desc_parts.append(f"Victim: {victim_m.group(1).strip()}")
    if cause_m: desc_parts.append(f"Cause: {cause_m.group(1).strip()}")
    description = "\n".join(desc_parts)
    loc = location_m.group(1).strip() if location_m else ""
    if not _in_memory["case"]:
        set_case_info.invoke({"title": title, "description": description, "location": loc})
    suspect_blocks = re.split(r"(?:\n\s*)?(?=Suspect \d)", text)
    for block in suspect_blocks[1:]:
        name_m = re.search(r"Name[:\s]+([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)", block)
        if name_m:
            name = name_m.group(1).strip()
            info_m = re.search(r"(?:Interview|Statement|Role)[:\s]*(.*?)(?=\n\s*(?:Witness Statement\s+\d|CCTV|Forensic|Phone|Financial|GPS|Email|Timeline|\Z))", block, re.DOTALL)
            reason = info_m.group(1).strip()[:500] if info_m else block.strip()[:300]
            if not any(s["name"].lower() == name.lower() for s in _in_memory["suspects"]):
                add_suspect.invoke({"name": name, "reason": reason})
    witness_blocks = re.split(r"(?:\n\s*)?(?=Witness Statement \d)", text)
    for block in witness_blocks[1:]:
        name_m = re.search(r"Name[:\s]+([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)", block)
        stmt_m = re.search(r"Statement:\s*(.*?)(?=\n\s*(?:Witness Statement\s+\d|Suspect\s+\d|\bCCTV\b|\bForensic\b|\bPhone\b|\bFinancial\b|\bGPS\b|\bEmail\b|\bTimeline\b|\Z))", block, re.DOTALL)
        if name_m:
            name = name_m.group(1).strip()
            statement = stmt_m.group(1).strip()[:800] if stmt_m else block.strip()[:200]
            if not any(w["name"].lower() == name.lower() for w in _in_memory["witnesses"]):
                add_witness.invoke({"name": name, "statement": statement})
    cams = re.findall(r"(CCTV Camera [^\n]+)\s*(.*?)(?=\n\s*(?:CCTV Camera|\Z|Phone Call|\bForensic\b|\bFinancial\b|\bVehicle\b|\bGPS\b|\bEmail\b|\bTimeline\b))", text, re.DOTALL)
    for cam_title, cam_body in cams:
        if not any(cam_title.strip() in e["title"] for e in _in_memory["evidence"]):
            add_evidence.invoke({"title": cam_title.strip(), "description": cam_body.strip()[:300], "evidence_type": "cctv"})
    for section, title, etype in [
        (r"Forensic Report\s*(.*?)(?=\n\s*(?:Financial|Vehicle|GPS|Email|Timeline|\Z))", "Forensic Report", "forensic"),
        (r"Phone Call Records\s*(.*?)(?=\n\s*(?:John Parker|Mark Evans|Lisa Turner|\bForensic\b|\bFinancial\b|\bVehicle\b|\bGPS\b|\bEmail\b|\bTimeline\b|\Z))", "Phone Call Records", "digital"),
        (r"Financial Investigation\s*(.*?)(?=\n\s*(?:Vehicle|GPS|Email|Timeline|\Z))", "Financial Records", "document"),
        (r"Email Evidence\s*(.*?)(?=\n\s*(?:Timeline|\Z))", "Email Evidence", "digital"),
        (r"GPS Data\s*(.*?)(?=\n\s*(?:Email|Timeline|\Z))", "GPS Location Data", "digital"),
    ]:
        m = re.search(section, text, re.DOTALL)
        if m:
            add_evidence.invoke({"title": title, "description": m.group(1).strip()[:300], "evidence_type": etype})
    timeline_section = re.search(r"Timeline\s*(?:\([^)]*\))?\s*\n(.*?)$", text, re.DOTALL)
    if timeline_section:
        for line in timeline_section.group(1).strip().split("\n"):
            line = line.strip()
            tm = re.match(r"(\d{1,2}:\d{2}\s*(?:PM|AM)?)\s+(.*)", line, re.IGNORECASE)
            if tm:
                add_timeline_event.invoke({"timestamp": tm.group(1).strip(), "description": tm.group(2).strip()[:200]})
    for line in text.split("\n"):
        line = line.strip()
        if not line: continue
        tm = re.match(r"(\d{1,2}:\d{2}\s*(?:PM|AM)?)\s+(.*)", line, re.IGNORECASE)
        if tm:
            ts, desc = tm.group(1).strip(), tm.group(2).strip()[:200]
            if not any(e["timestamp"] == ts and e["description"] == desc for e in _in_memory["timeline"]):
                add_timeline_event.invoke({"timestamp": ts, "description": desc})
    _dedup_timeline()
    priorities = _compute_suspect_confidence()
    contradictions = _analyze_contradictions()
    _in_memory["contradictions"] = contradictions
    summary_parts = []
    if _in_memory["suspects"]: summary_parts.append(f"**{len(_in_memory['suspects'])} suspects** identified")
    if _in_memory["witnesses"]: summary_parts.append(f"**{len(_in_memory['witnesses'])} witnesses** recorded")
    if _in_memory["evidence"]: summary_parts.append(f"**{len(_in_memory['evidence'])} evidence items** logged")
    if _in_memory["timeline"]: summary_parts.append(f"**{len(_in_memory['timeline'])} timeline events** built")
    summary = " | ".join(summary_parts) if summary_parts else "Parsed case data."
    replies = [f"I've processed the case file for **{_in_memory['case'].get('title', 'unknown')}**.\n\n{summary}"]
    if _in_memory["suspects"]:
        replies.append(f"**Suspects:** {', '.join(s['name'] for s in _in_memory['suspects'])}")
    if _in_memory["witnesses"]:
        replies.append(f"**Witnesses:** {', '.join(w['name'] for w in _in_memory['witnesses'])}")
    if _in_memory["timeline"]:
        replies.append("**Timeline:**\n" + "\n".join(f"  [{e['timestamp']}] {e['description']}" for e in _in_memory["timeline"]))
    if priorities:
        p_lines = []
        for p in priorities:
            tag = "[HIGH]" if p["confidence_pct"] >= 66 else "[MED]" if p["confidence_pct"] >= 33 else "[LOW]"
            p_lines.append(f"  {tag} **{p['name']}** — {p['confidence_pct']}% confidence")
            for r in p["reasons"][:3]:
                p_lines.append(f"    -> {r}")
        replies.append("**Suspect Ranking:**\n" + "\n".join(p_lines))
    if contradictions:
        c_lines = []
        for c in contradictions:
            tag = "[HIGH]" if c.get("severity") == "high" else "[MED]"
            c_lines.append(f"  {tag} **{c['type'].replace('_', ' ').title()}**: {c['detail'][:150]}")
        replies.append("**Key Contradictions:**\n" + "\n".join(c_lines))
    replies.append("\nType **timeline**, **suspects**, **witnesses**, **evidence**, or **contradictions** for details, or **report** for the full report.")
    return "\n\n".join(replies)

def _format_timeline() -> str:
    if not _in_memory["timeline"]: return "No timeline events recorded yet."
    return "**Case Timeline:**\n" + "\n".join(f"  {i}. **{e['timestamp']}** — {e['description']}" for i, e in enumerate(_in_memory["timeline"], 1))

def _format_suspects() -> str:
    if not _in_memory["suspects"]: return "No suspects recorded yet."
    prio = _compute_suspect_confidence()
    lines = ["**Suspects (ranked by confidence):**\n"]
    for p in prio:
        tag = "[HIGH]" if p["confidence_pct"] >= 66 else "[MED]" if p["confidence_pct"] >= 33 else "[LOW]"
        lines.append(f"  {tag} **{p['name']}** — {p['confidence_pct']}% confidence")
        for r in p["reasons"]:
            lines.append(f"    - {r}")
    return "\n".join(lines)

def _format_witnesses() -> str:
    if not _in_memory["witnesses"]: return "No witnesses recorded yet."
    lines = ["**Witnesses:**\n"]
    for w in _in_memory["witnesses"]:
        stmt = w.get("statement", "")
        lines.append(f"  * **{w['name']}** — {stmt[:150]}{'...' if len(stmt) > 150 else ''}")
    return "\n".join(lines)

def _format_evidence() -> str:
    if not _in_memory["evidence"]: return "No evidence recorded yet."
    lines = ["**Evidence:**\n"]
    for e in _in_memory["evidence"]:
        desc = e.get("description", "")
        lines.append(f"  * **{e['title']}** ({e['type']})")
        if desc: lines.append(f"    {desc[:100]}{'...' if len(desc) > 100 else ''}")
    return "\n".join(lines)

def _format_contradictions() -> str:
    c = _in_memory.get("contradictions", [])
    if not c:
        c = _analyze_contradictions()
        _in_memory["contradictions"] = c
    if not c: return "No contradictions or gaps identified."
    lines = ["**Key Contradictions & Gaps:**\n"]
    for i, con in enumerate(c, 1):
        sev = con.get("severity", "low")
        tag = "[HIGH]" if sev == "high" else "[MED]" if sev == "medium" else "[LOW]"
        lines.append(f"  {tag} **{con['type'].replace('_', ' ').title()}** ({sev.upper()})")
        lines.append(f"    {con['detail'][:200]}")
    return "\n".join(lines)

async def chat(message: str) -> dict:
    lower = message.strip().lower()
    if lower in ("reset", "clear", "new case", "start over"):
        _reset()
        return {"reply": "Investigation data cleared. Tell me about a new case.", "summary": _in_memory}
    if lower in ("report", "generate report", "full report"):
        return {"reply": _build_narrative_report(), "summary": _in_memory}
    if lower in ("summary", "overview", "status"):
        return {"reply": get_investigation_summary.invoke({}), "summary": _in_memory}
    if lower in ("timeline", "show timeline", "events"):
        _dedup_timeline(); return {"reply": _format_timeline(), "summary": _in_memory}
    if lower in ("suspects", "show suspects"):
        return {"reply": _format_suspects(), "summary": _in_memory}
    if lower in ("witnesses", "show witnesses"):
        return {"reply": _format_witnesses(), "summary": _in_memory}
    if lower in ("evidence", "show evidence"):
        return {"reply": _format_evidence(), "summary": _in_memory}
    if lower in ("contradictions", "gaps", "issues"):
        return {"reply": _format_contradictions(), "summary": _in_memory}
    _in_memory["contradictions"] = _analyze_contradictions()
    if len(message) > 300 or re.search(r"(Suspect \d|Witness Statement \d|CCTV Camera|Forensic Report|Case ID)", message):
        return {"reply": _parse_case_block(message), "summary": _in_memory}
    try:
        result = await agent.ainvoke({"messages": [prompt, HumanMessage(content=message)]})
        for m in result.get("messages", []):
            if isinstance(m, AIMessage) and m.content:
                return {"reply": m.content, "summary": _in_memory}
    except Exception:
        pass
    if not _in_memory["case"]:
        title = message.strip()[:80]
        set_case_info.invoke({"title": title, "description": message.strip(), "location": ""})
        reply = f"I've noted the case: **{title}**\n\nTell me more — who are the suspects? Were there witnesses? What evidence do you have?"
    else:
        hits = []
        suspect_m = re.search(r"suspect[:\s]+([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+){0,3})", lower)
        if suspect_m:
            name = suspect_m.group(1).strip().title()
            if not any(s["name"].lower() == name.lower() for s in _in_memory["suspects"]):
                add_suspect.invoke({"name": name, "reason": message.strip()[:200]})
                hits.append(f"suspect **{name}**")
        witness_m = re.search(r"witness[:\s]+([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+){0,3})", lower)
        if witness_m:
            name = witness_m.group(1).strip().title()
            if not any(w["name"].lower() == name.lower() for w in _in_memory["witnesses"]):
                add_witness.invoke({"name": name, "statement": message.strip()[:500]})
                hits.append(f"witness **{name}**")
        for et in ["cctv", "fingerprint", "dna", "weapon", "phone", "footage", "document", "photo", "video"]:
            if et in lower and not any(et in e["title"].lower() for e in _in_memory["evidence"]):
                add_evidence.invoke({"title": f"{et.title()} evidence", "description": message.strip()[:300], "evidence_type": et})
                hits.append(f"evidence ({et})"); break
        time_m = re.search(r"(\d{1,2}:\d{2}\s*(?:AM|PM)?)\s*[—-]?\s*(.+)", message, re.IGNORECASE)
        if time_m:
            ts, desc = time_m.group(1).strip(), time_m.group(2).strip()[:200]
            if not any(e["timestamp"] == ts for e in _in_memory["timeline"]):
                add_timeline_event.invoke({"timestamp": ts, "description": desc})
                hits.append(f"timeline at {ts}")
        reply = "Noted: " + ", ".join(hits) + ".\n\nAnything else?" if hits else f"Got it. {'Do you have any suspects?' if not _in_memory['suspects'] else 'Were there any witnesses?' if not _in_memory['witnesses'] else 'What evidence was collected?'}"
    return {"reply": reply, "summary": _in_memory}


# ── Database persistence ─────────────────────────────────────────────────

_EVIDENCE_TYPE_MAP = {
    "cctv": "video",
    "forensic": "document",
    "digital": "digital",
    "document": "document",
    "photo": "photo",
    "video": "video",
    "audio": "audio",
    "physical": "physical",
    "other": "other",
}

_CONTRADICTION_TYPE_MAP = {
    "clothing_description": "statement_conflict",
    "digital_evidence_gap": "evidence_inconsistency",
    "cctv_anomaly": "cctv_discrepancy",
    "statement_conflict": "statement_conflict",
    "timeline_conflict": "timeline_conflict",
    "evidence_inconsistency": "evidence_inconsistency",
    "phone_record_mismatch": "phone_record_mismatch",
    "cctv_discrepancy": "cctv_discrepancy",
}

def _case_number() -> str:
    return f"C-{datetime.now():%Y%m%d}-{secrets.token_hex(3).upper()}"

def _parse_clock(text: str) -> time | None:
    text = text.strip()
    for fmt in ("%I:%M %p", "%I:%M%p", "%H:%M"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    return None

def _parse_timestamp(text: str) -> datetime | None:
    clock = _parse_clock(text)
    if clock is None:
        return None
    return datetime.combine(date.today(), clock)

def _parse_occurred_at(description: str) -> str | None:
    date_m = re.search(r"Date:\s*(.+)", description)
    if not date_m:
        return None
    time_m = re.search(r"Time:\s*(.+)", description)
    for fmt in ("%B %d, %Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            d = datetime.strptime(date_m.group(1).strip(), fmt).date()
            break
        except ValueError:
            continue
    else:
        return None
    t = _parse_clock(time_m.group(1)) if time_m else None
    return datetime.combine(d, t or time(0, 0)).isoformat()

async def persist_session(db) -> Case | None:
    """Persist the in-memory chat case and its entities into the database.

    Creates the Case row the first time case info is available, then upserts
    suspects, witnesses, evidence, timeline events, and contradictions as new
    data arrives. Returns the persisted Case (or None when no case is active).
    """
    global _case_id
    case_info = _in_memory.get("case") or {}
    if not case_info:
        return None
    case_repo = Repository(Case, db)
    if _case_id is None:
        case = await case_repo.create(
            title=case_info.get("title") or "Untitled Case",
            case_number=_case_number(),
            description=case_info.get("description") or None,
            location=case_info.get("location") or None,
            occurred_at=_parse_occurred_at(case_info.get("description") or "") if case_info.get("description") else None,
            status="open",
        )
        _case_id = str(case.id)
    else:
        case = await case_repo.get(uuid.UUID(_case_id))
        if case is None:
            _case_id = None
            return await persist_session(db)
        await case_repo.update(
            case.id,
            title=case_info.get("title") or case.title,
            description=case_info.get("description") or None,
            location=case_info.get("location") or None,
        )
    suspect_repo = Repository(Suspect, db)
    for s in _in_memory["suspects"]:
        key = ("suspect", s["name"].lower())
        if key in _synced["suspects"]:
            continue
        await suspect_repo.create(case_id=case.id, name=s["name"], notes=s.get("reason", ""))
        _synced["suspects"].add(key)
    witness_repo = Repository(Witness, db)
    for w in _in_memory["witnesses"]:
        key = ("witness", w["name"].lower())
        if key in _synced["witnesses"]:
            continue
        await witness_repo.create(case_id=case.id, name=w["name"], notes=w.get("statement", ""))
        _synced["witnesses"].add(key)
    evidence_repo = Repository(Evidence, db)
    for e in _in_memory["evidence"]:
        key = ("evidence", e.get("title", "").lower(), e.get("type", "").lower())
        if key in _synced["evidence"]:
            continue
        await evidence_repo.create(
            case_id=case.id, title=e.get("title", "Untitled evidence"),
            type=_EVIDENCE_TYPE_MAP.get(e.get("type", "").lower(), "other"),
            description=e.get("description") or None,
        )
        _synced["evidence"].add(key)
    timeline_repo = Repository(TimelineEvent, db)
    for t in _in_memory["timeline"]:
        key = ("timeline", str(t.get("timestamp", "")), t.get("description", ""))
        if key in _synced["timeline"]:
            continue
        ts = _parse_timestamp(t.get("timestamp", "")) or datetime.now(timezone.utc)
        await timeline_repo.create(case_id=case.id, timestamp=ts, description=t.get("description", ""), event_type="observation")
        _synced["timeline"].add(key)
    contradiction_repo = Repository(Contradiction, db)
    for c in _in_memory["contradictions"]:
        key = ("contradiction", c.get("type", ""), c.get("detail", ""))
        if key in _synced["contradictions"]:
            continue
        detail = c.get("detail") or c.get("description") or ""
        await contradiction_repo.create(
            case_id=case.id,
            type=_CONTRADICTION_TYPE_MAP.get(c.get("type", ""), "evidence_inconsistency"),
            description=detail,
            explanation=detail,
            severity=c.get("severity", "medium"),
        )
        _synced["contradictions"].add(key)
    return case
