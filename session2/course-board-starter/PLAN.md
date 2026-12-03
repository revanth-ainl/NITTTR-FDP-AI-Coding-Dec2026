# Plan: Course Planner Board

Each phase is checked in headless Chrome (file:// URL) before its items are ticked.

## Phase 1: Static layout and sample data
- [x] `site/index.html`, `styles.css`, `app.js` exist; `app.js` loads as a classic script
- [x] Page opens from `file://` in Chrome with no console errors
- [x] Course title "Web Technologies (CS-301)" shows at the top
- [x] Five columns: Planned, Preparing, Ready, Delivered, Reviewed
- [x] 8 to 10 realistic sample cards spread across the columns
- [x] Each card shows its title, a small type label and short notes

## Phase 2: Editing and persistence
- [x] Course title can be edited
- [x] Column names can be renamed
- [x] Add a card (title, type, notes) to a column
- [x] Delete a card
- [x] All changes are saved to localStorage and survive a reload
- [x] User text is set with `textContent`, never `innerHTML`

## Phase 3: Drag and drop
- [x] Native HTML5 drag and drop moves a card to another column
- [x] Drag and drop reorders cards within a column
- [x] A card can be dropped into an empty column
- [x] New order survives a reload

## Phase 4: Look, feel and docs
- [x] White background, near-black text, #D9D9D9 borders, system font
- [x] Accent #1F6FEB only on buttons and focus outlines
- [x] Calm, readable at projector size (screenshot reviewed)
- [x] `README.md` at most 10 lines; no emojis anywhere
