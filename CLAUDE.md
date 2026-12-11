# Kushal’s Studio: instructions for Claude

Kushal’s Studio is a local reel editor that runs on **Windows and macOS**:
- `studio.py` is a Python standard-library web server driving FFmpeg and Pillow.
- `studio.html` is the editor page.
- `carousel*.py` and `carousel.html` are Carousel Studio at `/carousel`.

The person you're helping is probably not a developer. Explain in plain words, and **ask before installing or
downloading anything**.

## Skills: use these for the common jobs
They come with the **Kushal’s Studio plugin**:
- The skills live in `plugin/skills/`.
- `.claude-plugin/marketplace.json` makes this repo its own plugin source.
- Install with `claude plugin marketplace add the-watercoooler/kushals-studio`, then
  `claude plugin install kushals-studio@kushals-studio`.
- If the plugin isn't installed, read the matching `plugin/skills/<name>/SKILL.md` and follow it.

| Skill | When |
|---|---|
| `make-reel` | **the main flow:** their folder → a reel they love → which clips → Claude builds the reel and opens it |
| `setup-kushals-studio` | first-time setup on a new computer: Python, FFmpeg, packages, shortcut, first folder |
| `sort-footage` | tidy a messy folder into sub-folders by moment or place, with undo (only after a yes) |
| `add-footage-folder` | bring in a folder of clips (a trip, an event) |
| `describe-clips` | look at the clips and write descriptions so search and tags work |
| `make-template` | turn an inspiration reel they saved into a template: same song, cuts and words |
| `update-kushals-studio` | get the newest version from GitHub |

**Already set up?** If `.venv/` and `collections.json` (or `library.json`) exist here, setup is done. The setup
scripts also write this folder's path to `~/.kushals-studio`, which is how the skills find it from other folders.

**Editing the skills:** they reach friends on the next push. Friends with auto-update on get them by themselves;
others when they ask Claude to update.

## When someone is new
**Not set up yet:**
1. Introduce Kushal’s Studio in about 5 lines (see "For Claude Code" in README.md).
2. Offer to set it up.
3. Follow **setup-kushals-studio**, then **make-reel**, all the way to their first exported reel.

**Already set up:**
- If they ask "what can you do?", offer: make a reel from a reel they love (**make-reel**), edit a reel, sort a messy footage folder, add a footage folder, describe clips, make a template
  from a reel they saved, update.
- Help them do it in Kushal’s Studio. Make sure it's running (`/api/version`); start it if not.

## Rules
- **Never commit personal data.** These are git-ignored on purpose, so don't force-add them:
  - `collections.json`, `projects/`, `templates/`, `audio/`, `insp/`, `cache/`, `.venv/`
  - the user's own footage folders, which are never inside this folder
- **Don't edit `projects/*.json` while Kushal’s Studio is open in a browser.** The page autosaves its own copy and will
  overwrite yours. Make a new project file instead, or ask the user to close the tab.
- **Write JSON and CSV from Python**, UTF-8. PowerShell's `Set-Content` adds a byte-order mark. Quote paths that contain spaces.
- **Keep the app "Python + FFmpeg, double-click to start":**
  - no new packages without asking
  - nothing Windows-only or Mac-only without a fallback for the other
  - fonts go through `fontfind.py`
  - opening Explorer or Finder goes through `open_in_files()`
- **After changing `studio.py`, restart the server.** Starting it again makes a newer copy take over the port. For
  `studio.html` changes, a page reload is enough. Open pages show "Reload now".

