# Triage

Status: built (Phase 5)

Reads Gmail (last 24 hours) and Google Calendar, sorts mail into four buckets, writes a
summary file, and sends a short digest to Telegram via `notify.py`.

This skill is **read-only against Gmail and Calendar**. It never replies, archives, labels,
or moves email, and never creates, edits, or responds to calendar events. The only things
it writes are its own summary file, the relevant `state/engagement-*.md` files (per
`skills/pipeline/SKILL.md`), and one notify call.

## Inputs

- Gmail: all messages from the last 24 hours, across the inbox, minus the skip list below.
- Calendar: today's events (and tomorrow's, if run in the evening) so mail can be judged
  against what's actually on Pyro's schedule.

## Always skip (excluded from the digest entirely)

Labels — never fetched into triage at all:
- `SPAM`
- `TRASH`
- `CATEGORY_PROMOTIONS`
- `CATEGORY_SOCIAL`

Senders — excluded regardless of content:
- Marketing / cold outreach (sales pitches, "quick call?", vendor cold email)
- Newsletters and product update emails (e.g. Claude/Anthropic product announcements,
  other SaaS release notes and marketing digests)

## Never skip, even if automated / no-reply

These always surface, even from a no-reply address, and default to **informational**
unless something about them clearly needs Pyro's attention (e.g. an actual account
compromise), in which case they go to **needs-me**:
- Security alerts (new sign-in, new SSH key, new linked identity, password changed, etc.)
- Billing failures or payment declines
- Domain or DNS notices (renewal, expiration, transfer, DNS change)
- Anything from a grant portal or a government (.gov) address

**Clustered security alerts:** when several security alerts (new SSH key, linked identity,
device verification, etc.) land within a short window of each other, treat them as one
event, not one needs-me line per email — this pattern usually means Pyro was actively
doing setup (new machine, linking a new sign-in method). Group them into a single
**informational** line ("N security notices around HH:MM — looks like account setup") by
default. Only route the group to **needs-me** if one of them is a sign-in from an
unrecognized location/device that wasn't part of an obvious setup pattern — that's the
one case worth a real flag.

As a rule: automated notifications that aren't in the "always skip" senders list above go
to **informational**, not **ignore**. Ignore is for the always-skip list, plus automated
reminders for events that have already passed by the time triage runs (e.g. a Calendly
"reminder" for a meeting earlier today) — those carry no action and no new information, so
they don't even earn an informational line. Don't invent other reasons to drop a message.

## The four buckets

- **needs-me** — only Pyro can act on it: a decision, a real reply, something time-sensitive
  tied to today's calendar, an account security issue.
- **needs-a-reply-I-approve** — a reply is appropriate, but not urgent or high-stakes enough
  to be needs-me. Flag it as something a draft could be prepared for later (this skill does
  not draft anything itself — that's the outreach skill).
- **informational** — worth knowing, nothing to act on. Automated notices that pass the
  never-skip rule land here by default.
- **ignore** — matched the always-skip senders/labels above, or is an automated reminder
  for an event that already passed. Still counted, not detailed.

## Steps

1. Load `.env` for credentials/tokens as needed (same pattern as `notify.py`).
2. Pull Gmail threads from the last 24 hours, excluding the skip labels up front.
3. Pull today's calendar events (and tomorrow's if it's evening) for context.
4. Drop any message matching the always-skip senders list into **ignore**, unless it
   matches the never-skip list, in which case keep it and route it per the rule above.
5. Sort every remaining message into one of the four buckets. When judging urgency, weigh
   it against what's on the calendar (e.g. a message about a meeting happening today is
   more likely needs-me).
6. Write `state/triage-YYYY-MM-DD.md` (today's date) with all four buckets listed in full:
   sender, subject, one-line reason for the bucket. Include the ignore bucket as a
   collapsed count, not full detail.
7. For every message sorted into **needs-me** or **needs-a-reply-I-approve**, update the
   matching `state/engagement-*.md` file per `skills/pipeline/SKILL.md` (create it if this
   is a new contact). Messages in **informational** or **ignore** never touch pipeline
   files.
8. Build a short digest: counts per bucket, plus the actual needs-me items (subject +
   one-line why), since those are the ones Pyro has to act on today.
9. Call `notify.py` with that digest.

## What this skill must never do

- Never send, reply to, forward, archive, trash, label, or mark-as-read any email.
- Never create, edit, delete, or respond to any calendar event.
- Never draft anything (that's the outreach skill, Phase 6).
- Never update a pipeline engagement file for anything outside needs-me and
  needs-a-reply-I-approve, and never mark an engagement **closed** unless the mail content
  clearly says so (per `skills/pipeline/SKILL.md`).
- Never guess past a genuinely ambiguous case — if a message doesn't clearly fit a bucket,
  put it in needs-me with the reason "unclear, flagging for review" rather than silently
  filing it as informational or ignore.
