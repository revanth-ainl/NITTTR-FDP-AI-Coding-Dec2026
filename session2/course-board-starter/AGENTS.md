# Course Planner Board

## Goal
A small web app where a faculty member plans one course on a Kanban-style board.
Build an MVP only: simple features, polished look.

## Requirements
- One board for one course. The course title at the top can be edited.
- Five columns: Planned, Preparing, Ready, Delivered, Reviewed. Column names can be renamed.
- Each card has a title, a type (Lecture, Lab, Assignment or Quiz) and short notes.
- Drag and drop moves a card to another column and reorders cards within a column.
- Add a card. Delete a card. Nothing else: no login, no search, no archive, no due dates.
- The board is saved in the browser (localStorage), so a page reload keeps all changes.
- On first open, show sample data for the course "Web Technologies (CS-301)": 8 to 10 realistic cards spread across the columns.
- Priority: a clean, calm, professional UI that is easy to read on a projector.

## Technical
- Plain HTML, CSS and JavaScript. No framework, no build step, no npm packages.
- Put the app in `site/`: `index.html`, `styles.css`, `app.js`. Load `app.js` as a classic script, not a module.
- It must work by double-clicking `site/index.html` in Chrome.
- Use the native HTML5 drag and drop API.

## Look and feel
- White background, near-black text, light grey borders (#D9D9D9).
- One accent colour, #1F6FEB, for buttons and focus outlines only.
- System font stack. Generous spacing. Each card shows its type as a small label.

## Way of working
1. Write `PLAN.md`: phases, and for each phase the success criteria as a checklist.
2. Build phase by phase. Tick each item in `PLAN.md` only after you have checked it works.
3. Check the app in a real browser (a headless browser is fine) before you call a phase done.
4. Finish only when every requirement above works. End with a short summary: what you built and how you checked it.

## Coding standards
- Keep it simple: the least code that meets the requirements. No extra features.
- Comments only where the code is not obvious.
- Treat everything the user types as text: set it with `textContent`, never `innerHTML`.
- `README.md` has at most 10 lines: what it is and how to open it.
- IMPORTANT: no emojis anywhere, in code, UI or docs.
