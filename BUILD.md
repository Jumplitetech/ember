# Ember — Build Plan

Nine phases. One phase per session. Commit at the end of each phase. Secrets only ever go in `.env`, never in code or committed files. Any skill that touches email drafts and never sends without Pyro's approval. Stop and ask Pyro at any decision point — don't guess past one.

## Phase 1 — Scaffold
Set up the skills directory structure for Ember. No functionality yet, just the shape of the project.

## Phase 2 — Telegram bot + .env
Create a Telegram bot (via BotFather) and a `.env` file to hold its token and any other secrets. `.env` is never committed.

## Phase 3 — notify.py
Write `notify.py`, a small script that posts messages to the Telegram Bot API using the token from `.env`.

## Phase 4 — Push to GitHub
Push the project to GitHub. The repo is public, so personal information never goes in: contact details live in `CLAUDE.local.md`, and everything Ember writes about people lives in `state/`. Git ignores both.

## Phase 5 — Triage skill
A skill that reads Gmail and Calendar and sends Pyro a morning digest via Telegram. Read-only against Gmail/Calendar — it never replies to anything.

## Phase 6 — Outreach skill
A skill that drafts outreach emails and saves them as Gmail drafts. It never sends. Pyro reviews and sends manually.

## Phase 7 — Pipeline skill
A skill that tracks clients and open threads across the entities in CLAUDE.md.

## Phase 8 — Publish, voice, scheduling
Publish Ember, add voice output, and add scheduling so digests and checks run on their own.

## Phase 9 — Port to the team
Port Ember to the rest of the team by swapping out `CLAUDE.md` only — the rest of the build stays the same.

## Autonomy switch
Off is the default. On lets Ember finish a task without asking, using Claude Code's `auto` permission mode, never `bypassPermissions`.

- Type `/autonomy on`, `/autonomy on 2h`, `/autonomy off` or `/autonomy status`, press the buttons under the reply, or send a voice note: "Ember, full autonomy on", "Ember, full autonomy off", "Ember, autonomy status".
- On ends after 4 hours unless a time is given. Off counts for the next action, also during a task.
- Only the owner's Telegram user ID can switch it. Forwarded and edited messages cannot. The ID is `TELEGRAM_CHAT_ID`, or `TELEGRAM_OWNER_ID` in `.env` when the chat is a group.
- Still skipped when on: spending money, permanent deletion without a backup, password or security changes, and sending participant or confidential information outside the organization. `autonomy.py` matches names and words, so it cannot catch everything.
- `state/autonomy.json` holds the mode and `state/autonomy-log.md` the actions, sends, assumptions and skips. Git ignores both.
- Needs a Claude Code version with `--permission-prompts` and `--permission-mode auto`. Test: `python3 tests/test_autonomy.py`.

## Rules for every phase

- One phase per session.
- Commit at the end of each phase.
- Secrets only in `.env`.
- Personal information only in `CLAUDE.local.md` and `state/`, never in a committed file or commit message.
- Skills draft and never send without Pyro's approval.
- Stop and ask Pyro at any decision point.
