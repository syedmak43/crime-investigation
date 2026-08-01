"""
Seed script to populate the database with a realistic fictional case.
Run: python -m seed_data.seeder
"""
import asyncio
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import settings
from database import async_session_factory, engine
from models import Base, Case, CaseStatus, Suspect, Witness, Evidence, EvidenceType
from models import Statement, PersonType, PhoneRecord, CallType, CctvEvent
from models import TimelineEvent, EventType, Contradiction, ContradictionType, ContradictionSeverity
from models import InvestigationReport, ReportStatus, AgentLog, AgentStatus


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        case_id = uuid.uuid4()
        now = datetime(2024, 8, 15, 14, 0, 0)

        case = Case(
            id=case_id,
            title="The Westbrook Warehouse Incident",
            case_number="C-2024-017",
            description="Arson and theft at Westbrook Industrial Warehouse. Fire reported at 02:30 on August 12, 2024. Security guard发现的 unconscious at scene. High-value electronics inventory stolen. Estimated loss: $2.4M.",
            status=CaseStatus.ACTIVE,
            location="Westbrook Industrial Estate, Unit 7, Manchester",
            occurred_at="2024-08-12T02:30:00",
            created_at=now - timedelta(days=3),
            updated_at=now,
        )
        session.add(case)

        suspects_data = [
            ("Marcus Webb", 42, "Former Employee — Security", "47 Ashcroft Road, Manchester", "07700 900101", "Dismissed 2 weeks before incident. Had keys and knowledge of security protocols."),
            ("Lena Okafor", 34, "Warehouse Manager", "12B Parkview Court, Salford", "07700 900102", "Manager on duty. Access to inventory logs. Phone off during incident hours."),
            ("Darren Fletcher", 29, "Logistics Coordinator", "88 Mill Lane, Stockport", "07700 900103", "Coordinated deliveries. Known gambling debts. Recently inquired about inventory values."),
        ]
        suspects = []
        for name, age, occ, addr, phone, notes in suspects_data:
            s = Suspect(
                id=uuid.uuid4(), case_id=case_id, name=name, age=age,
                occupation=occ, address=addr, phone=phone, notes=notes,
                created_at=now - timedelta(days=3), updated_at=now - timedelta(days=3),
            )
            suspects.append(s)
            session.add(s)

        witnesses_data = [
            ("Gerald McAllister", 58, "Night Security Guard", "Security personnel — found unconscious"),
            ("Priya Sharma", 31, "Nearby Resident", "Lives 200m from warehouse — heard noise at 2:15 AM"),
            ("Tommy Chen", 45, "Gas Station Attendant", "Works 24hr station 500m away — saw vehicle"),
            ("Sarah Goldberg", 39, "Delivery Driver", "Arrived for pickup at 6:30 AM — noticed door ajar"),
            ("James Okonkwo", 52, "Business Owner (adjacent unit)", "Saw/heard activity from unit 6"),
        ]
        witnesses = []
        for name, age, occ, rel in witnesses_data:
            w = Witness(
                id=uuid.uuid4(), case_id=case_id, name=name, age=age,
                occupation=occ, relationship_to_case=rel,
                created_at=now - timedelta(days=3), updated_at=now - timedelta(days=3),
            )
            witnesses.append(w)
            session.add(w)

        evidence_items = [
            (EvidenceType.PHYSICAL, "Burned Security Log Book", "Partially burned logbook found near guard station. Last entry 01:45.", None),
            (EvidenceType.PHYSICAL, "Forced Entry Tool", "Crowbar with paint traces found at rear loading bay.", None),
            (EvidenceType.DIGITAL, "Access Card Log", "Electronic log showing Marcus Webb's card used at 01:50.", "Export from access control system"),
            (EvidenceType.PHOTO, "Scene Photos — Exterior", "28 photographs of exterior breach points, vehicle tracks.", "DSI Forensics"),
            (EvidenceType.PHOTO, "Scene Photos — Interior", "35 photographs of fire damage, inventory bay, guard location.", "DSI Forensics"),
            (EvidenceType.PHYSICAL, "Fabric Sample", "Dark-colored fabric snagged on broken lock at rear door.", None),
            (EvidenceType.DOCUMENT, "Inventory Manifest", "Manifest of missing electronics — 124 units total.", "Westbrook Logistics"),
            (EvidenceType.DIGITAL, "Phone Tower Dump", "Cell tower records for Westbrook area 00:00-04:00 on Aug 12.", "Network provider disclosure"),
            (EvidenceType.DIGITAL, "Okafor's Phone Records", "Detailed call log for Lena Okafor's number.", "Network provider disclosure"),
            (EvidenceType.VIDEO, "CCTV — Front Gate", "Footage from front gate camera 22:00-04:00.", None),
            (EvidenceType.VIDEO, "CCTV — Rear Loading Bay", "Rear bay camera — partially obscured by smoke later.", None),
            (EvidenceType.PHYSICAL, "Accelerant Sample", "Residue sample from floor near electrical room. Positive for accelerant.", "Forensics Lab Report #FR-2024-891"),
            (EvidenceType.DOCUMENT, "Fletcher's Bank Statements", "Showing £14,200 deposit on Aug 13 — source unknown.", "Financial disclosure warrant"),
            (EvidenceType.DIGITAL, "Webb's Social Media", "Posts from past week suggesting financial stress and anger toward employer.", "Social media analysis"),
        ]
        evidence_objs = []
        for etype, title, desc, source in evidence_items:
            ev = Evidence(
                id=uuid.uuid4(), case_id=case_id, type=etype, title=title,
                description=desc, source=source,
                collected_at=now - timedelta(days=2),
                created_at=now - timedelta(days=2), updated_at=now - timedelta(days=2),
            )
            evidence_objs.append(ev)
            session.add(ev)

        statements_data = [
            (witnesses[0], "I was doing my usual 2 AM patrol. Heard a noise near the rear bay. Next thing I know, I woke up on the floor at about 3:30. Head hurt. Smelled smoke. I didn't see who hit me.", PersonType.WITNESS, now - timedelta(days=2)),
            (witnesses[1], "I couldn't sleep — too hot. Heard what sounded like a metal door being forced around 2:15 AM. Then a vehicle engine, loud, like a van. Didn't think much of it until I saw the fire trucks later.", PersonType.WITNESS, now - timedelta(days=2)),
            (witnesses[2], "A dark-colored van, maybe a Ford Transit, came through around 2:20-2:25 AM. Driver was alone, male, wearing dark clothes. Paid for fuel with cash. Couldn't see face clearly — cap and low light.", PersonType.WITNESS, now - timedelta(days=2)),
            (witnesses[3], "I arrived for my regular 6:30 pickup. Front roll-up door was slightly open — maybe a foot. Called the office. No answer. Then I noticed the side door was damaged. Called 999.", PersonType.WITNESS, now - timedelta(days=1)),
            (witnesses[4], "I was working late in my unit. Around 2:00-2:10 I heard voices — two men, sounded like they were arguing near the fence between units 6 and 7. Didn't see them.", PersonType.WITNESS, now - timedelta(days=2)),
        ]
        for w, content, ptype, dg in statements_data:
            st = Statement(
                id=uuid.uuid4(), case_id=case_id, witness_id=w.id,
                person_name=w.name, person_type=ptype,
                content=content, date_given=dg,
                context=f"Formal statement taken at {dg.strftime('%H:%M')}",
                created_at=dg, updated_at=dg,
            )
            session.add(st)

        phone_data = [
            ("07700 900102", "07700 900103", now - timedelta(days=5), 185, CallType.OUTGOING, "Tower B4"),
            ("07700 900103", "07700 900102", now - timedelta(days=5), 312, CallType.INCOMING, "Tower B4"),
            ("07700 900102", "07700 900555", now - timedelta(days=4), 45, CallType.OUTGOING, "Tower C2"),
            ("07700 900102", None, now.replace(hour=1, minute=55) - timedelta(days=3), 0, CallType.MISSED, None),
            ("07700 900102", "07700 900555", now.replace(hour=2, minute=10) - timedelta(days=3), 68, CallType.OUTGOING, "Tower A1"),
            ("07700 900101", "07700 900102", now.replace(hour=2, minute=0) - timedelta(days=3), 30, CallType.OUTGOING, "Tower A1"),
            ("07700 900101", None, now.replace(hour=2, minute=5) - timedelta(days=3), 0, CallType.MISSED, None),
            ("07700 900101", "07700 900555", now.replace(hour=2, minute=15) - timedelta(days=3), 42, CallType.OUTGOING, "Tower A1"),
            ("07700 900103", None, now.replace(hour=2, minute=0) - timedelta(days=3), 0, CallType.MISSED, "Tower D3"),
            ("07700 900103", "07700 900102", now.replace(hour=2, minute=45) - timedelta(days=3), 120, CallType.OUTGOING, "Tower D3"),
        ]
        for caller, receiver, ctime, dur, ctype, tower in phone_data:
            pr = PhoneRecord(
                id=uuid.uuid4(), case_id=case_id,
                caller_number=caller,
                receiver_number=receiver or "UNKNOWN",
                call_time=ctime, duration_seconds=dur,
                call_type=ctype, tower_location=tower,
                created_at=ctime, updated_at=ctime,
            )
            session.add(pr)

        cctv_data = [
            ("CAM-01", "Front Gate", now.replace(hour=1, minute=30) - timedelta(days=3), "Marcus Webb's vehicle enters compound"),
            ("CAM-01", "Front Gate", now.replace(hour=1, minute=55) - timedelta(days=3), "Lena Okafor's vehicle enters compound"),
            ("CAM-01", "Front Gate", now.replace(hour=2, minute=35) - timedelta(days=3), "Dark van exits compound — speed estimated 40mph"),
            ("CAM-01", "Front Gate", now.replace(hour=2, minute=50) - timedelta(days=3), "Lena Okafor's vehicle exits — normal speed"),
            ("CAM-01", "Front Gate", now.replace(hour=3, minute=10) - timedelta(days=3), "Marcus Webb's vehicle exits — erratic driving"),
            ("CAM-02", "Rear Loading Bay", now.replace(hour=2, minute=0) - timedelta(days=3), "Figure approaches rear door. Dark clothing. Hood up"),
            ("CAM-02", "Rear Loading Bay", now.replace(hour=2, minute=5) - timedelta(days=3), "Second figure joins. Brief interaction. Rear door opens from inside"),
            ("CAM-02", "Rear Loading Bay", now.replace(hour=2, minute=10) - timedelta(days=3), "Van reverses into bay. Figures load boxes"),
            ("CAM-02", "Rear Loading Bay", now.replace(hour=2, minute=25) - timedelta(days=3), "Van departs. Figures on foot follow"),
            ("CAM-02", "Rear Loading Bay", now.replace(hour=2, minute=30) - timedelta(days=3), "Smoke visible from interior camera view"),
        ]
        for cam, loc, ts, desc in cctv_data:
            ce = CctvEvent(
                id=uuid.uuid4(), case_id=case_id,
                camera_id=cam, location=loc, timestamp=ts,
                description=desc,
                created_at=ts, updated_at=ts,
            )
            session.add(ce)

        timeline_events = [
            (now.replace(hour=1, minute=30) - timedelta(days=3), EventType.CCTV, "Marcus Webb's vehicle enters compound via front gate"),
            (now.replace(hour=1, minute=45) - timedelta(days=3), EventType.EVIDENCE, "Last entry in security log — 'All quiet, doing rounds'"),
            (now.replace(hour=1, minute=55) - timedelta(days=3), EventType.CCTV, "Lena Okafor's vehicle enters compound"),
            (now.replace(hour=2, minute=0) - timedelta(days=3), EventType.PHONE_CALL, "Marcus Webb calls Lena Okafor (30s)"),
            (now.replace(hour=2, minute=0) - timedelta(days=3), EventType.CCTV, "Figure approaches rear door in dark clothing"),
            (now.replace(hour=2, minute=5) - timedelta(days=3), EventType.CCTV, "Second figure joins. Rear door opens from inside"),
            (now.replace(hour=2, minute=10) - timedelta(days=3), EventType.PHONE_CALL, "Lena Okafor calls unknown number '07700 900555' (68s)"),
            (now.replace(hour=2, minute=10) - timedelta(days=3), EventType.CCTV, "Van reverses into rear bay. Loading begins"),
            (now.replace(hour=2, minute=15) - timedelta(days=3), EventType.STATEMENT, "Nearby resident hears metal door forced"),
            (now.replace(hour=2, minute=15) - timedelta(days=3), EventType.PHONE_CALL, "Marcus Webb calls unknown number '07700 900555' (42s)"),
            (now.replace(hour=2, minute=25) - timedelta(days=3), EventType.CCTV, "Van departs rear bay. Figures leave on foot"),
            (now.replace(hour=2, minute=30) - timedelta(days=3), EventType.CCTV, "Smoke visible from interior"),
            (now.replace(hour=2, minute=35) - timedelta(days=3), EventType.CCTV, "Dark van exits front gate at speed"),
            (now.replace(hour=2, minute=45) - timedelta(days=3), EventType.PHONE_CALL, "Darren Fletcher calls Lena Okafor (120s)"),
            (now.replace(hour=2, minute=50) - timedelta(days=3), EventType.CCTV, "Lena Okafor's vehicle exits via front gate"),
            (now.replace(hour=3, minute=10) - timedelta(days=3), EventType.CCTV, "Marcus Webb's vehicle exits — erratic driving"),
            (now.replace(hour=3, minute=30) - timedelta(days=3), EventType.EVIDENCE, "Fire alarm triggers. Fire service dispatched"),
            (now.replace(hour=3, minute=45) - timedelta(days=3), EventType.OBSERVATION, "Security guard McAllister found unconscious by fire crew"),
            (now.replace(hour=6, minute=30) - timedelta(days=3), EventType.STATEMENT, "Delivery driver Goldberg finds door ajar, calls police"),
        ]
        for ts, etype, desc in timeline_events:
            te = TimelineEvent(
                id=uuid.uuid4(), case_id=case_id,
                timestamp=ts, event_type=etype, description=desc,
                created_at=ts, updated_at=ts,
            )
            session.add(te)

        contradictions = [
            Contradiction(
                id=uuid.uuid4(), case_id=case_id,
                type=ContradictionType.STATEMENT_CONFLICT,
                description="McAllister claims he was on patrol at 2 AM at rear bay, but access log shows no door entry after 01:50",
                item_a_id=str(witnesses[0].id), item_a_type="witness",
                item_a_summary="I was doing my usual 2 AM patrol. Heard noise at rear bay.",
                item_b_id=None, item_b_type="evidence",
                item_b_summary="Access card log shows last entry at 01:50 — Webb's card.",
                explanation="McAllister may have been compromised before 2 AM, or his memory is affected by the head trauma. The access log contradicts his timeline.",
                severity=ContradictionSeverity.HIGH,
                created_at=now, updated_at=now,
            ),
            Contradiction(
                id=uuid.uuid4(), case_id=case_id,
                type=ContradictionType.TIMELINE_CONFLICT,
                description="Okafor claims her phone was off, but records show calls at 02:10 and 02:45",
                item_a_id=None, item_a_type="claim",
                item_a_summary="Lena Okafor stated she was asleep and her phone was switched off.",
                item_b_id=None, item_b_type="phone_record",
                item_b_summary="Phone records show outgoing call at 02:10 (68s) and incoming at 02:45 (120s).",
                explanation="Phone records directly contradict Okafor's claim that her phone was off during the incident window.",
                severity=ContradictionSeverity.HIGH,
                created_at=now, updated_at=now,
            ),
            Contradiction(
                id=uuid.uuid4(), case_id=case_id,
                type=ContradictionType.CCTV_DISCREPANCY,
                description="CCTV shows two figures at rear bay, but Fletcher claims he was home alone",
                item_a_id="CAM-02", item_a_type="cctv",
                item_a_summary="Two figures visible at rear bay at 02:05. One opens door from inside.",
                item_b_id=str(suspects[2].id), item_b_type="suspect",
                item_b_summary="Darren Fletcher claims he was home alone, asleep.",
                explanation="CCTV evidence shows an accomplice inside the warehouse before forced entry. Fletcher's alibi does not explain this.",
                severity=ContradictionSeverity.MEDIUM,
                created_at=now, updated_at=now,
            ),
        ]
        for c in contradictions:
            session.add(c)

        report = InvestigationReport(
            id=uuid.uuid4(), case_id=case_id, version=1, status=ReportStatus.FINAL,
            executive_summary=(
                "Arson and theft at Westbrook Industrial Warehouse on August 12, 2024. "
                "Marcus Webb, a former security employee dismissed two weeks prior, is the primary suspect — "
                "his access card was used at 01:50, CCTV places him at the scene, and his phone was active "
                "throughout the incident window. Lena Okafor (warehouse manager) is a secondary person of "
                "interest whose phone records contradict her claim that her phone was off. "
                "Estimated loss: $2.4M in high-value electronics."
            ),
            confidence_score=0.78,
            content={
                "key_findings": [
                    "Webb's access card logged at 01:50 — inside the incident window.",
                    "CCTV shows two figures at the rear bay at 02:05; door opened from inside.",
                    "Accelerant residue found near the electrical room — fire was deliberate.",
                    "Okafor's phone records contradict her 'phone off' alibi.",
                ],
                "suspect_ranking": ["Marcus Webb", "Lena Okafor", "Darren Fletcher"],
            },
            generated_by="AI Investigation Agent",
            created_at=now, updated_at=now,
        )
        session.add(report)

        agent_logs = [
            ("Investigator", AgentStatus.COMPLETED, 4820, ["list_evidence", "analyze_statements", "cross_reference_cctv"], {"suspects_ranked": 3, "contradictions_found": 3}),
            ("Timeline Analyst", AgentStatus.COMPLETED, 2350, ["build_timeline"], {"events_linked": 18}),
            ("Contradiction Detector", AgentStatus.COMPLETED, 3100, ["compare_statements", "verify_phone_records"], {"conflicts": ["McAllister patrol claim", "Okafor phone alibi"]}),
        ]
        for i, (agent, status, duration, tools, output) in enumerate(agent_logs):
            log = AgentLog(
                id=uuid.uuid4(), case_id=case_id,
                run_id=uuid.uuid4(), agent_name=agent, status=status,
                duration_ms=duration, tools_called=tools, output=output,
                created_at=now - timedelta(days=2) + timedelta(hours=i),
                updated_at=now - timedelta(days=2) + timedelta(hours=i),
            )
            session.add(log)

        await session.commit()
        print(f"Seeded case {case_id} — 'The Westbrook Warehouse Incident'")
        print(f"  Suspects: {len(suspects)}")
        print(f"  Witnesses: {len(witnesses)}")
        print(f"  Evidence items: {len(evidence_objs)}")
        print(f"  Phone records: {len(phone_data)}")
        print(f"  CCTV events: {len(cctv_data)}")
        print(f"  Timeline events: {len(timeline_events)}")
        print(f"  Contradictions: {len(contradictions)}")
        print(f"  Report: 1 (final)")
        print(f"  Agent logs: {len(agent_logs)}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
