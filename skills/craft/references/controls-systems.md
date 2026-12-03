# Controls and design systems

Open this when you choose how an action appears on screen, when you reach for a component from the project's system, and when you first read an existing codebase. Each section starts with what to look for, then why.

## Reading an existing codebase's design language

Do this before you design inside an existing app. No authoritative method exists; these are practitioner methods.

Look for: what the app actually ships, not only what its system claims.

- Inventory components from the code. Find the library imports, and the look-alike components that skip the library. Rank them by how often each is used and read the most-used first (practitioner audit guide).
- Inventory values. Extract colours, spacing, and type sizes, and map each to a token. A custom value that recurs hints at a missing scale step. A one-off hints at drift (practitioner token audit).
- Search for hardcoded values that bypass tokens (same sources).
- Compare three sources: what the system defines, what designers use, and what ships (EightShapes, search result only).
- Check written guidance such as `AGENTS.md` or a design doc against the code, to find undocumented tokens and drift.
- Write a short list of the differences you found, each with evidence and a disposition: keep, evolve, or retire.
- When the code has a component for a control, start from its most common variant as the house form. Record which variant you chose and why. (Inference, not sourced.)

## Choosing a control's form

Look for: the action's importance on this screen and how often people use it. Those two decide its form. Rank the actions from the hierarchy step first, then give each one a form.

| The action is | Form | Source |
|---|---|---|
| The main action of the page or section | Primary (filled) button. One per view where possible, placed last in its group. | Primer |
| Another real action | Default button | Atlassian |
| Cancel or dismiss beside a primary | Subtle (tertiary) button | Atlassian |
| Low priority, or inline in text | Invisible, text, or link style | Primer |
| Universal and familiar (search, close, home, print) | Icon-only, with an accessible name | NN/g |
| Rare, or one of a related set | Menu item, in a menu with a predictable label | NN/g, Microsoft |
| The final step of a destructive, irreversible action | Danger button | Atlassian |

- Importance is relative to context. The same action can drop a level on a screen where something else matters more. Several primaries together weaken the hierarchy (Primer). Polaris warns that too many filled buttons in one card degrade it.
- Order toolbar commands by importance so the most important stay visible as space shrinks (Microsoft).
- A command that appears on many screens keeps the same place on each (Microsoft).

## Icons versus labels

Look for: a visible text label beside every icon unless the icon is truly universal.

- Label icons by default. Few icons are universal; home, print, and search are the main exceptions. Even for standard icons a label is often safer (NN/g).
- Navigation icons need labels most (NN/g).
- Keep labels visible. Hover-only labels add effort and fail on touch (NN/g).
- In a toolbar, reserve icon-only buttons for familiar actions such as search, close, edit, and delete. Primary actions get a visible label (Singapore Government Design System).
- In a command bar, labels beside icons stay visible; labels below need the bar opened. Keep labels to one word (Microsoft).
- Give icon-only controls an accessible name. Colour alone must not carry meaning (Primer).
- Keep navigation visible on desktop. Hidden navigation behind a menu icon was used far less than visible navigation in NN/g's study, and NN/g advises against it on desktop.

## Menus and progressive disclosure

Look for: frequent needs shown up front, rare ones behind a trigger whose label predicts what is inside.

- Show everything users often need up front; hide the rare (NN/g).
- Keep disclosure shallow. Deep nesting tests poorly (NN/g).
- Make the way to hidden items obvious. Label the trigger so people can predict its contents (NN/g).
- Choose what to hide from usage data plus observation. Analytics alone can mislead (NN/g).
- Put less important items in an overflow menu, knowing that a bare "More" button hides what it holds (Apple HIG, snippet).
- Group related commands into one menu, such as Reply, Reply All, and Forward under Respond (Microsoft).

## Destructive actions

Look for: friction that matches how bad and how reversible the outcome is.

