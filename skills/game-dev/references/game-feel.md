# Game Feel & Juice — reference checklist

> Condensed from current game-feel research (hit-stop 40–80 ms, trauma shake tiers,
> squash 10–20%, pitch variance ±10%, coyote/input-buffer 80–120 ms).
> Full checklist: apply tiers via ONE `feedback(tier, x, y)` function so the whole
> game stays proportional.

## The three pillars

| Pillar | Meaning | Breaks as |
|---|---|---|
| Real-time control | Avatar does what you intend, when you intend | Input lag, momentum fighting the player |
| Simulated space | Weight, collision, physics you can intuit | Floaty jumps, clipping, no mass |
| Polish | Feedback and exaggeration on top | Silent impacts, dead motion |

## Feedback tiers (fire 2–3 channels per event)

| Tier | Trauma | Hit-stop | Particles | Extra | Example |
|---|---|---|---|---|---|
| small | 0.10–0.20 | none | 0–4 | tick SFX | footstep, coin, UI hover |
| medium | 0.30–0.50 | 0.04–0.06 s | 6–12 | flash | normal hit, landing, pickup |
| large | 0.70–1.00 | 0.10–0.15 s | 20–40 | flash, zoom, number | crit, boss, death, explosion |

## Forgiveness windows (precision games)

- **Coyote time**: jump still works 80–120 ms after leaving a ledge.
- **Input buffering**: a press is remembered 80–120 ms and fires when valid.
- Keep both under ~150 ms — forgiving, not sloppy.

## Motion rules

- Ease everything: ease-out to settle, overshoot (back) for pops, ease-in only for anticipation.
- Squash 10–20% on impact; stretch along velocity on launch.
- Shake scales with the event: a pistol ≠ a rocket. Trauma² makes big hits feel huge.
- Hit-stop decides what freezes: timers/tweens freeze; shake decay and UI use real time.

## Sound rules

- Pitch variance ±10% per play. Layer low loops (engine) + one-shots (hits).
- Noise burst + lowpass = explosion. Short square blip = laser/coin.
- Silent actions make even great animation feel hollow.

## Classic mistakes (never do)

1. Adding juice before fixing controls — polish cannot save input lag.
2. Linear motion everywhere — reads cheap and robotic.
3. Shake and flash on EVERYTHING — constant vibration stops reading as meaningful.
4. One feedback channel only (just sound or just particles).
5. No hit-stop on heavy impacts — weight comes from the micro-pause.

## 10-Minute Juice Sprint (rescue a flat game)

1. Add trauma shake on hit/death (2 min).
2. Add hit-stop 50 ms on impact (2 min).
3. One particle burst at contact point (3 min).
4. One layered sound per event with ±10% pitch (3 min).
Result: flat starts feeling alive. Then tune numbers by ear.
