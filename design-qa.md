# Design QA — Turnaround Mayor redesign

## Evidence

- Source visual truth: `/Users/haochenlian/.codex/generated_images/019f5c8a-0873-7cf3-8fd6-150f993ce6b7/exec-bf7ca976-2e23-4735-aa9d-02ae6ce5497f.png`
- Final desktop implementation: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-desktop-v2.png`
- Bright motion redesign: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-bright-motion.png`
- Side-by-side comparison: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-comparison-v2.png`
- Mobile implementation: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-mobile.png`
- Focused implementation evidence:
  - Reference-city benchmark: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-benchmark-legacy.png`
  - Future Scenario builder: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-builder.png`
  - Civic outcomes: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-outcomes.png`
  - Methodology: `/Users/haochenlian/Claudeproduce/turnaround-mayor/design-qa-methodology.png`
- Desktop viewport: 1440 × 1024
- Mobile viewport: 390 × 844
- State: logged out, baseline scenario; additional interaction test used Public Safety 2 coins, Transit 4 coins, Regional growth selected.

## Motion and brightness update

The July 14 update keeps the editorial layout and information hierarchy while replacing the near-black visual treatment with a brighter forest-charcoal palette. The hero now uses a free MotionSites city-and-park video, with the original local industrial image retained as the poster and reduced-motion fallback. A glass scenario panel protects text contrast without hiding the moving city.

## Required fidelity surfaces

- Fonts and typography: Inter and Roboto Mono reproduce the reference's neutral sans-serif and technical labels. Headline weight, line height, three-line wrap, small uppercase labels, and body hierarchy match closely. No truncation was observed.
- Spacing and layout rhythm: navigation, two-column hero, scenario ledger, CTA spacing, trust line, hero height, and three-step strip align with the source. Lower sections use the same container, dividers, and generous vertical rhythm.
- Colors and visual tokens: forest-charcoal background, warm white text, amber accent, brighter muted copy, green upside, and red risk states retain the original civic tone with less visual weight.
- Image quality and asset fidelity: the hero uses the free city motion background selected from `https://motionsites.ai/backgrounds`. The project-local 1672 × 941 industrial-city image remains as a reliable poster/fallback. Phosphor icons replace emoji and remain consistent throughout the page.
- Copy and content: Scranton is the only real reference city for both the Future Scenario and planned Historical Backtest. Ashford, its shared wallet, coin values, and simulated outputs are labeled fictional. The interface explicitly separates user controls from external factors and does not present the current prototype as an official forecast.

## Interaction and responsive checks

- Hero CTA scrolls to the Future Scenario builder.
- Future Scenario, Historical Backtest, Scranton Data, and Methodology navigation controls scroll to the correct sections.
- Budget controls enforce one shared 18-coin wallet. Removing one coin from Public Safety and adding it to Transit changed the visible allocation from 3/3 to 2/4.
- External-condition selection works and the five-year preview appears after submission.
- Methodology department tabs update their mechanism, values, and reference.
- Sign-in dialog opens and closes correctly.
- Mobile viewport has no horizontal overflow; primary actions and scenario content remain readable.
- Browser console contained no error-level messages.
- Production build completed successfully.
- Two screenshots taken 1.4 seconds apart were different, confirming that the hero video is playing.

## Comparison history

### Iteration 1 — blocked

- [P2] The navigation included an amber `Build a Scenario` button that did not exist in the selected visual.
- [P2] Hero copy wrapped too early, reducing the intended vertical rhythm and moving the three-step strip upward.
- [P2] The hero photograph was brighter than the reference, reducing contrast behind the headline and scenario ledger.
- [P3] Sign-in lacked the source's outlined treatment.

Fixes made:

- Removed the unselected navigation CTA.
- Constrained the lede to the reference's three-line width and increased the hero's minimum height.
- Increased the photographic overlay and added restrained text contrast for the scenario ledger.
- Restored the outlined sign-in control.

Post-fix evidence: `design-qa-comparison-v2.png` shows the corrected hierarchy and proportions.

### Iteration 2 — passed

No actionable P0, P1, or P2 mismatch remains. The generated photograph is intentionally not pixel-identical to the concept image, but it matches the subject, crop strategy, tonal direction, and text-safe composition.

### Iteration 3 — brighter motion redesign passed

- Replaced the static first-frame treatment with a free city-and-park motion background.
- Increased media brightness and reduced the dark hero overlay while preserving heading contrast.
- Shifted global backgrounds and cards from black to layered forest-charcoal tones.
- Added restrained arrow motion and a reduced-motion fallback.
- Retested the shared-wallet interaction and five-year preview; no browser errors were recorded.

## Follow-up polish

- [P3] The selected concept contains fictional building lettering; the implementation omits it to avoid embedding misleading or malformed text in the photographic asset.
- [P3] The exact cloud and tower placement differs slightly because the final hero is a dedicated production asset rather than a crop of the concept mock.

## Final result

final result: passed
