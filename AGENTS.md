

## UI changes and release evidence

Apply to new screens, mockups, styling, navigation, forms, charts and changes to existing interactions. Preserve existing release checks.

1. Identify the user's task, primary action and affected states. Read nearby instructions, design docs, tokens and components. Inspect the current screen first. Reuse real brand assets and established controls. Remove duplicate information and avoid extra containers, explanations and taps.
2. Route work to available capabilities. For Figma sources use design-to-code and Code Connect where mapped. For charts use chart guidance, clear units, accessible labels and non-color cues. For major redesigns inspect relevant Mobbin flows when accessible. Record the actual reference and decision. If unavailable, disclose the gap and use a verified product reference. Never claim unseen references.
3. Render and inspect the changed flow with browser or device tools at 320, 390, 768, 1024, 1440 and 1920 CSS pixels on web. Compare the same task and data side by side across mobile web, iOS and Android when those targets exist. Preserve native navigation, back behavior, keyboard and safe areas. Distinguish emulation from device tests.
4. Check first-screen hierarchy, wrapping, overflow, sticky controls at scroll boundaries, visible keyboard focus, accessible names, contrast, tap targets and zoom. Complete the main task and verify relevant loading, empty, denied, failed, retry and confirmed success states. Test saved data after reload where applicable. Fix defects and repeat. Add regression coverage for recurring failures.
5. Review rendered results separately from implementation. Keep sensitive data out of evidence. Never mark an untested flow verified. If blocked, identify the missing check and hold UI release. Record durable decisions in the closest relevant design doc or component test.

For UI pull requests put each of these labels on its own line followed by concrete results. Include a screenshot or recording link accessible to reviewers. The automated check validates evidence format only. Reviewers must inspect the evidence and confirm it matches the current revision.

- Task and reference:
- Viewports and findings:
- Keyboard and accessibility:
- Interaction and recovery:
- Visual evidence:
- Regression checks:

For a change matching UI file patterns with no user-visible impact, document the reason on a line beginning with "No UI impact:" for reviewer verification.

## Automated visual review

Run UI review on every PR. Inspect the visual-review artifact (before, after, white pixels on the diff mask and report.json). Expand .github/visual.json for changed routes using isolated local data. Default coverage is the configured entry screens only. External browser requests are blocked. The gate flags new horizontal overflow, clipped controls, broken local images, blank pages, changed dimensions, over 0.2% changed pixels or over 12% in a roughly 64px tile, with channel tolerance 28. Existing DOM defects are reported separately.

Fix regressions. For an intentional change, document the reason, review the exact image pair and have an independent reviewer verify its report token in a separate base-branch approval PR for .github/visual-approvals.txt, one per line. Remove obsolete tokens. Never auto-approve. DOM failures cannot be waived by a token. Preserve the evidence job name.
 
