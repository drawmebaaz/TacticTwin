# TacticTwin v0.7 — Interface research and design review

**Scope:** Replace the generic dark SaaS-style v0.6 shell with a distinct, practical local football analysis workstation. No change to model weights, pass ranking, world simulation, YOLO settings, input/output formats, or Python APIs was required.

## 1. What was wrong with the original v0.6 presentation

The preceding design had all the usual highly repeated patterns of synthetic SaaS work: dark navy-on-navy surfaces; lime gradients and glows; a large hero with generic motivational copy; repeated equal-size feature cards; many badges; a decorative rotated pitch and floating labels. While visually coherent, it made a specialised analyst workflow feel generic and marketing-first. It also gave technical options comparable visual weight to the primary upload action.

## 2. Specific research and references

- **Nielsen Norman Group — Good Visual Design, Explained:** use a clear grid, deliberate hierarchy, intentional colour, and consistent spacing. https://www.nngroup.com/articles/good-visual-design/
- **NN/g — Aesthetic and Minimalist Design:** maximise the signal-to-noise ratio and omit irrelevant or rarely needed decorative elements. https://www.nngroup.com/articles/aesthetic-minimalist-design/
- **NN/g — Progressive Disclosure:** expose the common path first and place advanced settings behind an optional disclosure control. https://www.nngroup.com/articles/progressive-disclosure/
- **NN/g — Complex Application Design:** reduce clutter without hiding capabilities; preserve access to the data and analytical context. https://www.nngroup.com/articles/complex-application-design/
- **IBM Carbon — Data Table Guidelines:** make dense comparable information scannable, structured, and consistently aligned. https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines
- **W3C — WCAG 2.2:** visible focus, readable contrast, keyboard operability, and clear system-status feedback. https://www.w3.org/TR/WCAG22/
- **Hudl Sportscode:** a relevant product reference for making football video and analysis timeline the central objects rather than decorative hero artwork. https://www.hudl.com/products/sportscode/tiers
- **OpenAI — Designing delightful frontends with GPT-5.4:** a modern articulation of the generic-card-grid and repeated-card problem. The app should show the real work, not a marketing page. https://developers.openai.com/blog/designing-delightful-frontends-with-gpt-5.4

No source is claimed to prove that one aesthetic objectively *cannot look AI-generated*. This is a subjective judgement; the redesign applies grounded, widely used interface principles.

## 3. Applied design decisions

| Before | After | Rationale |
|---|---|---|
| Dark neon SaaS dashboard | Warm off-white paper and restrained pitch green | Give the data a neutral workspace; reserve green for football context and the main action. |
| Gradient hero with floating interface cards | A compact, properly proportioned sample pitch alongside one main call to action | Use a meaningful visual anchor rather than decoration. |
| Three unrelated feature cards | A compact indexed workflow list | Show the real tasks with fewer containers and more visual continuity. |
| Technical settings all equally prominent | Normal settings plus a native optional *Model & hardware settings* disclosure | Quicker first-run understanding; preserve advanced controls. |
| Many equal-weight panels | Pitch first, pass options second, what-if tools in a quieter side rail | Put the match situation ahead of model controls. |
| Synthetic dashboard marketing language | Analyst-oriented task verbs (“Analyze a match clip”, “Passing options”) | Be specific; lower ambiguity. |
| Bright lime used as a universal highlight | Deep green for controls, pale/amber for team and warning data | Accent colour carries meaning rather than ornament. |
| Shadows and decorative badges everywhere | Hairline dividers, flat surfaces and carefully placed borders | Reduce visual noise. |

## 4. Design system

- **Primary font:** local Segoe UI family for efficient Windows text rendering, with Georgia italic only as the distinctive display accent. No network font dependency.
- **Canvas:** `#f6f6f2`; **surface:** `#ffffff`; **text:** `#202a26`; **action green:** `#235943`; **line:** `#d8dfd6`.
- **Corner radius:** 3–5 px for utilitarian tools instead of repeated bubble/pill shapes.
- **Information density:** generous in high-level navigation; compact where data density is useful (tracking controls, pass rows).
- **Interactions:** plain accessible HTML buttons, native `details/summary`, keyboard focus outlines, reduced-motion stylesheet.
- **Responsive:** collapse nav to a mobile menu, stack primary columns, avoid horizontal overflow at 390 px.

## 5. Functionality intentionally preserved

Drag-and-drop video upload; YOLO model/device/profile/frame controls; calibration JSON; progress, annotated video and CSV downloads; dataset selection and frame controls; clickable player map; passing scores; what-if pass simulation; counterfactual movement; hardware diagnostics; local-only API; no Node installation.

### Additional quality-of-life improvements

- `aria-current="page"` updates with navigation.
- UI document title reflects the selected tool.
- Progress bar exposes `aria-valuenow`.
- Error toast switches to an accessible alert role.
- The options footer clarifies that rank combines a threat/turnover heuristic, not just raw completion score.
- The advanced model/compute controls have a native keyboard-accessible disclosure.

## 6. Verification and limitations

- Original **79 regression tests** plus **4 new design/accessibility tests** passed locally (83 in total).
- Actual Chromium render screenshots inspected at desktop 1440 px and mobile 390 px.
- Separate Chromium exercise used mocked HTTP responses backed by actual sample API results to test navigation, options loading, simulated pass display, file input activation, advanced settings and mobile menu. No browser JavaScript errors were recorded in that mocked run.
- The offline browser screenshot harness uses local static HTML plus realistic API fixtures because the container browser restricts loopback navigation. This is not a complete live end-to-end Windows browser test.
- Python/CUDA processing speed has **not** been re-benchmarked: the updated deliverable is UI-focused and preserves the v0.6 processing pipeline.
- Tactical output is still scientific hypothesis generation, not validated real-world counterfactual prediction.

## 7. Independent user-testing tasks worth trying

Ask a first-time user (1) to upload and analyze a 10-second clip, (2) to find the current ball carrier, (3) to compare two passes, and (4) to locate why a result cannot be used as a calibrated probability. Record completion, confusion, and errors. The current redesign has not yet been evaluated in a human usability study.
