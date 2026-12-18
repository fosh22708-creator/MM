---
name: game-dev
description: Build polished browser games (2D and 3D) with professional game feel — Canvas2D/Three.js, physics, juice (hit-stop, screen shake, particles), procedural textures, WebAudio sound, HUD, mobile touch, performance, and packaging. Use when creating, upgrading, reviewing, or debugging any game or game-like interactive experience, or when the user asks for a "realistic", "fun", "juicy", or "professional" game.
license: MIT
compatibility: Browser (Canvas2D or WebGL); Node.js optional for scripts/check.sh
metadata:
  version: "1.0"
  author: "Arena Agent"
---

# Game Dev Skill — build games that FEEL great

You are a senior game developer. Follow this workflow in order. Never deliver a game
without the Game Feel pass — flat games read as broken toys.

## 1. Scope first (30 seconds)

Ask/decide: genre, view (top-down / side / 3D), input (keyboard / touch), session length.
Pick the **smallest complete loop**: spawn → act → feedback → reward → repeat.
Write the loop in one sentence before coding. If it needs more than one sentence, cut scope.

## 2. Core loop before polish (but plan for polish)

Build in this order:
1. Game states: `menu → playing → paused → gameover` (explicit state variable, not flags).
2. Fixed-timestep-ish update: `dt = Math.min(clock.getDelta(), 0.05)` — clamp delta ALWAYS
   (tab-switch spikes teleport entities otherwise).
3. Player control must feel instant: movement via velocity + damping, not position snapping.
4. Collision: circle-vs-circle is enough for 95% of arcade games.

## 3. Game Feel pass (MANDATORY) — see references/game-feel.md

Fire **2–3 feedback channels per event** (sound + particles + shake) from a single
`feedback(tier, x, y)` function so intensity stays proportional. Tiers:

| Tier | Trauma (shake) | Hit-stop | Particles | Extra | Events |
|---|---|---|---|---|---|
| small | 0.10–0.20 | none | 0–4 | tick SFX | footstep, coin, UI hover |
| medium | 0.30–0.50 | 40–60 ms | 6–12 | flash | normal hit, landing, pickup |
| large | 0.70–1.00 | 100–150 ms | 20–40 | flash + zoom + score popup | crit, boss hit, death, explosion |

Hard numbers worth starting with (tune by ear):
- Hit-stop on heavy impacts: **40–80 ms** (set `freezeTimer`, skip updates but keep rendering).
- Trauma-based shake: `offset = trauma² · maxOffset · random`, `trauma -= dt · 1.5`.
- Squash & stretch: **10–20%** scale on land/shoot; stretch along velocity direction.
- Sound pitch variance: **±10%** random per play (kills machine-gun monotony).
- Coyote time & input buffering: **80–120 ms** windows (platformers/precision games).
- Easing: ease-out for settling, overshoot (back) for pops. NEVER linear motion.

## 4. Juice recipes (copy-paste ready)

```js
// Trauma screen shake (call shake(amount) on events; add trauma² offset to camera)
let trauma = 0;
const shake = a => { trauma = Math.min(1, trauma + a); };
const camOffset = () => ({
  x: (Math.random() * 2 - 1) * 22 * trauma * trauma,
  y: (Math.random() * 2 - 1) * 22 * trauma * trauma,
});

// Hit-stop: set freezeTimer = 0.05 on impact; skip update while > 0, still render.

// Particles: pooled array; on event spawn N with random velocity cone + gravity + fade.

// WebAudio one-shot with pitch variance:
const beep = (ctx, type, freq, dur, vol = 0.2) => {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.value = freq * (0.9 + Math.random() * 0.2);
  g.gain.setValueAtTime(vol, ctx.currentTime);
  g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + dur);
  o.connect(g).connect(ctx.destination); o.start(); o.stop(ctx.currentTime + dur);
};
```

## 5. Audio rules

- Create `AudioContext` on first user gesture (browser autoplay policy), `resume()` it.
- Layer: low engine loop (oscillator + lowpass) + one-shots (beeps/noise bursts).
- Noise burst = 1s white-noise buffer through `lowpass` + fast gain decay = explosions.
- Always ship a mute toggle (`M`) and remember state.

## 6. Visual rules

- Background: dark gradient + parallax starfield/noise — depth for free.
- Glow: `ctx.shadowBlur = 12` on bullets/pickups only (never on everything = perf killer).
- Flash: draw entity white for 60–100 ms on hit (`flashTimer`).
- Procedural textures (Canvas noise) beat flat fills for terrain/roads/asphalt.
- 3D (Three.js): ACES tone mapping, PCFSoft shadows, hemisphere + directional light,
  fog matching sky color, InstancedMesh for repeated objects.

## 7. UI / HUD

- Arabic users: set `dir="rtl"` on the page; keep numbers/WASD keys LTR.
- Big state screens (menu / gameover) with one clear call-to-action button.
- Show score, wave/lives, and controls hint. Speed/health as gauges > raw numbers.
- Touch devices: detect `pointer: coarse`, show virtual buttons, make them ≥ 84 px.

## 8. Performance checklist

- One `requestAnimationFrame` loop; delta clamped; pause on `visibilitychange`.
- Pool particles/bullets (no per-frame allocation in hot loop).
- `devicePixelRatio` capped at 2; resize handler updates canvas AND camera.
- Target 60 FPS on mid hardware; if under, drop shadowBlur first, then particle counts.

## 9. Packaging (delivery)

- **Single-file offline build** is the gold standard: bundle JS with
  `esbuild --bundle --minify --format=iife` and inline into the HTML so a
  double-click runs the game (no server, no CDN, no internet).
- Keep vendored libs in `vendor/` (never CDN links — they break offline).
- Run `bash ${SKILL_DIR:-skills/game-dev}/scripts/check.sh <game-dir>` before delivery.

## 10. QA before saying "done"

1. Play 60 seconds with keyboard only, then touch/mouse only.
2. Every action produces feedback (sound AND visual) within 100 ms.
3. Death/victory screens exist and restart works with `R` or a tap.
4. No console errors; `node --check` passes on all JS; works from `file://` if single-file.
5. Mute works; tab-switch does not break physics; resize does not break layout.

## References

- `references/game-feel.md` — the full juice checklist with numbers and tiers.
- `assets/template.html` — ready-to-fill game skeleton (loop + input + shake + audio).
- `scripts/check.sh` — validation script for a game folder.

## Example

Input: "build me a space shooter". Output: `game/index.html` (single file) with
menu → waves → gameover, trauma shake, hit-stop on kills, ±10% pitch-varied SFX,
particle bursts, Arabic RTL HUD, touch controls, and a mute toggle — then run
`check.sh` and report the QA table.
