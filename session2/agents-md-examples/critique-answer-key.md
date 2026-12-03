# Critique answer key: what's wrong with bad-AGENTS.md

Use this after participants have spent 3 minutes listing problems in the chat.

| # | Problem in bad-AGENTS.md | Why it hurts | Better |
|---|---|---|---|
| 1 | Long friendly intro ("Thank you so much…", "the HOD will see it") | Every line goes into the context window on every request. Pleasantries carry no information. | Start with a single "Goal" line. |
| 2 | Vague goal ("the things a department website usually has") | The agent fills the gaps with its own guesses, so scope grows. | List the exact pages and features. |
| 3 | Undecided items ("Maybe events? Possibly login later") | The agent may build them now. | Leave out anything not decided, or add a "Not now" list. |
| 4 | Contradictions: "modern and professional but also fun and colourful", "not too complicated but not too simple" | The agent can't satisfy both, so it picks one at random. | Make one clear decision. |
| 5 | "Use Bootstrap 3" **and** "use the latest version of everything" **and** "support Internet Explorer" | These are impossible together. | One stack, one version policy, a realistic browser list. |
| 6 | Almost every rule is a negative ("Don't…", "Never…") | Models follow "do X" more reliably than "don't do Y". | Rewrite as positives: "Use `const`/`let`", "Style with classes in `styles.css`". |
| 7 | Rules that can't be checked ("Don't write bad code", "Don't change files you shouldn't") | They give the agent nothing to act on. | Name concrete rules and the files or folders that are off-limits. |
| 8 | "Add as many features as you think are useful" + "detailed README" | This invites over-building, the most common agent failure. | "Only the features listed. README at most 10 lines." |
| 9 | Stale history ("Ravi said… I think he fixed it", "moved from XAMPP to something else") | It's noise or wrong, and the agent may act on it. | Keep AGENTS.md current. Delete history. |
| 10 | **"The old server password is in config.php"** | This is a security problem. It points the agent, and anyone who can read the repo, at a secret. | Never mention secrets. Keep them in `.env`, out of Git, out of the agent's reach. |
| 11 | No way of working, no definition of done | The agent decides on its own when it's finished. | Add plan → build → test → "done means…" |
| 12 | Emojis and exclamation marks | They waste tokens and look unprofessional, and agents copy the style into code and docs. | Plain, assertive, concise. |

**One-line rule to remember:** an AGENTS.md should read like a precise brief to a new colleague, not like a letter.
