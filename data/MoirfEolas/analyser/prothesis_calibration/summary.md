# h-/t-prothesis calibration

## h: 923 real prothesis words, 135 not prothesis

| rule | real kept | not-prothesis rejected | balanced accuracy |
|---|---|---|---|
| old: bare > full | 78% | 96% | 87% |
| bare>=full or (bare>=1 and bare>=0.05*full) | 87% | 93% | 90% |
| bare>=full or (bare>=1 and bare>=0.1*full) | 87% | 93% | 90% |
| bare>=full or (bare>=1 and bare>=0.25*full) | 87% | 94% | 91% |
| bare>=full or (bare>=1 and bare>=0.5*full) | 85% | 94% | 90% |
| bare>=full or (bare>=1 and bare>=1.0*full) | 83% | 95% | 89% |
| bare>=full or (bare>=2 and bare>=0.05*full) | 82% | 94% | 88% |
| bare>=full or (bare>=2 and bare>=0.1*full) | 82% | 94% | 88% |
| bare>=full or (bare>=2 and bare>=0.25*full) | 82% | 95% | 88% |
| bare>=full or (bare>=2 and bare>=0.5*full) | 81% | 95% | 88% |
| bare>=full or (bare>=2 and bare>=1.0*full) | 79% | 95% | 87% |
| bare>=full or (bare>=3 and bare>=0.05*full) | 81% | 95% | 88% |
| bare>=full or (bare>=3 and bare>=0.1*full) | 81% | 95% | 88% |
| bare>=full or (bare>=3 and bare>=0.25*full) | 81% | 95% | 88% |
| bare>=full or (bare>=3 and bare>=0.5*full) | 80% | 95% | 87% |
| bare>=full or (bare>=3 and bare>=1.0*full) | 79% | 95% | 87% |
| bare>=full or (bare>=5 and bare>=0.05*full) | 80% | 96% | 88% |
| bare>=full or (bare>=5 and bare>=0.1*full) | 80% | 96% | 88% |
| bare>=full or (bare>=5 and bare>=0.25*full) | 80% | 96% | 88% |
| bare>=full or (bare>=5 and bare>=0.5*full) | 79% | 96% | 87% |
| bare>=full or (bare>=5 and bare>=1.0*full) | 78% | 96% | 87% |

Best balanced accuracy: **bare>=full or (bare>=1 and bare>=0.25*full)** (keeps 87% of real, rejects 94% of non-prothesis).

## t: 3 real prothesis words, 1,166 not prothesis

| rule | real kept | not-prothesis rejected | balanced accuracy |
|---|---|---|---|
| old: bare > full | 67% | 97% | 82% |
| bare>=full or (bare>=1 and bare>=0.05*full) | 67% | 94% | 80% |
| bare>=full or (bare>=1 and bare>=0.1*full) | 67% | 95% | 81% |
| bare>=full or (bare>=1 and bare>=0.25*full) | 67% | 95% | 81% |
| bare>=full or (bare>=1 and bare>=0.5*full) | 67% | 96% | 81% |
| bare>=full or (bare>=1 and bare>=1.0*full) | 67% | 96% | 81% |
| bare>=full or (bare>=2 and bare>=0.05*full) | 67% | 95% | 81% |
| bare>=full or (bare>=2 and bare>=0.1*full) | 67% | 96% | 81% |
| bare>=full or (bare>=2 and bare>=0.25*full) | 67% | 96% | 81% |
| bare>=full or (bare>=2 and bare>=0.5*full) | 67% | 96% | 82% |
| bare>=full or (bare>=2 and bare>=1.0*full) | 67% | 97% | 82% |
| bare>=full or (bare>=3 and bare>=0.05*full) | 67% | 96% | 81% |
| bare>=full or (bare>=3 and bare>=0.1*full) | 67% | 96% | 81% |
| bare>=full or (bare>=3 and bare>=0.25*full) | 67% | 96% | 81% |
| bare>=full or (bare>=3 and bare>=0.5*full) | 67% | 96% | 82% |
| bare>=full or (bare>=3 and bare>=1.0*full) | 67% | 97% | 82% |
| bare>=full or (bare>=5 and bare>=0.05*full) | 67% | 96% | 81% |
| bare>=full or (bare>=5 and bare>=0.1*full) | 67% | 96% | 81% |
| bare>=full or (bare>=5 and bare>=0.25*full) | 67% | 96% | 81% |
| bare>=full or (bare>=5 and bare>=0.5*full) | 67% | 96% | 82% |
| bare>=full or (bare>=5 and bare>=1.0*full) | 67% | 97% | 82% |

Best balanced accuracy: **old: bare > full** (keeps 67% of real, rejects 97% of non-prothesis).

## ts: 165 real prothesis words, 0 not prothesis

| rule | real kept | not-prothesis rejected | balanced accuracy |
|---|---|---|---|
| old: bare > full | 70% | - | - |
| bare>=full or (bare>=1 and bare>=0.05*full) | 82% | - | - |
| bare>=full or (bare>=1 and bare>=0.1*full) | 82% | - | - |
| bare>=full or (bare>=1 and bare>=0.25*full) | 81% | - | - |
| bare>=full or (bare>=1 and bare>=0.5*full) | 81% | - | - |
| bare>=full or (bare>=1 and bare>=1.0*full) | 76% | - | - |
| bare>=full or (bare>=2 and bare>=0.05*full) | 76% | - | - |
| bare>=full or (bare>=2 and bare>=0.1*full) | 76% | - | - |
| bare>=full or (bare>=2 and bare>=0.25*full) | 76% | - | - |
| bare>=full or (bare>=2 and bare>=0.5*full) | 75% | - | - |
| bare>=full or (bare>=2 and bare>=1.0*full) | 72% | - | - |
| bare>=full or (bare>=3 and bare>=0.05*full) | 73% | - | - |
| bare>=full or (bare>=3 and bare>=0.1*full) | 73% | - | - |
| bare>=full or (bare>=3 and bare>=0.25*full) | 73% | - | - |
| bare>=full or (bare>=3 and bare>=0.5*full) | 73% | - | - |
| bare>=full or (bare>=3 and bare>=1.0*full) | 70% | - | - |
| bare>=full or (bare>=5 and bare>=0.05*full) | 73% | - | - |
| bare>=full or (bare>=5 and bare>=0.1*full) | 73% | - | - |
| bare>=full or (bare>=5 and bare>=0.25*full) | 73% | - | - |
| bare>=full or (bare>=5 and bare>=0.5*full) | 73% | - | - |
| bare>=full or (bare>=5 and bare>=1.0*full) | 70% | - | - |

