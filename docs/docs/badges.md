<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Badges

Static SVG badges ship in `assets/badges/` and can be regenerated for any claim:

```bash
sixitem badge 500 72.0 70.0 --out six-item.svg
```

| Badge | File |
|---|---|
| ![checked](img/badges/checked.svg) | `checked.svg` |
| ![Impossible](img/badges/impossible.svg) | `impossible.svg` |
| ![Undetermined](img/badges/undetermined.svg) | `undetermined.svg` |
| ![Guaranteed](img/badges/guaranteed.svg) | `guaranteed.svg` |

Embed in a README, linking to the documentation:

```markdown
[![six-item rule: checked](assets/badges/checked.svg)](https://mahmoudsajjadi.github.io/sixitem)
```

Every badge carries its verdict as text, so colour is never the only cue.
