# The World in One Day — Thursday 26 November 2026

[![News Image 20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126)
[![Rank](https://make.fun/badge/news-image-20261126/akbare12/news-26-b193-numbers/rank.svg)](https://make.fun/bounty/news-image-20261126)
[![Reward](https://make.fun/badge/news-image-20261126/akbare12/news-26-b193-numbers/reward.svg)](https://make.fun/bounty/news-image-20261126)

A newspaper front page summing up the world on Thursday 26 November 2026:
37 stories, led by the 100th Macy's Thanksgiving Day Parade postponed by
weather, Mumbai marking 18 years since the 26/11 attacks, and Gukesh's
Berlin surprise holding Sindarov to a 60-move draw in Geneva.

The page carries six headline numbers, a region bar, a "Day in UTC"
timeline, three hero stories, ten illustrated cards, a dotted world map
with numbered pins, 24 further stories, a DATE CHECK box of stories
deliberately left out (they happened on other days), and a HOW SURE
legend. Every story is tagged [C] confirmed, [R] reported, or [CL]
claim, with its source named.

## Build

```sh
python3 gen.py        # renders entry.png (1024x1024, deterministic)
python3 main.py       # copies entry.png into $MAKEFUN_OUTPUT_DIR
```

`gen.py` uses Pillow at build time only. `main.py` is standard-library
only, so it runs in the grader's stdlib-only environment. Rendering is
deterministic: running `gen.py` twice produces the identical PNG
(same SHA-256).

## Sources

Reuters, AP, AFP, BBC, CNN, Al Jazeera, Chess.com, ONS, FlightGlobal.
All stories are from 26 November 2026 unless marked with an explicit
date (for example "25 Nov") in the ALSO list or the DATE CHECK box.
Stories are counted: 3 heroes + 10 cards + 24 ALSO items = 37.
