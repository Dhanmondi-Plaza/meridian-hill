

## UI changes and release evidence

Apply to new screens, mockups, styling, navigation, forms, charts and changes to existing interactions. Preserve existing release checks.

1. Identify the user's task, primary action and affected states. Read nearby instructions, design docs, tokens and components. Inspect the current screen first. Reuse real brand assets and established controls. Remove duplicate information and avoid extra containers, explanations and taps.
2. Route work to available capabilities. For Figma sources use design-to-code and Code Connect where mapped. For charts use chart guidance, clear units, accessible labels and non-color cues. For major redesigns inspect relevant Mobbin flows when accessible. Record the actual reference and decision. If unavailable, disclose the gap and use a verified product reference. Never claim unseen references.
3. Render and inspect the changed flow with browser or device tools at 320, 390 and 1440 CSS pixels on web. Compare the same task and data side by side across mobile web, iOS and Android when those targets exist. Preserve native navigation, back behavior, keyboard and safe areas. Distinguish emulation from device tests.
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

Fix regressions. For an intentional change, document the reason, review the exact image pair and copy only its report review token to .github/visual-approvals.txt, one per line. Remove obsolete tokens. Never auto-approve. DOM failures cannot be waived by a token. Preserve the evidence job name.
 

## DesignOS v1

Read .github/designos.json and .github/designos.py before interface work. Prioritize the named task and product character. Remove redundant headings, badges, menus and nested cards. Prefer authentic assets, consistent alignment, readable density, one obvious primary action, native interaction, keyboard access and motion that explains state. For significant redesigns compare evolution, a proven pattern and an original treatment. Inspect real references and record URLs, the useful pattern and its limits. Use Mobbin when available. Do not invent research.

Inspect the visual-review artifact in staging Preview Studio → DesignOS. Look at before and after, diff and independent CLIP suggestions. Correct defects, rerun, and repeat until verified. Do not alter snapshots to obtain a pass. Evaluate motion, emotional fit, tap accuracy and actual task completion separately. Model affinities are uncalibrated prompts for inspection. Never accept on score alone. Record real reviewer choices only. For an intentional pixel change include the exported decisions in .github/design-reviews.json, preserving earlier records, and current visual approvals as required by the existing workflow. A large redesign needs reference evidence and five distinct approaches. Do not submit private screenshots or customer records externally.

The entry point for the shared review is the staging /preview-studio DesignOS panel. Download and extract visual-review from Actions. Select designos.json and all PNGs together. A UI file change with no captured effect needs an affected route or state in the render suite. Check all impacted states, including new routes. The 10% pixel threshold is an automatic redesign trigger, not an exemption for smaller redesigns. Use the Studio feedback library for pairwise decisions. A rejection means edit the source and rerun CI. A preference does not grant deployment permission. Only use synthetic data.
## Creative review v2
Review the creative before/after fields in designos.json. Compare positioning, concrete detail, repetition, visual appetite, task language and conversion reach. Similarities are diagnostic, never conversion estimates. Confirm competing references and verify language variants separately. Preserve action and email paths. Do not publish raw page text or context files.

## Creative exploration
Before committing to a major redesign, compare five working concepts in Preview Studio. Explore premium, editorial, cinematic, interactive 3D and experimental approaches or task-specific equivalents. Use A–E order for directions and prototypes (distinct HTTPS URLs). Record selected (A–E), reason, refinement, verification, motion (including reduced motion) and performance (measured on mobile). Inspect each prototype manually. CI validates the evidence structure only. Never animate sensitive workflows just to pass review.

## Full-page creative evidence
Inspect pageReview before and after in designos.json. Each tile and scrolled media capture has its own ten scores. Mean includes the opening and media views. Keep the original opening score for comparisons. Check motion and keyboard interaction separately. To calibrate Color and Craft, supply .github/design-ratings.json as a list of records with unique reference URL in reference, raw DesignOS scores in model and independent human averages in human (both objects keyed by Color and Craft, range 0–100). Require 12 distinct examples per axis. Leave-one-out error must improve before reporting estimates. No ratings means uncalibrated. Never invent examples or change approval thresholds.
## Design Director · interaction review

For Astra and Codex UI work, start with the existing DesignOS brief and approved project references. Write the single user outcome and identify what carries across states. Favor one clear focal point, aligned type, progressive disclosure and uninterrupted identity. Reuse local motion tokens. Explain where a reference would hurt this specific task.

For history-based expansions use Python 3 and Playwright with Chromium. Run the following on both revisions with different EVIDENCE directories, local fixture data and no credentials. CHROME can override the executable.

    python .github/director.py LOCAL_URL TRIGGER_CSS DESTINATION_CSS TEMP_OVERLAY_CSS [SETUP_SELECTOR]

Use unique actionable selectors. For other interactions adapt the steps, end condition and reduced-motion assertion to the component. Keep sensitive screens out of captures. Inspect the start, moving, open and return images at each width alongside the frame coordinates in report.json. Review recordings separately at normal and slow speed. Look for duplicate subjects, reversals, abrupt handoffs, unreadable intermediate labels and lost context. Repeat on rapid interruption, slow data and pointer input. A missing capture, failed check or unresolved defect means revise and rerun before sign-off. Passing only verifies the measured conditions.

In a separate review pass compare A/B without implementation notes. State the first thing seen, whether the task became easier, the strongest objection and the exact frame or state that supports it. Preserve actual reviewer choices in the existing feedback library with reference, reason, scope and exceptions. Never convert a generated opinion to a human approval.
