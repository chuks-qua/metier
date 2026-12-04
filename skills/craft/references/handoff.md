# Handoff

Open when the user asks for the design to be handed to someone else to build, such as `/craft --handoff`. It finishes the picked design as Build would, but in the prototype rather than the app's code, then copies it to `docs/prototypes/<slug>/` with a `README.md` that tells the builder, a person or an agent, what to build and how to check that the build matches.

## When

Work from the candidate `direction.md` names as picked, not an older page of the same thing elsewhere in the project. If nothing is picked, say so and stop. With the first request, note `--handoff` in `log.md` and run the stages as normal up to Build. Later, start at Behaviour if `log.md` has no approved motion plan, otherwise at Build. The Short path has no prototype, so say so. A handoff never changes the app's code.

## Build, System, and Click-through

Run them as normal with the prototype as the deliverable file: copy the picked candidate to `.craft/<slug>/prototype.html` and build there. Build each state sheet as a state of the prototype, `?state=sheet-<component>`, in place of a page under `sheets/`, so one file holds every state. The page pass, audit, tab order, and critic rounds all run on the prototype. A state left out here is one the builder invents.

## Package

Copy into `docs/prototypes/<slug>/` and leave the workspace as it is for the canvas, `--play`, and later rounds. If the folder exists, show the user what it holds and ask before replacing it. On the no-stops path, write `<slug>-2/` and say so.

```
docs/prototypes/<slug>/
  README.md        the brief the builder reads first
  prototype.html   the design, every state at ?state=<name>
  assets/          everything the prototype loads
  walkthrough.json every state and the motion to try
  tokens.json      the design's scale, for the builder's audit
```

Write `walkthrough.json` as `scripts/inspect_page.py walkthrough --help` describes: every state with what it shows, and a motion entry for each row of the motion plan that a click, hover, or focus starts.

Everything else stays in the workspace. The README carries what the builder needs from `log.md` and `content.md`, and the builder captures the prototype beside the build, so stored captures would only go stale. `references/` holds other companies' products, which do not belong in the project's repository.

Make it **self-contained**: copy everything the prototype loads into `assets/` and link it by relative path, web fonts included unless their licence forbids it, in which case keep the link and say so in the README. It then opens the same in any checkout and stays the agreed design after the app's styles change.

Prove the package is whole. Run `scripts/inspect_page.py walkthrough --plan docs/prototypes/<slug>/walkthrough.json --out .craft/<slug>/shots/package`; the output goes to the workspace because its reports record local paths. The package is whole when the summary shows no blocked requests, missing files, motion with no animation, or failures, and each capture matches the workspace capture of the same state and width.

## README

Write it for a builder who has never seen craft, in this order:

1. **What it is.** The screen or flow, who uses it to do what (`## Job`), the date it was picked, and where it goes in the app when known.
2. **Matching the design.** The block below.
3. **Hierarchy.** The main action, what the user needs on arrival, and what sits behind a menu or on another screen.
4. **Behaviour and motion.** Each interaction, and the motion plan from `log.md`.
5. **Sample content and shortcuts.** What is made up (`content.md`) and what is faked (`## Shortcuts`), so the builder wires real data and behaviour there.
6. **Departures.** Every `[system rule proposed]` and `[one-off]` from `log.md`, so the builder extends the app's components on purpose rather than bending the design to fit them.
7. **Open questions.** Every remaining `[assumption]` and open defect.

Builders, agents most of all, drift while they build: spacing tightens, sizes round off, a state goes missing, an existing component replaces the drawn one. The block guards against that:

```markdown
## Matching the design

Check your build against the prototype after each section, and once more across every state when it is finished.

1. Before coding, walk through `prototype.html`: open every state in `walkthrough.json` at its widths, at `prototype.html?state=<name>`, and try each motion. Capture each state for step 3. With craft installed, `scripts/inspect_page.py walkthrough --plan walkthrough.json --out <scratch folder>` captures every state and a frame strip of each motion. Map each part to an app component. Where one looks different and the difference is not under Departures, match the prototype and note it for your hand-back.
2. Take sizes, colours, spacing, radii, and shadows from `tokens.json` and the prototype's CSS. Use captures to judge, never to measure.
3. After each section, capture your build in each state it shows at the same widths, and put each capture beside the prototype's from step 1. Reach states however the app allows: a route, test data, a story, or clicks. List every difference in layout, type size, weight, and line height, spacing, colour, borders and shadows, icons, and words. Fix each, or write why it stays. Captures are scratch files: delete them when you're done. Only your written notes go in the hand-back.
4. When the build is finished, capture every state at every width again and compare each with the prototype's, because a later section can shift an earlier one. Done when this final pass finds no difference that is not allowed below or explained in your hand-back.

Allowed: real data in place of sample content, and the app's wording where Sample content marks the prototype's words as placeholders. Anything else is drift.

With craft installed, `scripts/inspect_page.py audit --url <page> --tokens tokens.json` lists values in your build that are off this design's scale.
```

## Handoff

Run the Handoff stage as normal and name the package's path in it. A later agent finds the package only if something points to it, so if the project's `AGENTS.md` or `CLAUDE.md` does not mention `docs/prototypes/`, propose this line for it, or a new `AGENTS.md` holding it when the project has neither: "Designs ready to build are in `docs/prototypes/<name>/`. Read the folder's README.md before building one."
