# Ember — Build Plan

Nine phases. One phase per session. Commit at the end of each phase. Secrets only ever go in `.env`, never in code or committed files. Any skill that touches email drafts and never sends without Pyro's approval. Stop and ask Pyro at any decision point — don't guess past one.

## Phase 1 — Scaffold
Set up the skills directory structure for Ember. No functionality yet, just the shape of the project.

## Phase 2 — Telegram bot + .env
Create a Telegram bot (via BotFather) and a `.env` file to hold its token and any other secrets. `.env` is never committed.

## Phase 3 — notify.py
Write `notify.py`, a small script that posts messages to the Telegram Bot API using the token from `.env`.

## Phase 4 — Push to GitHub
Push the project to a private GitHub repo.

## Phase 5 — Triage skill
A skill that reads Gmail and Calendar and sends Pyro a morning digest via Telegram. Read-only against Gmail/Calendar — it never replies to anything.

## Phase 6 — Outreach skill
A skill that drafts outreach emails and saves them as Gmail drafts. It never sends. Pyro reviews and sends manually.

## Phase 7 — Pipeline skill
A skill that tracks clients and open threads across JumpLite Tech, Cyber Galan, and Hugo's Gym.

## Phase 8 — Publish, voice, scheduling
Publish Ember, add voice output, and add scheduling so digests and checks run on their own.

## Phase 9 — Port to the team
Port Ember to the rest of the team by swapping out `CLAUDE.md` only — the rest of the build stays the same.

## Rules for every phase

- One phase per session.
- Commit at the end of each phase.
- Secrets only in `.env`.
- Skills draft and never send without Pyro's approval.
- Stop and ask Pyro at any decision point.
