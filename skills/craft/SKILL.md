---
name: craft
description: Design product UI the way a designer does, from job and sketches to an intentional, critiqued final design. Type /craft with the screen, flow, or change to design; add --low-fi to settle the layout in grey drafts first, and --to-hi-fi to turn a confirmed grey draft into finished designs; --play makes a picked design play its flow with transitions; --handoff readies a picked design for someone else to build.
disable-model-invocation: true
---

# craft

Work on product UI screens, flows, and components in an existing codebase or an empty project. Design is **intentional** when every visible choice traces to a reason about the user's job or the hierarchy, and that reason changed something on screen. Replace unexamined defaults, styling copied from nearby, and reasons written after the fact.

Make a portfolio piece a senior product designer would show, one that wins people over at first glance and in use. Refine the type, spacing, and details of every state. More animation, colour, or decoration does not raise the bar. A plain page that works misses it as surely as a pretty page that confuses.

Skip grey sketches and compose layout and look together. Proportion, density, and emphasis shape both, so choosing a layout on function before judging its look leaves it working and generic. A finished page costs a model about as much as a sketch. Build several finished designs from real reference pictures, pick by eye, and develop the winner.

## Habits

A designer does not walk a process once. They make something, look at it, question it, and change it, many times, and the judgment happens in the looking. The stages below say what to make. These habits say how to work while making it. They apply to the designer and to every builder at every stage.

**Look before you move on.** After anything you make, capture it, open the capture, and look at the picture, not the code. Nothing is handed in or shown that its maker has not looked at.

**Ask these of your own work.** Each question has caught a real failure. Answer by pointing at something on the screen, and change the work when the answer is weak.

Before making:

- *What does this person need to see right now?* One sentence. Everything else is reference.
- *What is the real situation?* How many of each thing there are, how often people come here, and on what screen. A fact about the product or its users is found out, not chosen. When nobody can tell you, plan for the larger case and say that you guessed.
- *What do the products people already use do here?* Start from that. Leave it only for a reason you can source.

Looking at what you made:

- *Is there a direction?* Say in one line what look this is and which picture it came from. If you cannot, there is none yet.
- *Is it as clean as the inspiration?* Put your capture beside the picture and list where yours is noisier: more type weights, more colours, more boxes and rules, more words, less empty space.
- *Does it hang together?* Where parts came from different pictures, check that they share one type scale, one spacing rhythm, and one set of colours, and redraw any part that looks pasted in.
- *What is this text trying to say?* For each piece of text, name what the user learns from it that nothing else on the screen already tells them. Text with no answer goes. A fact is stated once.
- *Is this separation needed?* For each box, line, and heading, name what it separates that spacing alone would not. A heading that repeats what its rows say goes.
- *What happens with hundreds of these, and with none?* Try it in the page, not in your head.
- *Would the user miss this?* Remove it and look again.

**Say what you think.** Before you show anything, write `## What I think` in your decisions file: what is strongest, what is weakest, what each question above made you change, and what you would change next. Be plain about the weak parts. The user reads this beside the work.

**One more pass.** Before you hand in a candidate or the built page, look at your captures again and question them: what would you move, resize, regroup, or remove to make the page better? Start from what you listed under what you would change next. Then walk the page area by area, and under each write what is wrong, pointing at the screen:

- *Type:* few sizes on a clear scale, weights that separate levels, comfortable line height and line length, no clipped text or awkward breaks, numbers that line up where they sit in columns.
- *Hierarchy:* one focal point per view, the main action obvious at a glance, related things grouped, a reading order that matches the job, and each element showing what the user needs from it, with the rest quieter or left out.
- *Spacing:* one spacing scale, edges on a shared grid, tighter within a group than between groups, nothing cramped and nothing floating.
- *Colour and contrast:* text easy to read and controls easy to see against their background, colour never the only signal, colour doing work rather than spread thin, error, success, and warning colours used the same way everywhere, and dark mode holding up where there is one.
- *Icons:* one family, one size and stroke, centred on their text, meanings a new user can read.
- *Consistency:* the same part looks the same everywhere, every state that appears (hover, focus, disabled, empty, loading, error) looks like the rest, corners, borders, and shadows match, nothing is slightly out of line, and motion is quick and has a purpose.
- *Clarity:* the page says at a glance what it is for, labels use plain words, feedback is easy to see and clearly worded, error messages say how to fix the problem, and no words tell the user nothing new.

Try each change on the page, capture it, and put the new capture beside the one before. Keep a change only where it looks better, and undo it where it does not. Prefer moving, resizing, or removing over adding. Keep the direction: this is a polish, not a new design, so leave alone the type, colour, and density the direction chose. Then bring `## What I think` up to date.

## Pick the path

