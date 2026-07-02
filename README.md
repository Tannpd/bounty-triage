# Subjective EdTech Bounty Triage

A decentralized IT administration compliance primitive built on GenLayer (v0.2.16).

As institutions deploy comprehensive AI tools and digital learning platforms, they receive numerous bug reports and feedback submissions from teachers and students written in unstructured natural language. This primitive automates the IT triage process. It takes a user's `bug_report` and the institution's `guidelines`. Using a decentralized LLM jury acting as technical support evaluators, it analyzes the severity of the issue, outputting a consensus-backed verdict: `CRITICAL`, `HIGH`, `MEDIUM`, or `LOW`.

---

## 🌟 Reusable Triage Primitive (Beyond a "One-Off Demo")

This contract serves as a decentralized technical classification engine that can be integrated across multiple administrative flows:
1.  **EdTech Bug Bounty Programs:** Automatically allocate bounty payouts or token rewards based on the consensus-backed severity level.
2.  **Decentralized IT Support Desks:** Route user tickets automatically to different developer groups based on severity.
3.  **Service Level Agreement (SLA) Audits:** Log severe bugs on-chain as a permanent, tamper-proof record of system downtime and compliance.

---

## 🏗️ Storage & State Design

The contract maintains state using GenLayer's persistent storage:
*   **`TriageRecord` (Struct):** An `@allow_storage @dataclass` holding the bug report, the triage guidelines, the severity verdict (`CRITICAL`, `HIGH`, `MEDIUM`, or `LOW`), the validator confidence score (`bigint`), and the qualitative rationale.
*   **`records` (TreeMap):** A persistent lookup table mapped from `str(record_id)` to `TriageRecord`.
*   **`next_id` (bigint):** An auto-incrementing ID tracking the total number of issues triaged.

---

## 🤝 Custom Validator Consensus Logic

Classifying technical severity of descriptive text requires subjective interpretation of guidelines. To reach consensus stable against individual model biases, the contract uses a **Custom Validator** via `gl.vm.run_nondet_unsafe(leader_fn, validator_fn)`:

```mermaid
graph TD
    A[User calls triage_report] --> B[Leader Node executes leader_fn]
    B --> C[Leader LLM evaluates bug report against guidelines]
    C --> D[Leader normalizes verdict, confidence, and rationale]
    D --> E[Leader returns normalized JSON string]
    E --> F[Validator Node receives Leader's result]
    F --> G[Validator Node runs validator_fn]
    G --> H[Validator runs its own leader_fn locally]
    H --> I{Do severity verdicts match & confidence scores differ by <= 15?}
    I -- Yes --> J[Validator votes APPROVED]
    I -- No --> K[Validator votes REJECTED]
    J --> L[Consensus reached: state updated with Leader's payload]
```

### Consensus Rules:
1.  **Normalization:** The LLM's winner verdict is normalized into either `"CRITICAL"`, `"HIGH"`, `"MEDIUM"`, or `"LOW"`. The confidence score is coerced to a `0..100` integer.
2.  **Verdict Category Equality:** The validator checks if its independent run yields the **exact same verdict** (e.g., both agree that the severity is `CRITICAL`).
3.  **Confidence Score Banding:** The validator checks if its confidence score is within an **absolute difference of 15 points** of the leader's score (`abs(leader_confidence - mine_confidence) <= 15`).
4.  **Rationale Exemption:** The validator **ignores** differences in the qualitative `rationale` string, preventing consensus failure due to harmless synonym variations in the generated explanation text.

---

## 🧪 Edge Case Testing Guidelines

You can test the contract using GenLayer Studio or CLI using the following scenarios:

*   **Guidelines:** "Lỗi khiến giáo viên không thể thao tác soạn bài hoặc học sinh không thể nộp bài là CRITICAL. Lỗi hiển thị sai định dạng nhưng vẫn đọc được là LOW."

### 1. Workflow Blocker (CRITICAL Path)
*   **Bug Report:** "Sáng nay khi tôi lưu kịch bản môn Lịch sử trên hệ thống AI thì màn hình trắng xóa, tải lại trang thì mất sạch toàn bộ dữ liệu bài án."
*   **Expected Result:** Verdict: `CRITICAL`, Confidence: `~90-100`, Rationale pointing out that the bug blocks the core lesson-saving flow and causes data loss.

### 2. Aesthetic Issue (LOW Path)
*   **Bug Report:** "Trong phần hình ảnh 3D minh họa, nút 'Phóng to' bị lệch màu so với giao diện chung, nhìn hơi chói mắt nhưng bấm vào vẫn hoạt động bình thường."
*   **Expected Result:** Verdict: `LOW`, Confidence: `~90-100`, Rationale confirming that the issue is purely aesthetic and has negligible functional impact.

### 3. Edge Case: Empty Fields
*   **Inputs:** `bug_report = ""` or `guidelines = ""`
*   **Expected Result:** The contract throws a `UserError` immediately.

---

## 🌐 Deployment & Test Evidence

*   **Contract Address:** `0x1b4bc094dbAaC4dC520E2f7dD25ADddF3Ff6A610`
*   **Network:** `studionet`

### Worked Example (Illustrative Example)

#### Example Call:
```python
contract.triage_report(
    bug_report="Sáng nay khi tôi lưu kịch bản môn Lịch sử trên hệ thống AI thì màn hình trắng xóa, tải lại trang thì mất sạch toàn bộ dữ liệu bài án.",
    guidelines="Lỗi khiến giáo viên không thể thao tác soạn bài hoặc học sinh không thể nộp bài là CRITICAL. Lỗi hiển thị sai định dạng nhưng vẫn đọc được là LOW."
)
```

#### Expected Output (JSON from `get_record` view):
```json
{
  "id": "0",
  "bug_report": "Sáng nay khi tôi lưu kịch bản môn Lịch sử trên hệ thống AI thì màn hình trắng xóa, tải lại trang thì mất sạch toàn bộ dữ liệu bài án.",
  "guidelines": "Lỗi khiến giáo viên không thể thao tác soạn bài hoặc học sinh không thể nộp bài là CRITICAL. Lỗi hiển thị sai định dạng nhưng vẫn đọc được là LOW.",
  "severity": "CRITICAL",
  "confidence": 98,
  "rationale": "The bug report states that saving lesson plans results in a white screen and total data loss, blocking the core educational flow."
}
```
*Note: The rationale field is illustrative of the natural language response, while the verdict and confidence band represent the verified consensus values.*
