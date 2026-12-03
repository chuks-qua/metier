# Behaviour, states, and motion

Open this at the behaviour stage, before hi-fi, and again when you critique motion. Decide what each interaction does and every state it can reach first. Then decide which changes move and how. Write both down as a motion plan the builder and the critic can check.

Almost everything here is a practitioner rule of thumb. Durations and curves belong in the project's motion tokens; this file says what to look for.

## Deciding behaviour

Look for: for each user action, what the user sees on success, on failure, and while waiting.

- Make gesture feedback follow the gesture's meaning. A sheet revealed from the top should not dismiss sideways (Apple HIG).
- Let lightweight overlays open mid-gesture. Make destructive dismissals wait for the gesture to end (Rauno Freiberg).
- Keep a drag alive when the pointer drifts off the control (Rauno Freiberg).
- Decide optimistic or pessimistic per action. Go optimistic when rollback is trivial. Stay pessimistic when a rollback would jar (developer write-ups; no design-system guidance found).
- When you go optimistic, keep the previous data, and report any rollback in a message that does not block (TanStack Query).
- Keep destructive actions pessimistic. An optimistic delete can make users think data is gone (developer blog).

## State checklist

Look for: a drawn or written answer for every state below on every data-driven screen. A missing state is where builders guess (Figma; Miro).

- **Empty, first use.** Say what the area is for and how to fill it, with one action. Use in-context cues, not a forced tutorial (NN/g).
- **Empty, no results.** Say what was searched and offer a way out. Never show "no records" while data is still loading (NN/g).
- **Loading.** Scale the feedback to the wait. A wait too short to notice needs only the result. A noticeable wait needs a sign that work is happening. A long wait needs progress and a visible way to stop (NN/g, from long-standing HCI research).
- **Loading indicator.** NN/g suggests skeletons for full-page loads, a spinner for one module, and a progress bar for uploads and long waits. The claim that skeletons feel faster is contested: NN/g gives no data, and a reported study found the reverse.
- **Partial.** Show what has loaded and mark what is pending. No source found; plan it anyway.
- **Error.** Show it near its source. Match its weight to its impact: a banner or toast for minor, a modal for severe. Never signal it by colour or animation alone (NN/g).
- **Error copy.** Say what happened, why, and how to fix it. Keep the user's input so they can edit it. Do not blame the user. Do not flag a field the user has not reached yet (NN/g).
- **Success.** Confirm where the user is looking, briefly and precisely (Apple HIG).
- **Offline.** Say it is offline, whether it is temporary, and offer retry (secondary summary).
- **Total failure.** Say so plainly and offer retry (NN/g).
- **Interactive states.** Rest, hover, pressed, focus, disabled, and loading for each control. Focus, disabled, loading, and error are the ones handoffs most often skip (Miro).
- **Real content.** Plan for long text, truncation, and the user's font-size setting (Figma). Try the longest realistic name, title, and number. Decide what wraps and what truncates. Where text truncates, decide how the user reads the rest.
- **Large text.** At the user's larger text settings the layout should reflow: side-by-side items stack and rows grow (Apple). Check that nothing clips or overlaps.
- **Permissions and overflowing lists.** No source found in the research. Plan them where the screen has them.

## When to animate, and when not

Look for: a reason for each motion, tied to feedback, orientation, attention, or cause and effect. Motion with no reason goes.

- Animate cause and effect. The response should start so soon after the action that it reads as caused by it (NN/g, limited evidence).
- Use motion sparingly. It draws attention, which is its benefit and its cost (NN/g). Val Head lists feedback, orientation, attention, causality, and brand personality as its purposes.
- Animate by frequency. A rare moment can carry motion. An action done many times a day should not (Emil Kowalski).
- Leave keyboard-initiated actions unanimated; they feel slow and disconnected (Emil Kowalski). Rauno felt faster after removing motion from core keyboard interactions; the macOS app switcher never animates.
- Keep frequent hover effects static (Emil Kowalski). Show context menus with no motion (Rauno Freiberg).
- Tooltips open after a short delay. Once one is open, its neighbours open with no delay and no animation (Emil Kowalski).
- Never hold focus moves, screen-reader announcements, errors, or confirmations until a motion ends (Atlassian).
- Let people cancel motion. Nobody should wait for an animation, least of all a repeated one (Apple HIG).

## Motion craft: what to look for

Ground motion in what the interface needs, not in film principles. Issara Willenskomer rejects Disney's animation principles for UI in favour of his own set; treat Disney-derived advice as contested.

**Timing.** Long enough to follow, short enough not to wait for. Product UI motion stays brief; marketing pages are the exception (Emil Kowalski). Exits are shorter and quieter than entrances (Atlassian). Longer travel or a larger surface change gets a longer duration (Material). Read the actual values from the project's tokens.

