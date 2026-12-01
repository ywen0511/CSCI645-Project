# Talk cue cards (4 min 30 s, no Q&A)

Planned 4 min 15 s, which leaves 15 s for slide changes. Keywords only: speak freely, do not read.

## Slide 1  (0:00–0:10)

- Hi, I'm Yan
- one question: where is the object in the giver's hand?

## Slide 2  (0:10–0:50)

- two Franka arms, one bar
- top: fixed grasp model hits the bar end
- bottom: 0.5 s calibration → success
- two failures: collision, drop
- residual RL is the usual fix — when does it help?

## Slide 3  (0:50–1:35)

- training-free: ① estimate (fixed / 0.5 s calibration / tracking)
- ② align ③ hold ④ release gate
- optional PPO residual, ±2 cm, never sees the offset
- four regimes E1–E4, each harder
- controls: tuned constant, input profiles, preregistered tests

## Slide 4  (1:35–2:05)

- gate: giver opens only when the receiver holds
- drops 10 → 0.8 %
- alignment fixes collisions
- together 96.6 %, no drops
- holds in every regime

## Slide 5  (2:05–2:45)

- with drops gone, failures are collisions = wrong estimate
- fixed model collapses past 5 mm
- half-second calibration fixes it: +93 at 15 mm
- matched ablation: the giver reference carries the gain
- slip: tracking +7

## Slide 6  (2:45–3:20)

- weak parent: residual +17, follows the object
- strong parent: no gain over a tuned constant
- it learns a fixed −1 to −2.5 mm shift
- same in E3 and E4

## Slide 7  (3:20–3:55)

- history should infer offset or slip
- all four intervals include zero
- reverse / repeat / constant: same outcome
- fails outside training range, unstable training

## Slide 8  (3:55–4:15)

- knowing where the object is matters most
- estimate, gate, then learn — and beat a constant
- thank you