Read the request and codebase. In one line, give your path and reason so the user can overrule it before work starts.

- **Full**: a new screen, a new flow, or an empty project. Every stage.
- **Medium**: restructuring an existing screen. Every stage, with candidates starting from the app's design system.
- **Short**: a change inside an existing screen. Brief, Behaviour, Build, Click-through, Handoff. No candidates.

When the user asks for low-fi (`--low-fi`), open [low-fi](references/low-fi.md) at the start. On the Full or Medium path it settles the layout first in grey drafts with real words, reworked over rounds with the user, then turns the confirmed draft into finished designs. When the user asks to take a confirmed low-fi layout to hi-fi (`--to-hi-fi`, or words such as "make it hi-fi"), open low-fi and start at its To hi-fi section.

Add a play mode only when the user asks for one, with `--play` or words such as "prototype the transitions": open [play](references/play.md). It makes the picked design play its flow live, with its transitions, hands-free or clicked through.

When the user asks for the design to be handed to someone else to build, with `--handoff` or words such as "write it up for the developers", open [handoff](references/handoff.md). It finishes the design in the prototype instead of the app's code and packages it in `docs/prototypes/<slug>/` with a brief for the builder.

Critics are paused while the habits are being tuned so the designer's own work can be seen. Only the job critic's click-through after the build runs. On the no-stops path, when the user says "no stops" or you run as a subagent with no user to ask, the designer chooses at Pick and gives its reason. Record what you would have shown the user in `direction.md` and open the handoff with that choice so the user can overrule it. Say in the handoff that no critic has reviewed the look. Open [critique-stages](references/critique-stages.md) only when the user brings the other critics back.

## Workspace and the decision log

Work in `.craft/<slug>/` at the project root. Use `references/` for the write-up and pictures, `candidates/` and `sheets/` for standalone HTML candidates and state sheets, and `shots/` for captures. Keep `log.md`, `direction.md`, `tokens.json`, and `content.md` at the workspace root.

Open the decision log, `log.md`, with `## Job`, `## Users`, `## Hierarchy`, and `## Flow` when the work spans more than one place. Then write one line per decision, with the reason followed by the change it drove.

```
- Refund is rare and destructive -> moved into the row's overflow menu, in the danger colour.
- Order total is what staff check first -> largest figure on the page, top right, tabular numerals.
- Body text colour -> inherited from the system.
```

Cut reasons with no change on screen. "Looks clean" and "modern" are not reasons. For unchanged design system values, you may write "inherited from the system". End any departure with `[system rule proposed]` if it would recur on other screens or `[one-off]` if it should not. The handoff lists every departure.

## Stages

Each stage ends on its criterion. Open the reference file a stage names before working that stage.

1. **Brief.** In an existing codebase, read the tokens, components, spacing, and type in use first.

   - Under `## Job`, use two or three sentences to say who uses this, what they need to do, and what done looks like.
   - Under `## Users`, record what you know. Start with the request or session, then use project records you may read, such as support tickets, feedback, or analytics, then public voices found by web search. Source each claim and mark claims based only on the brief `[assumption]`. Do not stop to interview the user.
   - Under `## Hierarchy`, name one main action per screen, rank every piece of content by how much the job needs it, and mark what can sit behind a menu, disclosure, or another screen. Say in one sentence what the user needs to see on arrival. Keep the rest quiet or out of the way as reference. Choose each control's form from its rank ([controls-systems](references/controls-systems.md)).
   - Write each list's size in real use, at its smallest and after years. Mark lists that grow without limit. Use the request or project data for sizes, or mark them `[assumption]`.
   - For work spanning several places, list them under `## Flow` with what the user can do or read in each and where each leads. Write the flow so it can be walked before it is drawn.

   Done when a stranger could judge any later choice against the job, every piece of content has a rank, and every list has a size.
2. **References.** Write up both kinds in `references/references.md`.

   - **Pattern.** Find how shipped products lay out this job and what most agree on. Use what you know and search to fill gaps. A written account is enough. Tie any departure from the agreed pattern to a sourced claim in `## Users`. An `[assumption]` does not justify one. Repeat the check for parts a later stage adds that the write-up missed, such as a long list, a filter, or a date picker.
   - **Pictures.** Start with pictures the user supplies or names, then the app's best screens if it exists. Then send scouts to search widely for real, well-made screens of this kind, in this field, and beyond it ([scout](references/scout.md)), rather than starting from products you already know. They bring back a pool of clean captures under `references/pool/`, each with a note on what makes it look finished. Read the notes, open the pictures you are considering, and choose excellent product UI for type, spacing, surfaces, and restraint. A different kind of screen is fine. Choose different looks and give each candidate its own pictures, because builders handed the same pictures arrive at the same look. For each picture you use, record in `references/references.md` where it came from and what makes it look finished, including how few type weights, colours, boxes, and words it uses, and what each of those choices does for the person using it. Take that thinking, not the look itself, and leave brands, logos, and assets where they are. To capture a page yourself, use `scripts/inspect_page.py shot --url`, which clears cookie banners and waits for the page to settle; when a site blocks it, save a gallery's own picture with `scripts/inspect_page.py image --url` or choose another source. If pictures are unavailable, tell the user and record it for the handoff. Written descriptions cannot replace pictures.

   Done when the pattern is written down and either the pictures you chose are saved under `references/` and have been opened or their absence has been reported to the user and recorded for the handoff.
