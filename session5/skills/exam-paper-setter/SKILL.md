---
name: exam-paper-setter
description: Sets a university mid-semester or end-semester question paper with Course Outcome (CO) and Bloom's level for every question, then checks the paper against outcome-based education rules. Use when asked to set, draft or review a question paper, test or exam.
---

# Exam paper setter

Set question papers the way Indian universities following outcome-based education (OBE / NBA) expect.

## Steps
1. Find the course file in `${CLAUDE_SKILL_DIR}/reference/courses/` (for example `reference/courses/CS-301.md`). It lists the units and Course Outcomes. If the course is not there, ask the user for its COs.
2. Read `${CLAUDE_SKILL_DIR}/reference/paper-rules.md` for the paper format and the rules the paper must meet.
3. Read `${CLAUDE_SKILL_DIR}/reference/blooms-levels.md` only if you need verbs for a Bloom's level.
4. Write the paper as JSON in `paper.json` (format below). Every question needs `co` and `bloom`.
5. Run the checker: `python3 "${CLAUDE_SKILL_DIR}/scripts/check_paper.py" paper.json`. Fix every error it reports and run it again until it passes.
6. Write the final paper to `question-paper.md`: header (course, exam, duration, maximum marks), instructions, Part A and Part B, and at the end the CO x Bloom's matrix printed by the checker.

## paper.json format
```json
{
  "course": "CS-301 Web Technologies",
  "exam": "Mid-Semester Examination",
  "duration_minutes": 90,
  "max_marks": 50,
  "covers": ["CO1", "CO2", "CO3"],
  "questions": [
    {"no": "1a", "part": "A", "text": "...", "marks": 2, "co": "CO1", "bloom": "L1"},
    {"no": "6", "part": "B", "or_group": "6-7", "text": "...", "marks": 10, "co": "CO2", "bloom": "L3"}
  ]
}
```
`covers` lists the COs this exam must test (from the course file). Questions that share an `or_group` are internal choices (answer either one); they count once towards the total.

## Style
- Plain, unambiguous wording. One task per question; marks in brackets at the end.
- No questions copied from well-known question banks; write original ones.
- Use Indian context where it fits naturally (for example a college portal, railway booking, UPI payments).