**Easing.** Entrances ease out, exits ease in, in-place changes ease in and out (Atlassian). Ease-out reads as fast and responsive. A slower, softer curve can be a deliberate choice for an elegant feel, as in Sonner (Emil Kowalski). A drawer can borrow the platform sheet's curve so it feels native (Emil Kowalski, one case).

**Springs.** Describe a spring by mass, stiffness, and damping, not duration. Use springs for movement, not colour or opacity. More friction gives smooth motion without bounce (Josh Comeau). Springs need JavaScript in most browsers; CSS `linear()` is a partial alternative.

**Interruption.** A motion should retarget mid-flight when the user changes their mind. A CSS transition can retarget this way (Emil Kowalski). Some system transitions cannot be interrupted and feel less responsive for it (Rauno Freiberg). A gesture should reverse mid-swipe to cancel (Rauno Freiberg). A fast flick should close a drawer even over a short distance (Emil Kowalski).

**Performance.** Animate transform and opacity, not width, height, or position offsets (Emil Kowalski; Atlassian). Watch for jank in long lists: in one case, driving a transform through a CSS variable lagged and setting `transform` directly fixed it (Emil Kowalski).

## Reduced motion and accessibility

Look for: a reduced-motion version of every motion in the plan, and every state readable with motion off.

- Respect `prefers-reduced-motion`. Swap a bounce for a fade, or remove the motion (Emil Kowalski). Replace spins and multi-axis movement with a fade or a colour change (Apple).
- WCAG 2.3.3 (AAA) covers motion started by interaction; essential motion is exempt. Techniques: the CSS media query (C39) and the same query in JavaScript (SCR40) (W3C).
- Never make motion the only carrier of important information. Pair it with text, sound, or haptics (Apple HIG). Success, error, and focus must read with motion off (Dehn design system, secondary).

## Writing the motion plan

Look for: one line per motion event that a builder can implement and a critic can check against frame strips.

Write each event as: **trigger**, **element and property**, **duration token**, **easing token**, **interruption rule**, **reduced-motion version**, and **reason** (Atlassian; Dehn requires duration and easing). Name tokens by when to use them, and keep raw durations and curves out of component code (JM Family design system, secondary). Give each interactive state its own duration and easing (synthesis, not a published rule).

Example shape, with placeholders for the project's tokens:

| Trigger | Element, property | Duration | Easing | Interruption | Reduced motion | Reason |
|---|---|---|---|---|---|---|
| Click "Filters" | Panel, transform and opacity | `<enter token>` | `<enter easing>` | Retargets if closed mid-open | Fade only | Shows where the panel came from |
| Press Escape | Panel | none | none | n/a | same | Keyboard action, no motion |

A critic checks each row: the frames show the motion the row describes, nothing moves that has no row, and the reduced-motion capture matches its column.

## Sources

- Emil Kowalski, You don't need animations: https://emilkowal.ski/ui/you-dont-need-animations
- Emil Kowalski, Great animations: https://emilkowal.ski/ui/great-animations
- Emil Kowalski, Building a drawer component: https://emilkowal.ski/ui/building-a-drawer-component
- Rauno Freiberg, Invisible details of interaction design: https://rauno.me/craft/interaction-design
- Apple HIG, Motion: https://developer.apple.com/design/human-interface-guidelines/motion
- Apple, Reduced motion evaluation criteria: https://developer.apple.com/help/app-store-connect/manage-app-accessibility/reduced-motion-evaluation-criteria
- Apple HIG, Layout: https://developer.apple.com/design/human-interface-guidelines/layout
- Atlassian, Applying motion: https://atlassian.design/foundations/motion/applying-motion
- Material (legacy), Duration and easing: https://m1.material.io/motion/duration-easing.html
- Josh Comeau, A friendly introduction to spring physics: https://joshwcomeau.com/animation/a-friendly-introduction-to-spring-physics/
- NN/g: Empty states https://www.nngroup.com/articles/empty-state-interface-design/ ; Response time limits https://www.nngroup.com/articles/response-times-3-important-limits/ ; Skeleton screens https://www.nngroup.com/articles/skeleton-screens/ ; Error messages https://www.nngroup.com/articles/error-message-guidelines/ ; Animation usability https://www.nngroup.com/articles/animation-usability/ ; Animation purpose https://www.nngroup.com/articles/animation-purpose-ux/
- Val Head, Designing Interface Animation: https://rosenfeldmedia.com/books/designing-interface-animation/
- W3C, Understanding animation from interactions: https://w3c.github.io/wcag/understanding/animation-from-interactions.html
- TanStack Query, Optimistic updates: https://mintlify.com/TanStack/query/guides/optimistic-updates
- Pessimistic UI for destructive actions: https://dev.to/137foundry/why-pessimistic-ui-is-still-the-right-call-for-destructive-actions-447j
- JM Family design system, Motion: https://webgency.github.io/design-system/foundations/motion
- Figma, Designer's handbook for developer handoff: https://www.figma.com/blog/the-designers-handbook-for-developer-handoff/
- Miro, Design handoff: https://miro.com/prototyping/design-hand-off/
