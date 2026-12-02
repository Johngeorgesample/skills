---
name: self-promotion
description: Turn in-progress or shipped work (PRs, tickets, config changes) into a short, impact-first update people will actually read — usually a Slack post — or a pitch to get other teams to adopt it. Gathers links from GitHub and Slack, finds the "why it matters" story, drafts in the user's voice, and reviews the user's own edits. Use when the user says "self promotion", "self-promo", "share what I've been working on", "let the team know about X", "write an update about X", "pitch this to other teams", "should I share this yet", or pastes a list of work items they want to broadcast.
---

# Self Promotion

The user does good work and under-sells it. Your job: turn a task list into a story people care about, without turning it into a press release.

## Constants

- **GitHub login:** `Johngeorgesample`
- **Slack user ID:** `U08LPLB0CKS`
- **Default destination:** Slack post (team channel). Ask which channel only when drafting into Slack.

## When to share

If the user asks whether to wait: share at the first milestone that already shows value (something works, something got caught), not only when the whole project is done. Two updates make the work visible twice, early input is cheap, and skunkworks projects that wait for a big reveal often never get posted. Suggest posting later milestones as a reply in the original thread so they read as one story. Only wait if the next milestone is a day or two away.

## Phase 1 — Gather (mostly silent)

1. Take the user's list as the spine. Each item is a claim to back with a link.
2. Find the links yourself — don't ask the user for URLs:
   - `gh search prs --author=@me --repo <org/repo> --limit 20 --json title,url,state,createdAt`
   - `gh pr list --repo <org/repo> --author @me --state merged --limit 30 --json title,url,mergedAt`
   - `gh search issues --author=@me ...` for tickets
3. Read the PR bodies of the core items (`gh pr view <n> --repo <r> --json body`). The "Why?" sections are where the story lives.
4. Look for **related work the user didn't list** in the same repos/timeframe — follow-up PRs, issues filed as a result, bugs the work surfaced. Proof that the thing already paid off is the most persuasive line in the post. Mention what you found and ask before including it.
5. **Find the origin story in Slack.** Search the team channel (`slack_search_public_and_private`) for the moment the problem bit someone. Read the whole thread, because it usually holds:
   - a concrete example to link from the opening line, which beats any abstract description of the problem;
   - **corrections**: check claims like "we find out in prod" against what actually happened, and fix the draft if they're overstated;
   - **who asked for it**: someone who once suggested the idea gets credited by name, which reads as collaborative and gives that person a reason to reply.
6. If a link can't be found, keep the item and mark it `[link?]` in the draft rather than guessing.

## Phase 2 — Find the story

Before drafting, answer these for yourself:

- **Problem in one sentence**, in terms a teammate feels (a bug, an outage risk, toil), with the concrete example from Slack if there is one.
- **The one thing that exists now.** Usually one capability, not a list.
- **Evidence it matters**: a bug it already caught, a number.
- **What's next**, and whether there's an **ask** (review, feedback, a gut check from the people it affects). An update with a concrete ask gets replies; one without gets an emoji.
- **Who helped or asked for it**: credit them by name.

## Phase 3 — Draft

Shape: three or four short paragraphs, no bullet inventory.

1. **Problem + example**: one or two sentences, linking the origin thread. Credit whoever floated the idea.
2. **What I built + what it caught**: link the PR for the main thing. Plumbing (version bumps, config, auth setup, access tickets, enabling PRs) stays out. Offer it as a thread reply or retro notes if the user wants the trail on record.
3. **Next**: one sentence on where this is heading.
4. **Ask**: aimed at the people it affects ("BE folks: ...").

Aim for roughly 60–120 words: readable in under 30 seconds.

Voice: **sell the work, not yourself.** It should read like "here's a cool thing, come look," never "look at me."

Calibration: the user says they under-sell, and people who under-sell think the line for "braggy" is much closer than it is. Making the impact easy to see is part of the job, not vanity: it's how teammates learn the thing exists, how reviewers know why to care, and how the work counts at review time. So lean toward stating the impact clearly. If the user asks to soften a draft, cut hype adjectives, but push back on removing consequences or evidence. Those are information, not bragging. Watch for over-correcting too: "it's still early, so feedback is welcome" reads as an apology.

What actually reads as braggy: adjectives about yourself or the work ("huge", "game-changing"), comparisons to others, taking solo credit for shared work, claims the evidence doesn't back. What doesn't: saying plainly what was broken, what's fixed, and what it already caught.

- **Open with the problem, not "I built".** Use "I" plainly for who did the work and "we/our" for the team's code and pain. Never use "we" for work the user did alone ("We now have X" erases them). Use "I built X".
- **Let the evidence carry the weight.** Facts ("found 5 stale fields") instead of adjectives. If a sentence only works with a superlative in it, cut the sentence.
- **Be honest about where it stands.** Skunkworks, early, rough edges: say so in a few words.
- **No hedging or self-deprecation.** Cut "just", "small", "quick", "a bit of", "hopefully", "(which we might not need anymore)".
- **Outcomes over activity.** "FE types now regenerate from the BE spec" beats "Added a script".
- One or two emoji at most. A wry one after the evidence ("already wrong. :face_with_peeking_eye:") works well.
- Gut check: would this sound normal said out loud at standup?
- American spelling, plain quotes.

## Phase 4 — Review the user's edits

The user will usually rewrite the draft and paste it back. Check:

- **Every link sits on descriptive text**, not a bare URL. "like <url>." loses the example. Pasted Slack text often drops hyperlinks, so ask whether the links are there in the composer before assuming they're missing.
- **The main thing is linked.** It's easy to cut every PR link except the one that matters.
- **Cross-repo refs are qualified.** A bare `#1499` in a channel about another repo gets read as the wrong repo. Write "LTS #1499".
- **Mentions are real mentions** (`@\Name` is a paste artifact).
- **Cuts didn't drop the ask** or the people it affects. If they did, suggest a thread reply instead of arguing.
- Punctuation around emoji, and pronouns pointing back at something that was cut ("back then").

Keep review feedback short. If it's ready, say so first.

## Phase 5 — Deliver

- On approval, offer to save it as a Slack draft (`slack_send_message_draft`) in the channel they name. **Never send a message directly**: the user posts it.

## Pitching to other teams

A different job from a team update: show the other team their own problem and make adopting the work look cheap.

1. **Check fit first.** Look at the other teams' repos for what adoption needs (e.g. does their backend commit an API spec? does their frontend already do part of this?). Show this as a small table. Skip teams where it doesn't fit.
2. **Prove it in a second place first** if the user owns another repo where it fits. "Already running on Logs and Profiles" beats any wording.
3. **Make adoption copy-paste**: a reusable/shared workflow, or a short "how to add this" section.
4. **Pitch shape**: their problem → proof → cost (say plainly what their backend would have to change) → offer. The offer does the most work: "Want me to open the PR?" only needs a yes.
5. Draft both a **broadcast** (shared channel, naming each team's specific fit) and **per-team DMs** (more effective), plus short answers to likely pushback ("we haven't had problems": that's what we thought too, so offer to run it once and share what it finds; "no time": that's why you're offering to do it).
