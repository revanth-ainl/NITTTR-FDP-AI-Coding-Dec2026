# NEON ARENA: backup build for demo C (one-shot prompt)

Built from the "C. One-shot prompt" in `02_Demo-Prompts.md`.

## How to open

1. Double-click `index.html` and open it in **Google Chrome**. No server, build step or npm is needed.
2. **You need internet access.** Three.js is loaded from a CDN, pinned to `https://unpkg.com/three@0.170.0/build/three.module.js`.
   Without internet the Start button stays on "Loading…". After about 10 seconds a red message at the bottom says the CDN could not be reached.
3. Click **Start** or press **Enter**.

Files: `index.html` (markup plus all game code in one inline `<script type="module">`) and `style.css`. There are no images or audio files. Everything is generated with Three.js geometry, canvas textures and the Web Audio API.

## Controls

| Key | Action |
|---|---|
| W / ↑, S / ↓ | Move forward / back |
| A / ←, D / → | Turn left / right |
| Q / E | Strafe left / right |
| Space (hold) | Shoot |
| R | Reload (also reloads automatically when you fire with an empty magazine) |
| Esc or P | Pause / resume |
| M | Mute / unmute |
| Click the arena | Optional mouse-look: the mouse aims, left-click shoots, A/D strafe instead of turn |

Pressing Esc while the mouse is captured releases the mouse and pauses the game. After Resume, click the arena again to recapture it.

## Feature checklist (against the prompt)

| Spec item | Status |
|---|---|
| Runs by double-clicking index.html, no server/build | Done (tested over `file://` in headless Chrome) |
| Three.js from CDN via import map, all JS in an inline module, separate style.css | Done (Three.js r170 pinned) |
| No external image/audio files | Done |
| Smooth frame rate | Done as far as I could test: about 35 fps in headless Chrome with **software** rendering (SwiftShader), so a real GPU should be much faster. Pixel ratio capped at 1.5, no shadows, pooled effects |
| Landing screen: title, tagline, How to play, difficulty, best score (localStorage), Start | Done |
| HUD: player HP, enemy HP, ammo + reload indicator, kills vs deaths, round timer, crosshair, hit marker, red damage flash | Done (plus a low-HP pulse and the enemy's AI state label) |
| Pause overlay (Esc/P) with Resume and Quit to menu | Done (also pauses automatically if the tab is hidden) |
| End screen: Victory/Defeat, accuracy %, damage dealt, time, Play again, Menu | Done (plus K:D, shots hit, difficulty, score and "new best") |
| WASD/arrows move/turn, Space shoot, R reload, optional mouse-look | Done |
| Enclosed neon arena: walls, pillars, low cover; collisions for player and enemy; fog and coloured lights | Done |
| Visible weapon bottom-right with recoil and muzzle flash | Done (drawn in a separate pass so it never clips into walls) |
| Hitscan with visible tracers, sparks on impact | Done (player and robot) |
| Multi-part robot (legs/body/head/gun), glowing eyes, floating health bar | Done (animated walk cycle, flashes when hit) |
| AI: patrol → chase on line of sight → strafe and shoot → retreat to cover when low → recover | Done (A* pathfinding on a grid; cover spots are chosen out of the player's line of sight; repairs with green sparks) |
| Difficulty changes reaction time, accuracy, speed, health | Done (also fire rate, damage and turn speed) |
| 2 health + 1 ammo pickup, respawn after 15 s, rotating and glowing | Done |
| Minimap: walls, player with facing, enemy, pickups | Done |
| First to 3 kills; respawn at opposite ends with a 2-second countdown | Done (the ends swap each round) |
| Sounds: shot, enemy shot, hit, reload, pickup, countdown beeps, victory and defeat stingers | Done (plus explosion, hurt, empty click, ricochet and repair; enemy shots are stereo-panned) |

## Decisions made (the prompt said "don't ask, decide")

- **Minimap and weapon are both "bottom-right".** The minimap sits in the corner and the weapon sits right of centre, so they do not overlap.
- **A/D turn by default, and strafe only when the mouse is captured.** Keyboard-only players can still turn, and Q/E always strafe.
- **Hitscan for both sides.** The robot's hit chance depends on difficulty, distance and whether you are moving, so strafing helps.
- **Score** = kills×1000 + damage + accuracy bonus + time bonus for a win, multiplied by difficulty (×1 / ×1.5 / ×2). The best score is kept in `localStorage` (`neonArena.best`).
- **Headshots do double damage.** Health and ammo pickups are only used when you need them.
- **The HUD shows the robot's AI state** (PATROL / HUNTING / ENGAGING / RETREAT / REPAIRING) so the audience can see the AI at work.

## Presenter tips

- **Check the internet before the session.** Open the file once so Chrome caches Three.js.
- Normal difficulty is good for a live demo. Easy is safest if you want to win on screen, and Hard really does beat you.
- What to show: shoot the robot until its bar turns yellow. The label switches to **RETREAT**, it runs behind a pillar, and then shows **REPAIRING** with green sparks. Point at the minimap's red dot while it hides.
- Pickups: the green crosses are on the far left and right walls, and the yellow ammo crate is in the centre.
- Sound starts after you click Start (Chrome's autoplay rule). Press **M** if the room audio is a problem.
- To reset the best score: DevTools → Application → Local Storage → delete the `neonArena.*` keys.

## Verification done for this backup

- `node --check` on the extracted module script: no syntax errors.
- Headless Chrome (new headless, SwiftShader WebGL) loading the real `index.html` over `file://`: no console errors or exceptions.
- I used a temporary test copy with a debug hook, kept outside this folder, to script a full match. It covered menu, start, countdown, movement, firing, hit detection, reload, robot engage, forced low HP → retreat → repairing → back to chase, robot kill, round 2 with spawns swapped, pause/resume, health pickup, player death, victory screen, best-score save, and return to the menu.
- A 45-second hands-off AI test on Hard: the robot found and killed a stationary player twice with no stuck pathing.
- Blocked the CDN (simulating no internet): the error message appears as intended.
- **Not verified:** actual sound output (headless has no speakers; all sound calls ran without errors), mouse capture / mouse-look (pointer lock cannot be tested headless), and the frame rate on a real laptop GPU.
