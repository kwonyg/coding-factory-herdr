# Coding Factory

Your agents are factory workers in a neon pixel-art factory, and the boss
watches them from the corner. A 180pt factory strip runs above the terminals.
Every agent in the current space is a worker in a hard hat. Working agents
hammer, drill, weld, type, carry crates or check clipboards on the line.
Blocked agents stop the line under a red beacon. Agents that finish load
crates onto a truck, and idle agents rest in the break room by a broken
vending machine. The sidebar lists your production lines (spaces) and the crew
(agents), sorted by status. The text comes in English or Korean, and you can
pick the language in Settings › Look.

![Coding Factory](preview.png)

## What you see

Left to right:

- **Sidebar (268px, `chrome` #07080f):**
  - **Top:** a strip (46px) with the search/run field.
  - **Header (58px):** "Coding Factory" in neon pink (#ff3df0) over "NEON WORKS · NIGHT SHIFT" in cyan (#38e8ff).
  - **Two resizable lists:**
    - **Lines:** the spaces. Each shows a color or letter mark, its name and its branch. Worktrees are nested under their repo.
    - **Crew:** the agents in four groups: "Line stopped — boss needed" (#ff2a6d), "Working" (#38e8ff), "Shipped — awaiting review" (#7dff8a) and "Break room (vending machine)" (grey, foldable). Each row has a small hard-hat icon tinted by status, the job name, the agent's title and how long ago it changed.
  - **Footer (32px):** the machine picker and the settings button.
- **Work column:** tabs (46px), then the factory strip, then the active tab's panes on a rounded sheet. Files and Changes panels can open on the right.
- **Factory strip (180pt, rounded 11px):** pixel art at 2pt per art pixel, in three zones.
  - **Left (168 art px):**
    - A neon sign, "CODING FACTORY" (pink + cyan).
    - The break room: a vending machine, a bench and a red clock.
  - **Middle:** the production line.
    - **Wall:** wall tiles with vents, windows, a poster of the boss and a furnace.
    - **Line:** a conveyor belt with parts flowing along it, and workers standing in 40-px seats behind it.
    - **Under each worker:** a nameplate with the job name, a context gauge (cyan, then amber at 60% and red at 85%) and the session cost.
  - **Right (168 art px):**
    - A "SHIP" dock sign, a truck and a pile of crates.
    - A green board: "Shipped today N crates" and "Wages $X", the summed cost of the line.
    - The boss in shades with a mood tag: "Boss 😎 Great" and so on.
    - "Spent $X": today's total spend, with a bar.
- **Status board** (amber outline, top of the line): it shows the focused agent's status line: "<space> line · Running", then model, branch, cost and context %. It also shows "N helper(s)" when that agent is running subagents.

## How it behaves

- **working:**
  - **Taking a seat:** a worker walks onto the line and takes a random free seat with a random action: hammer, drill, weld, type, carry or clipboard. The worker keeps the seat and the action until it leaves the line, and gets a new random draw the next time it comes back.
  - **Effort:** at 80% context or more the worker sweats. At 90% or more the action speeds up.
  - **Helpers:** subagents show up as small helper workers next to it.
  - **Coffee:** a drop of 25 points or more in context counts as a compact, and the worker goes for coffee in the break room for 20 s ("☕ compacting").
- **blocked:** the worker stops under a flashing red beacon, the belt stops, the status board says "Line stopped! Boss needed" and the boss turns "😡 Furious".
- **done:** the worker carries a crate to the truck, and a "SHIP" stamp lands on it. The day's shipped count goes up by one, and the truck drives off and comes back.
- **idle:** the worker sits on the bench or drinks a can in the break room. When two or more are resting, they take turns saying a line ("Overtime again…").
- **Hires and quits:**
  - A new agent walks in from the left with a "New hire!" bubble.
  - An agent that goes away leaves with a box under its arm ("I quit 📦").
- **Boss mood:**
  - 😡 Furious if any agent is blocked.
  - 💸 Grumpy once today's spend passes $30.
  - 😰 Nervous if any agent is at 85% context or more.
  - 😎 Great while the line runs.
  - 😴 Bored otherwise.
- **Time of day:**
  - After 19:00 the whole factory gets a purple night tint.
  - After midnight a "NO OVERTIME PAY" banner scrolls under the status board.
- **Clicks:**
  - A worker focuses its pane.
  - In the sidebar, a line selects its space and a crew row focuses its agent.
  - The header button folds the sidebar to a rail of hard hats (option "Sidebar button": fold or hide).
- **Pauses:** the animation stops while you scroll back in the focused pane, and when the window is hidden.

## Built from

- **Layout** `layouts/bernard-factory.json`:
  - The root is a row with:
    - The `sidebar` column: `sidebar-top`, `side-head`, a `sidebar-lists` column holding `spaces` and `roster`, and `sidebar-footer`.
    - The `work` column: `tabs`, `factory-row`, `work-body` with the `sheet` row (`main` tab block and the hidden `panel` stack with `files`/`changes`).
  - Settings: `titlebar: none`, theme `bernard-neon`.
  - Options:
    - `language`: `en` (default) or `ko`.
    - `sidebar_button`: `rail` or `hide`.
    - `space_marks`: `color` or `letter`.
- **Mods:**
  - `bernard-factory`: the factory strip.
  - `bernard-side`, with `props.part`: `header` (title block) or `roster` (crew list).
  - `bernard-lines`, with `props.part`: `top`, `spaces` or `foot`. It is a clone of the shipped `sheet-side` 0.1.21 with relabelled strings.
- **Shipped mods used:** `sheet-tabs`, `sheet-pane`, `files`, `changes`.
- **`herdr` calls:**
  - Reads `agents()`, `spaces()`, `panes()`, `window()` and `layoutOptions()`.
  - Runs `run("pane.focus")` and `run("space.select")`.
  - Calls `hc(["read", <agent>, "--lines", "12"])` every 15 s while visible, to read the agent's status line at the bottom of its terminal (model, branch, cost, context %, "← N agents").
  - Stores the shipped count and today's spend in `localStorage`.
- **Translations:** each mod has an `i18n.js` whose `T()` returns the string table for `layoutOptions().language`, and falls back to English.
- **Art:**
  - The PNGs in `mods/bernard-factory/art/` are generated by `art-src/gen.py` (Python + Pillow), and each is saved at 4× its art size.
  - The sign and the dock text have one image per language (`bg-left-<lang>.png`, `bg-right-<lang>.png`), drawn with a small pixel font for Hangul and Latin capitals.
- **Theme:** `themes/bernard-neon.json` (background #0b0d1a, accent #ff3df0, working #38e8ff, blocked #ff2a6d, done #7dff8a).

## Watch out

- **Privacy:** the factory reads the last 12 lines of each agent's terminal (`hc read`). It only parses the status line and the subagent count. Nothing leaves the machine.
- **Status line:** model, branch, cost and context come from a Claude Code status line of the form `🚀 name │ 🤖 model │ 🌿 branch │ 💰 $cost │ 📊 ctx%`, or from a Codex `/statusline`. Without one, nameplates show only the job name and the boss never gets nervous.
- **Seat positions:** don't put `.transition("left")` on the seat groups. It stuck at the first value in testing. Seats are placed without animation.
- **Two-frame animation:** the actions are two frames, with the top frame blinking through an opacity loop. They are not sprite sheets.
- **Seat count:** depends on the width of the line. Extra workers show as a "+N" tag.
- **Adding a language:**
  - Add a table to all three `i18n.js` files and a choice to the `language` option.
  - For the sign, also add a `gen.py` `ART_TEXT` entry plus glyphs and rerun it.
  - Up to 6 languages fit the option.
- **Theme:** the layout expects the `bernard-neon` theme. Copy `themes/bernard-neon.json` too.

## Done when

- `herdr-app check mods/bernard-factory`, `mods/bernard-side` and `mods/bernard-lines` all pass.
- Switching to the layout shows the factory strip with the "CODING FACTORY" sign, and the sidebar reads "Coding Factory".
- Starting an agent in the space makes a worker walk in. While it works, it takes a seat on the line doing one of the six actions.
- A blocked agent flashes the beacon, stops the belt and makes the boss "Furious".
- An agent that finishes adds one to "Shipped today" and stamps "SHIP".
- Setting Language to 한국어 changes the sign to "코딩공장", the dock to "출고" and all the labels to Korean.
- Clicking a worker focuses its pane.
