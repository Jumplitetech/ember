# Building an AI assistant that triages my inbox — Cyber Galan / LinkedIn

- Entity: Cyber Galan
- Platform: LinkedIn
- Status: draft
- Created: 2026-09-04
- Topic: Building Ember, a personal AI assistant that triages email against my calendar and reports over Telegram, with hard limits on what it's allowed to touch

## Draft

I built myself an assistant that reads my inbox every morning so I don't have to.

It pulls the last 24 hours of email, checks it against my calendar, and sorts everything into four buckets: what needs me directly, what needs a reply I'd approve, what's just useful to know, and what's noise. Then it sends me a short voice note over Telegram, so I get the rundown before I even open my laptop.

The part that ended up mattering more than I expected: it only reads and reports. It never sends a reply, never archives or labels anything, never touches my calendar. That constraint is what made it something I actually trust to run on its own at 4am, catch up if my machine was asleep, and never surprise me.

I think that's where a lot of the real value in these assistants shows up. Not flashy, just doing the boring first pass well so I can spend my attention on the decisions that actually need a human.

Building this was a good reminder that the interesting design question isn't "can it do the thing." It's "what should it never be allowed to do."

## Notes
- Grounded in the actual triage skill built for Ember this project: reads Gmail (last 24h) + Calendar, four-bucket sort, voice digest via Telegram, read-only against Gmail/Calendar, runs on a systemd timer with catch-up on wake.
- No client names, org names, or specifics from real threads included — kept generic/personal-brand level.