- Prefer undo. Go to great lengths to provide it (NN/g).
- Scale friction to severity: undo for reversible, low-cost actions; a confirmation dialog for medium severity; typed confirmation for high severity. Group the riskiest actions in a danger zone (Smashing Magazine, Ponamariov).
- Confirm only serious or irreversible actions. Frequent dialogs train people to click through (NN/g).
- Label confirm buttons with the outcome ("Delete file", "Keep file"), not Yes and No, and avoid a default Yes (NN/g).
- Use the danger style for the final confirmation (Atlassian). Where a destructive action repeats down a long list, use the default style so the page does not fill with red (GitLab, snippet).
- Destructive menu items use red text and ask for confirmation (Apple HIG, snippet).
- Keep destructive actions pessimistic; see behaviour-motion.md.

## Working within, extending, or bending the system

The design system is the starting point, not a rulebook. A good designer notices when the system's component looks wrong in context, and modifies it or invents something better. The discipline is in the record, not in obedience.

Look for, in order:

1. **Use the existing component.** Check the system first (Brad Frost; Michel Ferreira).
2. **Stretch it if it fits badly here.** Say what looks wrong in this context and why, tied to the job or the hierarchy. Respect the component's flexibility tier where the system names one: locked, adaptable within bounds, or owned by the product (Ferreira).
3. **Invent when nothing fits.** Classify it first: a one-off that serves this product, or a component that would serve many (Frost's "snowflake" versus system component). When the right answer is unclear, prototype it before changing the system (Ferreira).

Record every departure in the decision log, with:

- what the system gives, and what you did instead;
- the reason, tied to the job or the hierarchy;
- a before-and-after screenshot (Ferreira's dialect document);
- a disposition: **proposed system rule** if the need recurs, or **one-off** if it serves this screen only. Track one-offs so they can be promoted later (Frost). When the same variant shows up in several places, propose it for the system (Ferreira).

Unchanged system values need no reason beyond "inherited from the system". Every departure is listed at handoff. Practitioners also suggest an owner and an expiry for each exception (FitGap, blog), and making the approved path faster than a local override, since people pick the faster one (Figr, vendor blog).

## Sources

- Primer, Button guidelines: https://primer.style/product/components/button/guidelines and accessibility: https://primer.style/product/components/button/accessibility
- Atlassian Forge, Button: https://developer.atlassian.com/platform/forge/ui-kit-2/button
- GitLab design system, Button: https://design.gitlab.com/components/button
- Shopify Polaris (legacy), Common actions: https://polaris-react.shopify.com/patterns/common-actions/overview
- Microsoft, Command bar: https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar
- NN/g, Icon usability: https://www.nngroup.com/articles/icon-usability/
- NN/g, Hamburger menus and hidden navigation: https://www.nngroup.com/articles/hamburger-menus/
- NN/g, Progressive disclosure (Jakob Nielsen, 2006; URL not recorded in the research notes)
- NN/g, Confirmation dialogs: https://www.nngroup.com/articles/confirmation-dialog/
- Singapore Government Design System, Icon button: https://designsystem.tech.gov.sg/components/icon-button
- Apple HIG, Menus: https://developer.apple.com/design/human-interface-guidelines/menus
- Smashing Magazine, Managing dangerous actions: https://www.smashingmagazine.com/2024/09/how-manage-dangerous-actions-user-interfaces
- Brad Frost, A design system governance process: https://bradfrost.com/blog/post/a-design-system-governance-process/
- Michel Ferreira, Design dialects: breaking the rules, not the system (A List Apart, 2025; URL not recorded in the research notes)
- FitGap, Aligning UX requirements to a design system: https://us.fitgap.com/stack-guides/align-ux-requirements-to-your-design-system-to-eliminate-one-off-ui-decisions
- Figr, Design system governance: https://figr.design/blog/design-system-governance
- EightShapes, Contributions to design systems: https://eightshapes.com/articles/contributions-to-design-systems/ and token taxonomy: https://medium.com/eightshapes-llc/reimagining-a-token-taxonomy-462d35b2b033
- Design system consistency audit: https://21st.dev/blog/design-system-consistency-audit
- Design token audit: https://tessl.io/registry/skills/github/Owl-Listener/designer-skills/design-token-audit
