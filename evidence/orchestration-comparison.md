# Experiment B — Orchestration Comparison

**This is the 5-bonus-mark experiment. Nobody can run it for you — it requires a
stopwatch and your own judgement of the outputs.**

The academic claim being tested: *n8n orchestrates a second AI system rather than
chaining to it.* The way to prove that is to show what the alternatives cost.

---

## Method

Pick **15 of the 20 JDs**. Run each one three ways. Time yourself with a phone
stopwatch, starting when you first touch the keyboard and stopping when you have
a finished tailored output in front of you.

| Arm | What you do |
|---|---|
| **A — Chat only** | Paste the JD into the Gemini web chat, ask for tailored application bullets. No résumé context available to it. |
| **B — Manual chain** | Ask Gemini for bullets, then *manually* query Flowise for résumé evidence, then *manually* combine the two into a final output. |
| **C — PlacementPilot** | One Execute click in n8n. The agent decides for itself whether to call `resume_evidence`. |

Record for each run:

- **Time (seconds)** — keyboard-touch to finished output
- **Invented skills** — count of claims in the output that your résumé does not support
- **Manual steps** — number of separate copy/paste or click actions you performed
- **Usable without edit?** — yes/no

---

## Raw data

Fill one row per JD per arm. 45 rows total.

| jd_id | arm | time_sec | invented_skills | manual_steps | usable_unedited |
|---|---|---|---|---|---|
| jd-01 | A |  |  |  |  |
| jd-01 | B |  |  |  |  |
| jd-01 | C |  |  |  |  |
| jd-02 | A |  |  |  |  |
| … | | | | | |

---

## Summary table — this is what goes on the slide

| | A — Chat only | B — Manual chain | C — PlacementPilot |
|---|---|---|---|
| Mean time per JD | | | |
| Mean invented skills | | | |
| Mean manual steps | | | |
| % usable without edit | | | |
| Résumé evidence checked? | Never | Only when I remembered | Agent decided at runtime |

---

## The argument this table supports

Arm **B** is the one that matters. B has access to exactly the same two AI
systems as C — same Gemini, same Flowise, same résumé. The *only* difference is
who decides when to call the second system and who moves the data between them.

- If **B ≈ C on quality but much slower**, the finding is that orchestration buys
  *automation* — same result, less human labour.
- If **B is also worse on invented skills**, the finding is stronger: a human
  chaining two systems manually forgets to check evidence, whereas an agent
  instructed to verify does it every time. Orchestration buys *consistency*, not
  just speed.

Either result is publishable in your report. Write down which one you actually
got.

---

## Expected challenge from the examiner

> "Isn't C just a hardcoded pipeline with extra steps?"

Your answer has to be evidence, not assertion. Point to an execution log where
the agent called `resume_evidence` on one JD and **did not** call it on another,
because the second JD required no skill claim. That variation is the proof that
the call is a runtime decision rather than a fixed chain.

**Capture that pair of execution logs deliberately.** It is the single most
valuable screenshot in the project. If every run calls the tool, find a JD that
does not need it and run that too.