3. **Candidates.** Before building, write about ten possible directions, one line each: a feeling the page should give its users, the fact in `## Users` that the feeling answers, and what the feeling changes on screen in type, colour, and density. Keep the three that would look most different. Two lines that land on the same type, colour, and density are one direction, however different their feelings sound. Then give each kept direction one line with its feeling, its layout, and, if there is no design system, its look and the pictures from the pool whose thinking fits that feeling, sending a scout for more when none does. Write the look in words concrete enough to paint from: the colour of the large areas, where the content sits, and how dense it is. Two candidates each follow one picture's look closely, and one of those follows the agreed pattern closely to test a familiar layout. The third is an offspring that mixes two pictures, taking named qualities from each to make a new look. The two that do not follow the pattern differ from it in composition, density, or emphasis for a reason the job gives. Colour and font changes alone do not make a new direction.

   Build three finished designs of the whole screen in its default state as standalone HTML under `candidates/`, at full fidelity at two widths, desktop and narrow phone. If the work spans several places or states, make the one that carries the most decisions the default and say which you chose. Have the builders make the arrival place and the other places or states the pick depends on reachable with `?state=<name>`.

   Before the builders start, write the facts and figures they all share in `content.md`: names, amounts, dates, and list items, in the amount the brief gives, so a list that grows without limit shows how it stays manageable. Check that they do not contradict each other. Leave the wording on the page to each builder.

   Build in parallel with one builder per candidate, chosen as [The builder](#the-builder) says. Give each the Habits section of this file, the job, users, and hierarchy from `log.md`, its direction line, `content.md`, the paths of its own reference pictures, [visual-craft](references/visual-craft.md), [controls-systems](references/controls-systems.md), and both widths. Have each open its pictures, work out what their type, colour, and density do for their users, and choose type, colour, and density that do the same for this product's users, so the page reads as this product's and not the picture's. In an existing app, use its real styles and tokens for every candidate.

   Have each builder log `reason -> change` decisions in `candidates/<name>.md` and capture the page with `scripts/inspect_page.py shot --file` at both widths, including `shot --fold` captures. Before handing in, each works through the habits on its own captures, fixes what they turn up, captures again, writes `## What I think` in `candidates/<name>.md`, and then makes one more pass. Done when three finished candidates have screenshots at both widths.
4. **Pick.** Let the user pick by eye. Put every candidate on one canvas page with `scripts/make_canvas.py .craft/<slug>/candidates`, where the user can click through each one live side by side, open any one to see each of its states large or all of them laid out at once, and switch widths. Show the canvas with `html_render` from this session when available, since a subagent's render reaches nobody, and always give its path so the user can open it full screen in a browser. Run the script again whenever a candidate changes, since a canvas opened from its folder reloads itself, and show the new one here. Once the user picks, run it with `--picked <name>` so the canvas opens on the pick and hides the others behind "Show other designs". Show each direction line, builder, and builder's `## What I think`. Show the reference pictures and `[assumption]` lines so the user can swap a picture or correct an assumption.

   The user can pick one, ask for an offspring that mixes parts of two, such as one candidate's layout in another's look, or ask for another round in a direction they like. Build and show the offspring before moving on. Expect several rounds. Respect the user's visual choice and fix blocking problems in the build.

   Write the pick, why, and what it takes from the others in `direction.md`. If the user picks an offspring, name its base candidate so that builder can continue. The base sets the look. Borrow parts for what they do for the user and redraw them in the base's look to avoid a patchwork. Copy the picked candidate's decisions into `log.md`. Update the hierarchy and any flow to match so the builder has one brief. Done when one direction is named.
5. **Behaviour.** Before more building, have the builder draft in `log.md` what each interaction does, every state each screen and component can be in, and the motion plan, one row per motion event in the shape the reference gives ([behaviour-motion](references/behaviour-motion.md)). Continue with the builder who made the picked candidate when there is one. Review the draft yourself before the build. Cut motion that serves no reason, cut states the job does not need (minor ones can live on a state sheet without their own page state), and add states the job does need. Done when every state in the reference's checklist is either designed or marked not applicable with a reason, and you have approved the plan.
6. **Build.** On the Full and Medium paths, the design is finished at Pick. Before Build changes an existing app's code, show the user the picked design and wait until they say to build it, unless they already asked for the build or this is the no-stops path. Asking to complete or finish the design is not asking for the build.

   Read [visual-craft](references/visual-craft.md). Take the picked candidate into the app's real code, or the deliverable file in an empty project. On the short path, build the change in the existing screen. Build in this order:

   - A state sheet for every component with several states: a standalone page under `sheets/` showing every state side by side with real content (empty, loading, filled, error, selected, disabled, too long, whatever applies). States are easier to make consistent side by side than one at a time in the page.
   - Each component at full fidelity from its sheet, then the page one section at a time, with a screenshot after each section at both widths (`shot --clip` for a section, `shot --fold` for what the user sees on arrival).
   - A page pass with the built page beside the picked candidate's screenshot. Check that the hierarchy still reads as ranked and fix anywhere the build looks worse than the candidate. On the short path, check the change in the context of the whole screen. Then work through the habits on the built page and every state sheet, and bring `## What I think` up to date in `log.md`.

   Make every page state reachable with `?state=<name>` so it can be captured without clicking. List those names under `## Shortcuts` in `log.md`, with anything the page fakes because it has no server, such as accepting any password. Cover keyboard use, visible focus, contrast, and reduced motion. Done when every sheet and section has been screenshotted at both widths after its last change and the page pass finds nothing worse than the candidate where there is one.
7. **System.** Write the type, spacing, colour, radius, and shadow values the design uses to `tokens.json`, starting from the existing system when there is one. Run `scripts/inspect_page.py audit --tokens .craft/<slug>/tokens.json` and resolve every `near-duplicate` and `off-system` value: fix it, or log why it is deliberate. Run `scripts/inspect_page.py tab-order` and fix any stop with no visible focus or out of reading order. Done when the audit and the tab order show nothing unexplained.
8. **Click-through.** Have the job critic use the built page as its user would. Send it [critic.md](references/critic.md) as its brief for a critique round, filled in with the job, the built page and its `## Shortcuts`, the state sheets, screenshots of every page state at both widths, a frame strip for each animated interaction (`scripts/inspect_page.py frames`), the motion plan, `log.md`, the audit summary and tab order when available, and the sample content (placeholder phone numbers, bank details, names) so it is not reported as a defect. The job critic is GPT-6.1 Terra at `xhigh`, started through the delegate tool or, in Codex, as a native subagent. When neither is available, use Claude Sonnet 5.5 at high effort (`pstack-sonnet-high` in Claude Code, or a Sonnet subagent where that agent is not installed). It sees only what it is sent.

   If a finding shows the picked layout itself fails the job, go back to Candidates with that finding and tell the user. Otherwise the builder fixes every blocking and slowing problem in one pass, and polish where it is cheap, then re-captures only the states and sheets the fixes touched. Fix a misreading by changing the layout, the label, or the position before adding a sentence, because explanatory text piles up with every round. Answer anything left in the log with a reason. On the short path, hand off after this pass. Otherwise send a check round with the page and only the screenshots the fixes touched, so the critic can retry each fix and look for problems the fixes caused. Done when a check round confirms the fixes and finds nothing blocking, three rounds in all are complete, the short path's single pass is complete, or a layout finding sends the work back to Candidates.
9. **Handoff.** Stop for the user. Open with each choice the user did not make themselves and its reason from `direction.md`, and every remaining `[assumption]` about the users. Then give `## What I think` for the finished work, and show the final screenshots and state sheets, the path taken, the decision log, every departure from the system, and the defects still open. Report any missing reference pictures. Done when the user has the decisions, evidence, and open defects in front of them.

## The builder

Run Brief, References, the Candidates direction lines, Pick, and the Behaviour review with the user in this session, and send the Click-through rounds from here. From Behaviour on, continue with the picked candidate's builder so it keeps its context. On Short, use one builder.

Every builder is Claude Sonnet 5.5 at high effort, because frontend work stays on Claude: a `pstack-sonnet-high` subagent in Claude Code (a Sonnet subagent where that agent is not installed), or a Claude child started through the delegate tool from any other client. If neither is available, say so and stop rather than building the page yourself.

Give that builder what a candidate builder gets in Candidates, where the path has it, plus any flow from `log.md`, `direction.md`, the picked candidate's HTML file and screenshot, `references/references.md`, and the Behaviour, Build, System, and Click-through stages of this file as the path uses them. Tell it where the deliverable goes: the real files in an existing codebase, or the file the user named in an empty project. Have it append its decisions to `log.md` and write the motion plan before the CSS that implements it.

Run `scripts/inspect_page.py --help` and `scripts/make_canvas.py --help` for their options.
