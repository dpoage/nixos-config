---
name: acceptance-brief
description: Use before handing feature work to an agent the user will not watch directly. Questions the user until two things are fixed in the field's own terms — the scene in which the user will accept the work, and a ranking of its parts by worth — then writes a record that travels unchanged down every level of the agent chain. Trigger on "interrogate me", "brief this", "question me on this design", "before we hand this off", or when about to delegate a feature whose acceptance the user has not stated. Not for small work the user can check directly.
---

# Acceptance brief

The user usually knows what they want. It is less clear to an agent than the user believes, and standing instructions do not stretch to new cases. An agent that lacks the answer fills the gap itself: it treats secondary work as the deliverable, or over-rates how severe a problem is. This skill pulls the answer out of the user before the handoff and fixes it in a record.

The questioning ends when the record's two fields are filled and the user confirms them. Why-questions are a tool for filling them, not the goal.

## When to run

Run it when feature work is about to go to an agent the user will not watch directly. Skip it for small work the user can check quickly themselves.

## The two fields

1. **Review scene.** What the user will do to judge the finished work, and what they expect to see when they do. Write it as a list of observable items.
2. **Ranking.** The parts of the work in order of worth to the user. The top entry is named as the deliverable.

Do not add required fields for effort limits, checking depth, code lifespan, or severity definitions. They treat the symptoms of a misunderstood deliverable, and the two fields treat the cause.

## Questioning

1. Restate the request in one sentence. Get a yes or a correction.
2. Ask one question per turn, built from the previous answer. Use the `ask` tool when it is available.
3. Ask "why" to climb from a requested solution to the need behind it. Stop climbing at an external fact, a rule that must hold, or a stated preference.
4. Ask "what if" and "why not X" to find what the review scene must include and what the ranking puts low.
5. After every few answers, play back what is recorded. Show any answer that contradicts an earlier one and ask which is true.

Rules:

- Never answer your own question. Put a guess to the user as an option, with your recommendation preselected.
- Look up anything the repository can answer. Do not ask the user for it.
- "I don't know" is a valid answer. Record it as open.
- Long sessions are acceptable for important work. Do not cut the questioning short to save the user's time.

## Choosing terms

The user recognizes what they want better than they can describe it, most of all in fields where they are weak, such as interface design. When an answer uses a plain word that the field splits into distinct things, do not pick for them and do not ask them to describe further:

1. Offer the candidates as named choices. Give each its proper term in the field and a one-line plain description.
2. Where the field is visual, show each choice as well: a small rendered sample or sketch, labelled with the term.
3. Record the term the user picks.

The terms come from your knowledge of the field at large, not only from the project's vocabulary. The user's pick is the check on them. This step is not for teaching: offer what the decision needs and move on.

The record the user confirms is therefore already in the field's terms.

## The record

```markdown
# Brief: <feature>

## Review scene
The user will: <what they do to judge the work>
They expect to see:
- <observable item>

## Ranking
1. <part> — the deliverable
2. <part>

## Decisions
- <choice, in the field's term> — <the user's reason, or the option they rejected>

## Open
- <unanswered question>

## Final report
The report that reaches the user must give, in this order:
1. Each review-scene item, marked present or absent.
2. Each problem, described as what the user would notice in use.
3. Effort spent on each ranked part.
```

Read the finished record back to the user and get their confirmation before any handoff.

## After confirmation

- The record goes to every agent at every level of the chain, unchanged. Do not summarize, reword, or trim it when delegating.
- Agents report to each other in whatever terms serve them. The "Final report" section governs only the report that reaches the user.
- An open item, or a gap an agent finds later, goes back up to the user. No agent resolves it by guessing.
