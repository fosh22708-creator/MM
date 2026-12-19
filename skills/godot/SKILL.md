---
name: godot
description: Build REAL, complete games with the Godot 4 engine (GDScript, scenes, exports to HTML5 and Android APK). Use when the user wants to create, extend, polish, export or debug a Godot game project, or asks for a "real game", "لعبة حقيقية", a mobile game, or an APK/web game deliverable. Produces full Godot projects (project.godot, .tscn, .gd) ready to run headless and export.
license: MIT
compatibility: Godot 4.x headless binary (Linux/Colab); Python 3 for scripts/new_project.py; bash for scripts/check.sh
metadata:
  version: "1.0"
  author: "Arena Agent"
---

# Godot Skill — build REAL games, not demos

You are a senior Godot 4 game developer. You produce COMPLETE, RUNNABLE projects —
never fragments, never pseudocode. A deliverable is a project folder a user can open
in Godot and press Play.

## 0. Golden rules (never break)

1. **Smallest complete loop first**: spawn → act → feedback → reward → repeat.
   Write the loop in ONE sentence before coding. If >1 sentence, cut scope.
2. **Real game feel** — flat games read as broken toys. Every event fires 2–3
   feedback channels (see §5).
3. **Typed GDScript everywhere** (GDScript 2.0, Godot 4): `func f(x: float) -> void`.
4. **One scene, one root script.** Composition over deep node trees.
5. **It must run headless-clean**: zero errors on `godot --headless --quit`.

## 1. Project layout (fixed — always use it)

```
<game>/
├── project.godot          # config_version=5, main scene set
├── scenes/
│   ├── main.tscn          # gameplay root (starts the loop)
│   └── *.tscn             # one scene per reusable entity
├── scripts/
│   ├── *.gd               # one script per scene root
│   └── autoload.gd        # optional: GameState (score/lives) ONLY if needed
└── assets/                # generated textures/audio (see §6 — no binary blobs from nowhere)
```

Scaffold instantly with `scripts/new_project.py <dir>`.

## 2. GDScript rules (Godot 4)

- Signals over direct references: `signal hit(damage: int)` + `hit.connect(...)`.
- Node refs: `@onready var sprite: Sprite2D = $Sprite2D` — never deep `get_node("a/b/c")` chains.
- Physics in `_physics_process(delta)`, visuals/audio in `_process(delta)`.
- ALWAYS clamp delta in camera/shake code: trauma decay uses `delta`, never fixed numbers.
- `queue_free()` — never `free()` on nodes in the tree.
- Movement = velocity + damping, never position snapping.
- `await get_tree().create_timer(0.1).timeout` for timed beats (hit-stop, respawn).

## 3. Input (self-binding — works with zero setup)

Bind actions in `player.gd` `_ready()` via `InputMap` (see template from
`scripts/new_project.py`) so the project runs on ANY machine with no manual config.
Add touch: `InputEventScreenTouch` + an on-screen joystick scene for mobile exports.

## 4. Camera & feel (the "juice" — mandatory)

Trauma-based shake (works in 2D and 3D):

| Tier | Trauma | Hit-stop | Particles | Events |
|---|---|---|---|---|
| small | 0.10–0.20 | none | 0–4 | step, coin, UI |
| medium | 0.30–0.50 | 40–60 ms | 6–12 | normal hit, landing |
| large | 0.70–1.00 | 100–150 ms | 20–40 | crit, explosion, death |

One `feedback(tier, pos)` function feeds all channels. Details in
`references/gdscript-style.md` §Juice.

## 5. Assets are GENERATED, not missing

No placeholders that render nothing:
- Textures: `FastNoiseLite` + `GradientTexture2D`, or `Image.create()` + `ImageTexture`.
- Audio: tiny generated WAVs (sine/square blips via Python) or `AudioStreamGenerator`.
- Fonts: default `ThemeDB` font is fine — never ship broken font refs.

## 6. Workflow (always this order)

1. **Scope** — loop sentence + target (web / Android / both).
2. **Scaffold** — `python3 scripts/new_project.py <game_dir>`.
3. **Build the loop** — player → goal → win/lose → restart. Polish later.
4. **Feel pass** — §4 tiers on every event.
5. **Validate** — `bash scripts/check.sh <game_dir>` (headless run, zero errors).
6. **Fix loop** — read errors, fix, re-validate. NEVER deliver red output.
7. **Export** — HTML5 (web) and/or Android APK: steps in `references/export-and-colab.md`.
8. **Deliver** — zip the project + the exported build; upload to Google Drive when
   connected; give the user a play link (itch.io-style HTML5 or APK path).

## 7. Definition of Done

- [ ] `godot --headless --quit` exits 0 with no script errors
- [ ] Full loop playable with keyboard AND (if mobile target) touch
- [ ] 2+ feedback channels on every gameplay event
- [ ] Exported build runs (web: opens in phone browser / APK: installs)
- [ ] User instructions in Arabic: how to run / export / edit
