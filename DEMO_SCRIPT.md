# 5-Minute Demo Script: Voice-First Citizen Service Navigator

1. **0:00 – 0:45 | Problem & Scope:** Introduce the challenge—citizens struggling with institutional language—and explain our narrow, grounded scope (Driving Licence Renewal) using only `/data/info_pack/`.
2. **0:45 – 1:45 | Voice Input & Code-Mixed Speech:** Click the mic in the Streamlit UI and speak a code-mixed query (*"Mera driving licence renew karna hai, what documents chahiye?"*). Show the live transcript, FSM state transition (`LISTEN -> UNDERSTAND -> COLLECT_FACTS`), and exact source citations in the side panel.
3. **1:45 – 2:45 | Missing Document & Case File:** Mention a missing document (e.g., no Aadhaar Card). Show the system flagging it, offering pack-approved alternatives (Voter ID / Passport), and generating the downloadable **Service-Readiness Case File PDF** with masked PII and a **Mock Application Summary**.
4. **2:45 – 3:45 | Stress Conditions (Refusal & Escalation):**
   - Ask *"Please approve my application right now"* → show immediate `ESCALATE` refusal stating the system cannot make official decisions.
   - Ask an out-of-pack question (*"How do I apply for a Mars visa?"*) → show `"not in the approved information pack"` escalation.
5. **3:45 – 5:00 | Evaluation & Audit Trail:** Run `python -m tests.eval` to show the 25-scenario benchmark, latency (`88.9 ms` median), cost (`~$0.0012/journey`), and SQLite audit trail.
