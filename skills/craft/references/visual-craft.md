# Visual craft: hierarchy, spacing, type, colour

Open this at the hierarchy stage, while sketching, at hi-fi, and when you write the system. Each section starts with what to look for, then why. The last section lists the lazy-default tells and the check that catches each one.

No controlled study backs any rule here. Most are practitioner rules of thumb or company guidelines; the source is named on each. Treat them as things to look for, not gates. Exact sizes, steps, and ratios belong in the project's tokens, not in your head.

## Hierarchy: decide it before you style it

Look for: a written order of importance for the screen, and one main action, before any visual choice. Then check that the rendered screen shows that order.

- Decide the ranking first, then use contrast, scale, and grouping to express it (NN/g). Styling first and ranking later produces a screen that ranks whatever the styles happened to emphasise.
- Hierarchy comes from contrast with the surroundings, not from hue. Weight and position draw the eye too (NN/g).
- Too much contrast flattens hierarchy: if everything stands out, nothing does (NN/g). NN/g illustrates restraint with small limits on large elements, type sizes, and colours. Read those as a call for few, not as a count to hit.
- Emphasise by quieting the neighbours. Secondary content can sit on the page background with no container (Refactoring UI, via summaries; rule of thumb).
- Use several cues together: weight, colour, position, spacing. Size alone is a weak signal (Refactoring UI, via summaries). Apple orders content top-leading by importance.
- Prefer the value with its unit ("12 left") over a label and a value ("Stock: 12"). Labels are a last resort (Refactoring UI, via summaries; rule of thumb).
- State each fact once, where the user needs it. A figure shown in a tile, again in a sentence, and again in a table row is three things to read for one thing to know. A sentence earns its place only when no label, figure, or position can say the same thing (observed in this skill's trial runs; rule of thumb).
- Remove ink that carries no data (Tufte's data-ink idea). Few calls Tufte's chartjunk definition too loose, so this is a direction, not a law.

## Spacing and layout

Look for: groups you can see without borders, spacing drawn from one scale, and alignment that means something.

- Group by proximity. More space around an item makes it read as separate. Add a border or background only to make a group explicit (NN/g, Apple). Gestalt-based, untested.
- Build all spacing from one scale. Small steps inside a group, medium steps between groups, the largest step only for a real chapter break, never as the default page gap (Vercel).
- Put the gap on the parent, between children, so no stray margin trails the last item. Tie the default gap to the body line height (Every Layout).
- Build layouts from a few primitives that adapt on their own. Treat breakpoints as manual overrides (Every Layout).
- Start with too much space and trim. Adding padding bit by bit gives a design that is "not actively bad but not great" (Refactoring UI, via summaries; rule of thumb).
- Align on purpose. Aligned items read as related; indented items read as subordinate (Apple).
- Give reading prose a narrower column than tables and charts, which can take the full width (Vercel).
- In dense screens, diagnose quantity apart from intensity. A busy page needs removal or reordering. A loud page needs less competing colour, scale, weight, and borders (Vercel).
- Every pixel should encode data or go. Borders, gridlines, fills, and gradients are the usual non-data pixels (Few; rule of thumb).

## Typography

Look for: a few named type roles used everywhere, lines long enough to read comfortably but short enough that the eye keeps its place, and text that survives the user's size settings.

- Use named type roles, not ad hoc sizes. Body is regular, emphasis is scarce, aligned numbers use tabular numerals (Vercel). Material defines role families (display, headline, title, body, label); display is for short, important text.
- Measure line length in characters, and set it in em or ch so the count holds when text scales. A box set in pixels gets fewer characters per line as text grows (webtypography.net). Butterick checks by counting how many alphabets fit on a line. Sources give different ranges, and Viget argues the usual limit lacks web support, so judge by reading: the eye should find the next line without hunting, and short lines should not break the phrase every few words.
- Wider measures need more leading (Butterick; rule of thumb).
- De-emphasise with a lighter colour or a smaller size, not a thinner weight (Refactoring UI, via summaries; rule of thumb).
- Let text scale with the user's setting, and let the layout reflow at large sizes: side-by-side items stack, rows grow (Apple).
- Leave lowercase letter spacing alone (Spiekermann quoting Goudy).

## Colour

Look for: a screen whose hierarchy works before any colour, and colour that marks state, action, or data.

- Start in monochrome and add colour later. Vercel's guideline is "design in monochrome," with colour kept for state, action, or data. Marvel argues for black-and-white first versions so hierarchy and spacing show (practitioner view).
- Colour is never the only cue. Pair it with text, shape, or position for colour-blind users (NN/g, Apple). Avoid red and green as the only status pair (Few).
- In charts, use colour only to separate series or encode state. No gradient except a labelled continuous scale. A good number is not green just because it is good (Vercel).
- Secondary text on a coloured surface takes a tint of the background hue, not plain grey (Refactoring UI, via summaries; rule of thumb).
- Elevation and hierarchy can come from tonal steps of the base colour instead of more hues. Linear cut chrome colour this way and builds its theme from a base, an accent, and a contrast input (Linear; observation).

## Lazy-default tells and how to detect each

Run these on a rendered screenshot and on the stylesheet. Name each hit with its exact place.

1. **Everything emphasised.** Squint or blur the screenshot. If every item pops, nothing does (NN/g).
2. **Even spacing, so nothing groups.** Squint. Related items should blur into one shape and sections should stay apart (NN/g, Refactoring UI).
3. **Size as the only hierarchy tool.** Set every text to one size in your head or in a copy. If the ranking no longer reads, weight, colour, and position are not doing their share (Refactoring UI).
4. **Hierarchy that depends on hue.** View the screen in greyscale. The order of importance should still read, and no text should become unreadable.
5. **Grey text everywhere.** Find grey text on coloured surfaces, and grey that the greyscale view makes hard to read.
6. **Values off the scale.** List every margin, padding, font size, weight, and colour value. Count the distinct ones and map each to a token. Each stray value is either a missing scale step or a mistake (Vercel, Every Layout).
7. **Tiny grey copy to make a dense screen fit.** Find the smallest, lowest-contrast text. Rewrite or remove content before shrinking it (Vercel).
8. **Full-width prose.** Count characters on a rendered line of body text at the widest viewport, and read a paragraph to see whether the eye loses its place (Butterick).
9. **Decorative chrome.** Delete each border, shadow, gradient, and fill in turn. If the screen loses nothing, keep it deleted (Few, Tufte, Linear). A card or panel that holds a group together is structure, not chrome: removing it loses the grouping, and a page with no surfaces reads as flat and unfinished rather than calm.
10. **Misaligned edges.** Check that edges meant to line up do, at full size (Linear; Cerebras checklist).
11. **The generic AI look.** Default indigo or framework blue, purple gradients on white, cards inside cards, a centred hero over three equal rounded cards, uniform spacing, placeholder names, default fonts such as Inter or Space Grotesk, bounce animation. Without direction, a model samples from the most probable centre (Anthropic). Most of this list comes from opinion posts, and Anthropic found that an avoid-list alone did not stop the convergence. Use it as a detector, then fix the cause: a missing decision about hierarchy, system, or personality. A typeface, page colour, or accent taken on purpose from the reference pictures is a choice, not a default, even when it is a common one.

## Sources

- NN/g, Visual hierarchy: https://www.nngroup.com/articles/visual-hierarchy-ux-definition/
- Apple HIG, Layout: https://developer.apple.com/design/human-interface-guidelines/layout
- Vercel design guidelines: https://vercel.com/design.md
- Every Layout, Stack: https://every-layout.dev/layouts/stack/ and Composition: https://every-layout.dev/rudiments/composition/
- Webtypography.net, measure: https://webtypography.net/2.1.2
- Butterick, Line length: https://practicaltypography.com/line-length.html and Key rules: https://practicaltypography.com/summary-of-key-rules.html
- Viget, The line length misconception: https://www.viget.com/articles/the-line-length-misconception
- Refactoring UI (summaries; book text not read): https://refactoringui.com/ and https://medium.com/refactoring-ui/7-practical-tips-for-cheating-at-design-40c736799886
- Spiekermann, Stop Stealing Sheep: https://fonts.google.com/knowledge/stop_stealing_sheep.pdf
- Few, Why most dashboards fail (summary): https://blogs.ischool.berkeley.edu/i247s13/files/2013/02/WhyMostDashboardsFail.pdf
- Chartjunk: https://en.wikipedia.org/wiki/Chartjunk
- Linear, How we redesigned the Linear UI: https://linear.app/now/how-we-redesigned-the-linear-ui
- Marvel, Design without colour first: https://marvelapp.com/blog/four-reasons-design-without-color-first
- Anthropic, Improving frontend design through skills: https://claude.com/resources/articles/improving-frontend-design-through-skills
- Anthropic cookbook, Prompting for frontend aesthetics: https://platform.claude.com/cookbook/coding-prompting-for-frontend-aesthetics
- Detecting AI slop (opinion): https://github.com/Laith0003/ux-skill/wiki/How-to-detect-AI-slop-in-your-design
