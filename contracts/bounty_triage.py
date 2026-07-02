# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *

import json
import typing
from dataclasses import dataclass


@allow_storage
@dataclass
class TriageRecord:
    bug_report: str
    guidelines: str
    severity: str  # CRITICAL | HIGH | MEDIUM | LOW
    confidence: bigint
    rationale: str


def _normalize_severity(severity: str) -> str:
    s = str(severity or "").strip().upper()
    if "CRITICAL" in s:
        return "CRITICAL"
    if "HIGH" in s:
        return "HIGH"
    if "MEDIUM" in s or "MODERATE" in s:
        return "MEDIUM"
    if "LOW" in s or "MINOR" in s:
        return "LOW"
    return "LOW"


def _normalize_confidence(conf_val: typing.Any) -> int:
    try:
        c = int(conf_val)
    except Exception:
        c = 0
    return max(0, min(100, c))


class Contract(gl.Contract):
    records: TreeMap[str, TriageRecord]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

    @gl.public.write
    def triage_report(self, bug_report: str, guidelines: str) -> None:
        if not bug_report or not bug_report.strip():
            raise gl.vm.UserError("bug_report must not be empty")
        if not guidelines or not guidelines.strip():
            raise gl.vm.UserError("guidelines must not be empty")

        report_clean = bug_report.strip()
        guidelines_clean = guidelines.strip()

        def leader_fn() -> str:
            prompt = f"""You are a technical triage specialist for educational software platforms.
Evaluate the bug report and feedback submission against the institution's triage guidelines.

TRIAGE GUIDELINES:
---
{guidelines_clean}
---

BUG REPORT / FEEDBACK SUBMISSION:
---
{report_clean}
---

Rules for classification:
- Assign "CRITICAL" if the bug blocks core educational flows (e.g. teachers cannot save lesson plans, students cannot submit assignments, major database/security breaches).
- Assign "HIGH" if key features are broken but workarounds exist, or severe layout bugs compromise platform usage.
- Assign "MEDIUM" if features are partially broken, slow, or have mild functional impact without blocking key pedagogical activities.
- Assign "LOW" if the issue has negligible impact on teaching/learning (e.g. minor typos, aesthetic/UI padding misalignment, minor visual details).
- Assign a confidence score from 0 to 100 representing how confident you are in this qualitative assessment.
- Provide a brief rationale (maximum 200 characters) explaining the findings.

Respond ONLY with a valid JSON object matching the following structure:
{{
  "severity": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
  "confidence": <integer 0-100>,
  "rationale": "rationale message string"
}}"""
            res = gl.nondet.exec_prompt(prompt, response_format="json")
            if not isinstance(res, dict):
                res = {}

            severity = _normalize_severity(res.get("severity", "LOW"))
            confidence = _normalize_confidence(res.get("confidence", 0))
            rationale = str(res.get("rationale", "")).strip()[:200]
            if not rationale:
                rationale = "No triage rationale provided."

            return json.dumps({
                "severity": severity,
                "confidence": confidence,
                "rationale": rationale
            }, sort_keys=True)

        def validator_fn(leader_res: typing.Any) -> bool:
            if not isinstance(leader_res, gl.vm.Return):
                return False
            try:
                leader_data = json.loads(leader_res.calldata)
            except Exception:
                return False

            leader_severity = _normalize_severity(leader_data.get("severity"))
            leader_confidence = _normalize_confidence(leader_data.get("confidence"))

            try:
                mine_json = leader_fn()
                mine_data = json.loads(mine_json)
            except Exception:
                return False

            mine_severity = _normalize_severity(mine_data.get("severity"))
            mine_confidence = _normalize_confidence(mine_data.get("confidence"))

            if leader_severity != mine_severity:
                return False

            if abs(leader_confidence - mine_confidence) > 15:
                return False

            return True

        raw_result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        payload = json.loads(raw_result)

        rid = str(self.next_id)
        self.records[rid] = TriageRecord(
            bug_report=report_clean,
            guidelines=guidelines_clean,
            severity=_normalize_severity(payload.get("severity")),
            confidence=bigint(_normalize_confidence(payload.get("confidence"))),
            rationale=str(payload.get("rationale")).strip()[:200]
        )
        self.next_id = self.next_id + bigint(1)

    @gl.public.view
    def get_record(self, record_id: str) -> str:
        if record_id not in self.records:
            raise gl.vm.UserError("Triage record not found")
        
        record = self.records[record_id]
        return json.dumps({
            "id": record_id,
            "bug_report": record.bug_report,
            "guidelines": record.guidelines,
            "severity": record.severity,
            "confidence": int(record.confidence),
            "rationale": record.rationale
        })

    @gl.public.view
    def get_total_records(self) -> int:
        return int(self.next_id)
