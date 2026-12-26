# Publish

Status: built (Phase 8)

Drafts and queues social content for the user's own entities (per `CLAUDE.md`), pulling
voice from `CLAUDE.md`, saved as flat markdown files in `state/`. There's no live posting
integration right now — a queued post is something the user reviews and copies into the
platform themself. **Even once a real posting integration exists, this skill must never
post without the user's explicit approval given in the live session** — that rule doesn't
go away just because posting becomes technically possible later.

## Scope

- Applies to whichever entities `CLAUDE.md` lists as the user's own ventures — not an
  entity `CLAUDE.md` describes as a client, same distinction outreach uses. If a request
  looks like it's for a client-side entity, stop and ask per the entity rule in
  `CLAUDE.md` rather than drafting it here.
- Platforms vary per entity and per person — confirm which platforms apply to which
  entity if that isn't already established (with the user, or noted in `CLAUDE.md`)
  rather than assuming a fixed set.
- If a request could plausibly apply to more than one of the user's own entities, ask
  which one before drafting.

## Voice

Don't restate the writing rules here — pull them from `CLAUDE.md` at draft time. If
`CLAUDE.md` changes, this skill's output changes with it automatically. `CLAUDE.md` may
not draw a separate voice per entity — until it does, use the general writing rules for
all of them, and if the user wants a distinct voice for a particular entity or brand,
that distinction belongs in `CLAUDE.md`, not hardcoded here.

## Storage

One file per queued post, flat in `state/` (no subfolders):

```
state/post-<entity-slug>-<platform>-<slug>.md
```

`<entity-slug>` is the entity's name from `CLAUDE.md`, lowercased and hyphenated.
`<platform>` is the target platform (e.g. `instagram`, `linkedin`, `facebook`, `x`).
`<slug>` is a short topic slug. One file per platform per topic — a LinkedIn post and an
Instagram caption about the same announcement are two files, not one, since the format
and length differ per platform (see below).

### File format

```markdown
# <Topic> — <Entity> / <Platform>

- Entity: Acme Corp
- Platform: LinkedIn
- Status: draft
- Created: 2026-09-04
- Topic: one-line description of what this post is about

## Draft

<the actual post copy, platform-appropriate length and format>

## Notes
- Sourcing/context for this post (e.g. "based on the Acme Corp partnership signing, see
  state/engagement-acmecorp-jane-example.md").
```

## Status values

- **draft** — initial version, not yet reviewed by the user.
- **queued** — the user has seen it and wants it ready to go, but hasn't given final
  go-ahead.
- **approved** — the user has explicitly said, in a live session, to use this content.
  This is the one status that matters for the never-post-without-approval rule, and it
  can only be set by the user's own words in the moment — never inferred from silence,
  from a file edit, or from the fact that a post has sat in "queued" for a while.
- **posted** — the content went out. Right now that only happens because the user
  manually copied it and posted it themself, and this skill marks the file posted only
  when they say so. If a live posting integration is added later, this status still only
  gets set after posting actually happened, following the same in-session approval it
  always required.
- **archived** — no longer relevant, kept for the record rather than deleted.

## Platform format notes

- **LinkedIn** — longer form is fine, professional tone, few or no hashtags.
- **Instagram** — caption plus a short suggested hashtag set, punchier and more
  visual-first. This skill drafts the caption only — it doesn't generate images; that's a
  job for the design skill/Canva if one's needed, called separately.
- **Facebook** — community-facing, warm, matches the entity's local-audience tone if it
  has one.
- **X (Twitter)** — tight character budget, one or two short lines; note in the draft if
  the topic really needs a thread instead of a single post.

## Steps

1. Take the ask: what the post is about, which entity (ask if ambiguous per `CLAUDE.md`),
   and which platform(s). If multiple platforms are wanted for the same topic, draft a
   separate adapted version per platform — never the same copy pasted across formats.
2. Pull current voice/writing rules from `CLAUDE.md`.
3. If the post references something factual (a partnership, an event, a program
   milestone), check `state/` (pipeline engagement files, triage summaries) for accurate
   detail rather than inventing it.
4. Save each platform version as `state/post-<entity>-<platform>-<slug>.md` with
   status **draft**.
5. Tell the user what was drafted and where to find it. Nothing posts on its own — it's
   sitting in `state/` waiting for review.

## What this skill must never do

- Never post to any platform — live, via a future integration, or any other way — without
  the user's explicit approval given in that live session. A file marked **approved** is
  a record of that approval, not a substitute for it; nothing should ever post off a
  stale "approved" flag alone.
- Never draft for an entity `CLAUDE.md` marks as a client — stop and ask which entity per
  `CLAUDE.md` if a request could plausibly apply to more than one.
- Never invent facts about a partnership, event, program outcome, or number that aren't in
  `state/`, a prior thread, or what the user just said — if context is thin, draft
  plainly and flag the gap rather than filling it in.
- Never delete a queued post file. If it's no longer relevant, set its status to
  **archived** instead, so there's a record of what was considered.
