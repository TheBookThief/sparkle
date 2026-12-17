# Research: what actually reduces display-related eye strain

Date: 2026-12-17. Based on web search of reviews/abstracts (full texts not all read); treat as a starting point and revisit with PubMed before big design changes.

## Summary table

| Intervention | Evidence for *eye strain* | Evidence for *sleep/circadian* | Used by Sparkle |
|---|---|---|---|
| Frequent breaks, 20-20-20 | Weak-moderate. No adequately powered RCT of the exact rule; small uncontrolled/quasi studies and a systematic review link frequent breaks to fewer symptoms | n/a | Optional reminders |
| Blinking (rate falls, more incomplete blinks on screens) | Mechanism well supported; a 2024 single-blind RCT of blink exercises improved symptoms and tear film stability | n/a | Blink prompts with break reminders |
| Reduce blue/melanopic light in the evening | **Not supported** for eye strain (Cochrane CD013244, 17 RCTs, low certainty, little/no effect) | Melatonin suppression solid; downstream sleep effects in pooled PSG data are imprecise; 2023 study: melanopic irradiance is what matters | Warm shift + dim at night, framed as sleep/comfort |
| Lower display luminance at night / match ambient | Plausible, widely used; evidence mostly lab-scale | Lower light dose helps | Core feature, including dimming below backlight minimum |
| Dark mode | Mixed; helps in dim rooms, effect tracks luminance (polarity effect vanishes when matched) | n/a | Possible later toggle, not v1 |
| Flicker/PWM, font size, distance | Out of software scope for v1 | | UI tips at most |

## Design implications
1. Do not claim that warm colors "reduce eye strain". Frame warmth/dimming as night comfort and sleep protection.
2. Dimming matters more than hue: aim at total (melanopic) light dose, so night curve should reduce brightness and not only shift color.
3. Breaks/blinking give the best evidence-per-effort ratio; include them in v1.
4. Sensible defaults: day 6500K/100% (as-is), evening ramp from ~20:00, night ~2700-3400K and strongly reduced luminance, never fully red/unusable.

## Sources
- Cochrane review CD013244, blue-light filtering lenses: https://www.cochrane.org/CD013244/ ; summary https://www.unimelb.edu.au/newsroom/news/2023/august/blue-light-blocking-lenses-marketing-claims-unsupported-by-clinical-evidence,-review-finds
- Melanopic irradiance of display light, sleep latency, melatonin: https://pubmed.ncbi.nlm.nih.gov/36854795/
- Cajochen et al. 2022, evening light and PSG sleep (systematic review/meta-analysis): https://journals.sagepub.com/doi/10.1177/14771535221078765
- Evening computer-screen light disrupts sleep/rhythms/attention (Chang-type lab study): https://pubmed.ncbi.nlm.nih.gov/28548897/
- Amber/orange lenses meta-analysis on sleep: https://pmc.ncbi.nlm.nih.gov/articles/PMC10127364/
- Breaks, 20-20-20 test: https://pubmed.ncbi.nlm.nih.gov/35963776/ ; practice pattern https://pubmed.ncbi.nlm.nih.gov/37203083/
- Dark mode / luminance contrast: https://doaj.org/article/d2ef97066b39470bb4cb2ab991b0e401 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC11175232/ ; https://pmc.ncbi.nlm.nih.gov/articles/PMC12027292/ ; https://sreal.ucf.edu/wp-content/uploads/2019/10/Kim2019edm.pdf
