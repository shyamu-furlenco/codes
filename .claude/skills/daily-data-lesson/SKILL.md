# Daily Data Lesson

Activate when:
- Cloud routine fires at 7:00 AM IST on a weekday (Mon–Fri)
- User says "send today's lesson", "give me today's data lesson", or `/daily-data-lesson`

---

## Purpose

Generate and send a personalized data engineering lesson to Slack every weekday morning. One lesson per day, covering a different topic each month. Full lesson format: concept explanation + working code example + hands-on exercise + resources to go deeper.

Audience: a senior data person at Furlenco who works daily with Databricks, Redshift, Kafka, and Python. Use precise technical language — no hand-holding, no unexplained jargon.

---

## Step 1 — Read the curriculum

Read the file:
```
/Users/furlenco/Documents/codes/.claude/skills/daily-data-lesson/curriculum.md
```

This has the full 12-month topic breakdown: 4 weeks per month, 5 days per week.

---

## Step 2 — Calculate today's lesson

Use `currentDate` from the system context to determine:

**Month** = calendar month number (January=1 … December=12)

**Week of month** based on day-of-month:
- Days 1–7 → Week 1
- Days 8–14 → Week 2
- Days 15–21 → Week 3
- Days 22–31 → Week 4

**Day of week** = weekday number (Monday=1, Tuesday=2, Wednesday=3, Thursday=4, Friday=5)

**Lesson number** = (week_of_month − 1) × 5 + day_of_week → range 1–20

Look up in `curriculum.md`: Month [N] → Week [W] → Day [D] → that is today's topic.

---

## Step 3 — Generate the full lesson

Write a lesson for today's topic. Structure:

### Concept (100–150 words)
Explain the core idea. Assume strong SQL/data background. Explain WHY it matters in practice, not just what it is. Connect to real scenarios a data engineer faces.

### Example
Show a working code/SQL example. Prefer Databricks SQL, Redshift SQL, or PySpark based on the topic. The example should be realistic — not toy data, but something resembling actual analytics or pipeline work.

### Exercise (hands-on, 10–20 min)
One specific thing the learner can do today — query their own tables, run a command, sketch a design. Make it concrete, not vague ("try it on your data" is acceptable; "read about it" is not).

### Go deeper (2–3 resources)
Title + one-line description. Stick to reliable sources:
- Official docs (Databricks docs, AWS Redshift docs, Confluent blog)
- High-quality books (Designing Data-Intensive Applications, Fundamentals of Data Engineering)
- Well-known talks or posts (dbt blog, Martin Kleppmann, Netflix Tech Blog, Databricks blog)

---

## Step 4 — Send Slack DM

Send to DM channel `D07FLSJL007` (user: shyamu.yadav, ID: U07FYGJAGFP).

Format the message exactly as below (use Slack markdown — `*bold*`, `_italic_`, triple backticks for code):

```
:books: *Daily Data Lesson — [Weekday], [DD Mon YYYY]*
*[Month Topic] → Week [W]: [Weekly Sub-topic] → Day [D]: [Daily Topic]*

━━━━━━━━━━━━━━━━━━━

*[Daily Topic Title]*

[Concept: 3–4 paragraphs. Precise and technical. No bullet points — prose.]

*Example:*
```[language]
[working code or SQL — realistic, not toy]
```

*Exercise for today:*
> [one specific, hands-on task — 10–20 min]

*Go deeper:*
• *[Resource 1 title]* — [one-line description]
• *[Resource 2 title]* — [one-line description]
• *[Resource 3 title]* — [one-line description]

━━━━━━━━━━━━━━━━━━━
_Lesson [N] of 20 this month · [Month Topic] · Topic changes in [Next Month]_
```

---

## Step 5 — Report

State: which lesson was sent, the topic, and that Slack DM was delivered.

---

## Curriculum management

- **Add/replace a monthly topic:** Edit `curriculum.md` and replace the month entry with new topic + 4-week breakdown
- **Remove a topic:** Replace it with a different topic you want instead (keep 12 entries total)
- **Reorder topics:** Swap month numbers between entries in `curriculum.md`

---

## Scheduled routine

Fires automatically Monday–Friday at **7:00 AM IST** via cloud routine.
Slack target: shyamu.yadav (U07FYGJAGFP) · DM channel D07FLSJL007
