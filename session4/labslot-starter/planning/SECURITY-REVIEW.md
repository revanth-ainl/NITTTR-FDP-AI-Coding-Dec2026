# Security review: student front-end accessibility change

Reviewer: security-reviewer, 2026-12-04
Scope: uncommitted changes to `frontend/index.html` and `frontend/app.js`. The change adds aria-labels, data attributes and focus handling, and changes the table markup and when the tables are hidden.
Standards: `planning/PLAN.md` (`textContent` only, parameterised SQL) and `planning/CONTRACT.md`. Deployment assumed: a college LAN with shared lab computers.

Method note: the reviewer had no shell, so `git diff` was not run. Both files were read in full at their current state. A finding is labelled **New** only if it comes from code the description says was changed (aria-labels, `data-*`, focus, table and `hidden` markup). Everything else is labelled **Pre-existing**.

## Findings

| Severity | File:line | Origin | Risk | Fix |
|---|---|---|---|---|
| Medium | frontend/app.js:69-71, 111, 171; backend/server.py:169-178 | Pre-existing (by design in the MVP) | The roll number is the only proof of identity. Any student can type a classmate's roll number, see their bookings and cancel them. The DELETE ownership check (`roll_no = ?`) only checks a value the caller supplies. | Add real sign-in (college SSO or a password), keep the roll number in a server-side session, and stop taking `roll_no` from the client. Until then, record this as an accepted MVP risk in DECISIONS.md. |
| Medium | backend/server.py:134-159 (reached through frontend/app.js:155) | Pre-existing | A malicious student can script POSTs with invented but valid-looking roll numbers (`CS0000001`, `CS0000002` ...) and fill every seat in every lab for all 7 days. Roughly 74 seats x 6 periods x 7 days, about 3,100 requests, would do it. Nothing limits requests per client. | Sign-in (above) fixes this. As a stopgap: check roll numbers against the department's student list, add a per-IP rate limit, and give the in-charge a way to bulk-delete bookings. |
| Medium | backend/server.py:200 (`GET /api/summary`); frontend/incharge.js | Pre-existing, outside the changed files | Anyone on the network can open `incharge.html` or call `/api/summary` and get every student's roll number, lab and period for any date. That is personal data with no access control. Combined with the first finding, it also lists exactly whose bookings can be cancelled. | Put the in-charge page and the summary endpoint behind staff sign-in. If that is not possible, leave roll numbers out of the summary and show counts only. |
| Low | frontend/index.html:15; frontend/app.js:106-137 | Pre-existing | On a shared lab PC, the roll number stays in the field and "My bookings" stays on screen after the student walks away. The next user can see it or cancel the booking. (`autocomplete="off"` correctly stops the browser from saving it.) | Clear the roll field and the bookings table after a period of inactivity, or add a "Done" button that clears them. |
| Low | frontend/app.js:109-111, 149-155 | Pre-existing | No check against the contract pattern `^[A-Z]{2}[0-9]{7}$` before sending. The server does enforce it (server.py:92), so this is about usability, not a security gap. | Optionally test the pattern on the client and show a clear message. Keep the server check as the real control. |
| Low | backend/server.py:225-277 | Pre-existing | No `Content-Security-Policy` or `X-Content-Type-Options: nosniff` header. There is no XSS today, but nothing contains the damage if one is ever introduced. | Send `Content-Security-Policy: default-src 'self'` and `X-Content-Type-Options: nosniff` on every response. |

No High findings.

## What the change does safely (checked, no finding)

- **No unsafe DOM sinks.** `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval` and string `setTimeout` do not appear in either file. All text goes in through `textContent` (`cell()`, app.js:47-51), and tables are cleared with `replaceChildren()`.
- **Data attributes (app.js:94-95).** `btn.dataset.lab` and `btn.dataset.period` take server values (`lab_id`, `period`). The `dataset` setter stores a plain attribute value and never parses it as HTML, so a hostile `lab_id` cannot inject markup.
- **aria-labels (app.js:96, 131).** These are built from lab name, period and date and set with `setAttribute`. Attribute values are not parsed as HTML, so this is safe. They contain no roll number and nothing about other students.
- **Finding the button after booking (app.js:162-164).** The change does not build a selector from data. It uses the fixed selector `querySelectorAll("button")` and compares `dataset` values in JavaScript, so selector injection is not possible. Keep it this way: do not change it to something like `` querySelector(`[data-lab="${labId}"]`) ``.
- **Focus handling (app.js:165-166, 177; index.html:28).** `tabindex="-1"` and `focus()` on headings have no security effect.
- **Hidden state (index.html:26, 29; app.js:103, 107-112).** The "My bookings" table now starts hidden and is shown only after a roll number is entered and the request succeeds. This shows slightly less data than before. The `hidden` attribute is cosmetic only: nothing secret is placed in a hidden element.
- **No leak of other students' data in the changed code.** The student page only ever shows the bookings returned for the roll number typed in, and availability is counts only. The only way to reach another student's data is the pre-existing identity problem in the first finding.
- **URL building (app.js:75, 111, 171).** Every value is passed through `encodeURIComponent`. Server error text is shown with `textContent` (app.js:26).

## The three most important fixes, in plain language

1. **Make students prove who they are.** Right now the site trusts whatever roll number is typed in. A student who knows a classmate's roll number (and roll numbers are easy to guess) can see that classmate's bookings and cancel them. Add a proper login, ideally the college's existing one, so the server knows who is really asking.

2. **Stop one person from booking the whole lab.** Because any made-up roll number in the right format is accepted, one student with a short script could book every seat for the whole week. Check roll numbers against the real student list, and limit how many requests one computer can make. Login (fix 1) solves most of this.

3. **Hide the full booking list from students.** The in-charge page has no login, so anyone can open it and see which student is in which lab and when. Put that page behind a staff login, or show only seat counts there.

The accessibility change itself is safe to merge from a security point of view.
