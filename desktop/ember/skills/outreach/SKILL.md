# Outreach

Status: built (Phase 6)

Drafts partnership emails, grant outreach, and client replies for the user's own entities,
in the user's voice, and saves them as Gmail drafts. **It never sends.** The user reviews
and sends manually.

Scope: whichever entities `CLAUDE.md` lists as the user's own ventures — not an entity
`CLAUDE.md` describes as a client. (Proactive partnership/grant outreach on behalf of a
client relationship isn't this skill's job.) If a request looks like it's for a
client-side entity, stop and ask per the entity rule in `CLAUDE.md` rather than drafting
it here. If a request could plausibly apply to more than one of the user's own entities,
ask which one before drafting.

## Voice and signature

Don't restate the writing rules or signature here — pull them from `CLAUDE.md` at draft
time (tone, formatting rules, what the signature includes and excludes). If `CLAUDE.md`
changes, this skill's output changes with it automatically — don't hardcode a copy that
can drift out of sync.

Signature formatting: write the email address and website as plain text, never as a
hyperlink or mailto link — no `https://` prefix, no `www.`, no markup. Gmail auto-links
and redirect-wraps anything that looks like a URL or address, which is what this avoids.
So a signature reads as e.g. `name@example.org` and `example.org`, both plain text — not
`https://www.example.org`.

## Before drafting to a named person: check for warm context

Never write a cold-outreach draft to someone the user already has a relationship with.
Before drafting anything addressed to a specific person:

1. Search Gmail for that person's email address and domain, all-time (no lookback cutoff)
   — prior threads, no matter how old, count as warm context.
2. Check `state/` for anything already tracked about them (triage summaries now; pipeline
   records once Phase 7 exists).
3. If prior context exists, the draft must reflect it: reference what's already been said
   or agreed, keep continuity with the thread it belongs to (reply in-thread when one
   exists), and never re-introduce the user or the relevant entity to someone who already
   knows both.
4. If nothing turns up, it's genuinely cold — draft it as a first contact.

## Significant ask vs. routine reply

A **significant ask** gets two draft versions. A **routine reply** gets one.

Significant ask — draft both a direct and a softer version:
- Grant outreach or any request for money
- New partnership proposals (a first-time or major ask, not a check-in with an existing
  partner)
- Anything asking for a person's time or commitment (meetings, favors, intros)

Routine reply — draft one version only:
- Replies to an existing contact where the terms are already agreed and the email is just
  confirming, scheduling, or answering a question (e.g. confirming a signature was sent,
  replying to a follow-up on something already settled).

When unsure which one applies, default to two versions — the cost of an extra draft is
low; the cost of sending an accidentally soft or accidentally blunt ask to a real
relationship is not.

## Two-version format

When a significant ask calls for both versions, save them as two separate Gmail drafts,
same recipient and thread:
- Subject prefixed `[Direct]` — states the ask plainly, upfront, no hedging.
- Subject prefixed `[Softer]` — same ask, more room for the other side to say no
  gracefully, more relationship-building framing.

The user picks one and deletes the other; both never get sent.

## Steps

1. Take the ask: who it's to, what it's about, and (for a significant ask) confirm it's
   partnership, grant, or a time/commitment request — not a routine reply.
2. Look up warm context per the section above.
3. Pull current voice/signature rules from `CLAUDE.md`.
4. Draft the email(s) — one for a routine reply, two (`[Direct]` / `[Softer]`) for a
   significant ask.
5. Save as a Gmail draft (or two), replying in-thread when a prior thread exists.
6. Tell the user what was drafted and why it was judged significant-ask vs. routine, so
   they can review before sending.

## What this skill must never do

- Never send an email. Ever. Gmail drafts only.
- Never write to a named person without first checking for prior context.
- Never draft for an entity `CLAUDE.md` marks as a client — stop and ask which entity per
  `CLAUDE.md` if a request could plausibly apply to more than one.
- Never invent facts about a grant, partnership, or client relationship that aren't in the
  prior thread, `state/`, or what the user just said — if context is thin, draft it
  plainly and flag the gap rather than filling it in.
