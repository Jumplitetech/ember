# Pipeline

Status: built (Phase 7)

Tracks clients and open threads across the entities listed in `CLAUDE.md` as flat markdown
files in `state/`. One file per engagement. The user never maintains it by hand — triage
updates it automatically as it reads mail, and this skill runs the weekly stale summary.

## Storage

One file per engagement, flat in `state/` (no subfolders):

```
state/engagement-<entity-slug>-<contact-slug>.md
```

`<entity-slug>` is the entity's name from `CLAUDE.md`, lowercased and hyphenated (e.g.
`acmecorp`). `<contact-slug>` is the contact's name or email local-part, lowercased,
hyphenated (e.g. `jane-example`). An engagement is keyed on **entity + contact**, not per
email thread — a contact can have several threads over time; they all roll up into one
engagement file.

### File format

```markdown
# <Contact name> — <Entity>

- Entity: Acme Corp
- Contact: Jane Doe (jane@example.com)
- Status: waiting-on-me
- Last touch: 2026-09-04
- Next action: Sign and return the partnership agreement

## Notes
- 2026-08-27: Sent partnership materials + agreement for review
- 2026-08-31: Confirmed receipt, asked clarifying questions
- 2026-09-04: They answered questions, sent the agreement for signature
```

The five fields (Entity, Contact, Status, Last touch, Next action) are always present and
always at the top, in that order, so they can be scanned or parsed without reading the
notes. Notes are append-only, one dated one-liner per touch — never rewrite history, only
add to it.

## Status values

- **new** — first time this contact/entity pair has appeared; no prior engagement file.
- **waiting-on-me** — the contact's side needs a response or action from the user.
- **waiting-on-them** — the user's side sent the last actionable message; waiting on a
  reply.
- **stalled** — waiting-on-me or waiting-on-them for more than 7 days with no update.
- **closed** — the engagement is clearly concluded (agreement signed and confirmed,
  explicitly declined, deal done). Only set this when the mail content clearly says so —
  if it's ambiguous, leave the status as-is rather than guessing closed.

## How triage updates this (automatic, no manual maintenance)

Per `skills/triage/SKILL.md`, every message triage sorts into **needs-me** or
**needs-a-reply-I-approve** updates the matching engagement:

1. Determine entity + contact for the message (ask which entity per `CLAUDE.md` only if
   truly ambiguous — most senders are unambiguous once you know who they are).
2. Find `state/engagement-<entity-slug>-<contact-slug>.md`. If it doesn't exist, create it
   with status **new**.
3. Update **Status** based on who needs to act next, **Last touch** to today's date, and
   **Next action** to a short, concrete, one-line description.
4. Append one dated line to **Notes** summarizing the touch. Don't rewrite or remove
   earlier notes.
5. If the message content clearly signals resolution, set status to **closed** and next
   action to "None — resolved." Otherwise never set closed automatically.

Messages triage sorts into **informational** or **ignore** never touch pipeline files —
they aren't engagement activity.

## Weekly stale summary

Once a week (manual trigger for now — automatic scheduling is Phase 8):

1. Read every `state/engagement-*.md` file.
2. For any engagement with status **waiting-on-me** or **waiting-on-them** where **Last
   touch** is more than 7 days ago, update its status to **stalled** (leave **closed**
   engagements alone regardless of age).
3. Build a digest: total engagements scanned, count now stalled, and for each stalled one —
   entity, contact, days since last touch, next action.
4. Call `notify.py` with that digest.

## What this skill must never do

- Never send, reply to, archive, or label any email — it only reads mail (via triage) and
  writes to its own `state/engagement-*.md` files.
- Never create or edit calendar events.
- Never delete an engagement file or erase notes history — closed engagements stay on
  record, they just stop showing up in the stale summary.
- Never guess an entity when it's genuinely ambiguous — stop and ask per `CLAUDE.md`,
  same rule outreach follows.