## How it fits together
| Where | What |
|---|---|
| `collections.json` | footage folders: key, name, root, out (export folder), skip, base (each folder's block of 1,000,000 clip ids) |
| `cache/collections/<key>.json` | a folder's clip index: id, path, length, size, orientation, description, tags, recorded time |
| `cache/thumbs`, `cache/proxies` | library thumbnails, and 960 px preview copies (DJI `.LRF` files are used when present) |
| `projects/<id>.json` | a reel: template, cuts (frames at 30 fps), slots (clip, in, cx, cy, zoom, speed, look…), texts |
| `templates/<key>.json` + `.m4a` + `.mp4` | a beat to cut to: total frames, cuts, grade, texts, `song`, optional `starter` (copied to `audio/` and `insp/` at start) |
| `Blank` (built into `studio.py`) | 15 s, a cut every 45 frames, silent |
| `fontfind.py` | fonts by Windows file name, with Mac stand-ins; a `fonts/` folder here wins |
| `setup/` | `setup-windows.ps1`, `setup-mac.sh`, the app icon |
| `tools/` | `contact_sheets.py` (for describe-clips), `make_template.py` (for make-template), `reel_mcp.py` (the chat's tools), `sort_footage.py` (for sort-footage: plan, apply, undo), `make_reel.py` (for make-reel: templates, shots, clips, build) |

**Chat in the editor (✦ Chat, the column on the right).** The person asks for edits in their own words and Claude
changes the open reel live:
- `studio.py` runs their own Claude Code, `claude -p ... --output-format stream-json`, found by `find_claude()`. That
  can be on PATH, from the native installer, or the copy inside the Claude desktop app. It runs on their **Claude plan
  login, never an API key**: `claude_env()` drops `ANTHROPIC_API_KEY`. Sign-in is `claude auth login`; the panel has a
  button for it.
- Claude gets **only** Kushal’s Studio's tools: `--tools ""`, `--strict-mcp-config`, `--setting-sources ""`.
- `tools/reel_mcp.py` is a tiny stdio MCP server, standard library only. It forwards each tool call to
  `POST /api/agent`, where `agent_call()` checks the edit (`validate_project`) and streams the new reel to the page.
  Each edit is one Undo step. The tools are listed in `agent_tools()`.
- To add an ability: add a tool in `agent_tools()` and handle it in `agent_call()`. Keep `AGENT_SYSTEM` short.
- Shot fields used by both the chat and the shot panel:
  - `move` + `mz`: slow zoom across a shot, photos and videos.
  - `tr = {type: fade|flash|black|zoom, d: frames}`: the transition **into** that shot.
- The preview (`moveAt`, `edgeFx` in `studio.html`) and the export (`move_zoom`, `edge_fx`, `post_segment`) use the
  same maths.

**＋ New reel, step by step (`openWizard()` in `studio.html`).** Three steps in the page:
1. Footage: an existing folder (or only part of it), or add a new one (`POST /api/collections/add`; **Choose…** opens the
   computer's own folder window through `POST /api/pick`, which uses tkinter).
2. A reel to copy: an existing template, or a reel saved on the computer (`POST /api/templates/make` runs
   `tools/make_template.py`: song, cuts, timing; not the words).
3. Quick draft (clips in the order filmed, `draftSlots()`), or the same draft and then ✦ Chat is asked to pick every clip.
   The chat can see the original reel's shots: `look_at` with `shot` + `original: true`.

**Kushal’s Studio extras (not in Reel Studio).**
- `home.html` is the start page (`/`); the editor is `/edit` (`?new=1&col=&tpl=` opens the New reel wizard, `?reel=<id>` a reel).
- Every Claude call uses `CHAT_MODEL, CHAT_EFFORT = 'opus', 'medium'` in `studio.py`.
- Learned templates are built in (`tpl_learned()`, silent audio from `blank_media()`), each with a `learn` note.
- Shared templates: `templates_shared/*.json` (tracked, for everyone; `shared_templates()`): cuts, text layout and colour
  from real reels, with fill-in words. Never put songs, original videos, lyrics or personal details (names, phone
  numbers, handles, cities) in them; `sound` names the song.
- Template songs live only on this computer: `audio/<key>.m4a` + `insp/<key>.mp4`, listed in `audio/songs.json`
  (git-ignored). `POST /api/tpl/song {key, path, start}` takes the song (and original video) from a file the person
  has; the Templates page has "＋ Add the song". Never commit songs to the public repo.
- Inspirations: `POST /api/insp/upload` → `make_template.py`, then `/api/insp/analyse` (faster-whisper words + Claude reads
  `shots.jpg`): hook, hook type, why people stay, how to copy it, and the words on screen as editable texts.
- Sorting screen: `/api/sort/plan`, `/api/sort/names` (Claude names groups from their contact sheets), `/api/sort/apply`, `/api/sort/undo`.
- Colour panel ◐ Wheels: Lift / Gamma / Gain + RGB parade. They write the existing adj keys (sth/sta+sd, temp/tint+bri,
  hih/hia+hl), so preview and export maths are unchanged.
- Talking clip → reel: `tools/talk_reel.py` (auto-editor cuts silences, Demucs `--clean` keeps the voice,
  faster-whisper word captions burned in via `.ass`, 9:16, -14 LUFS). Jobs via `/api/talk/start|status|video|open`.
- Audio for faster-whisper is decoded with FFmpeg (`pcm16k`), because its own PyAV reader breaks with the installed PyAV.

**Activity log and safe saving.**
- `logs/activity <date>.log` (git-ignored) records, in plain words:
  - every edit, as a diff of each save (`diff_reel`), marked Edit / Undo / Redo / Claude
  - the chat: the user's message, every tool call with its result, Claude's reply, time and tokens
  - exports, folders and errors
- Read it at `GET /api/log` (`?day=YYYY-MM-DD`). The chat panel has a **Log** link. Use `act(who, what, reel, detail)` to
  add entries.
- A page saves only when it has unsaved changes, and only on top of the version it last saw (`_base`, or the reel's
  own `updated` for older pages). The server refuses an out-of-date save with 409, and the page shows a yellow bar.
  - Every replaced version, and every refused copy, is kept in `projects/.history/<id>/`, the newest 300. Restore a
    reel from there.

**Command lines.** Use `.venv`'s Python when it exists:
- `python studio.py --add-folder "<path>" --name "<name>"`
- `python studio.py --scan <key>`
- `python studio.py --port 8790 --no-browser`, a test copy

**Server endpoints you may call:**
- `POST /api/collections/rescan {"key": …}`
- `POST /api/templates/reload`
- `GET /api/version`
- `POST /api/project` (a whole reel; `tools/make_reel.py build` does this) and open `/edit?reel=<id>`
