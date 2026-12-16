---
name: translate
description: Use only when the user asks for an agent's report or other agent-written text to be put in wording they can follow. Rewrites the field's terms into plain language and leaves the content as written. Trigger on "translate this", "I don't follow this report", "say that in plain terms", "what does this mean". Never run it unasked — assume the user understands.
---

# Translate

Turn agent-written text into wording the user can follow. The user invokes this when they do not understand something. Assume they understand in every other case, and do not run it on your own initiative.

## What changes

Wording only.

- Replace each term of the field with plain language, or keep the term and explain it in a clause at first use.
- Break up long sentences.

## What does not change

- Content. Do not add, drop, reorder, or re-judge anything the text says.
- Numbers, names, file paths, commands, and quoted output. Copy them exactly.
- The strength of each claim. Do not soften a reported failure or firm up a hedge.

If part of the source is unclear to you as well, say so at that point. Do not guess at its meaning.
