# Low-fi

Open when the user asks for low-fi, such as `/craft --low-fi`, or asks to take a confirmed low-fi layout to hi-fi, such as `/craft --to-hi-fi`. Low-fi settles the layout first, in grey drafts with real words that the user reworks over quick rounds. To hi-fi then turns the confirmed draft into finished designs for the user to pick by eye. It applies to the Full and Medium paths. The Short path has no candidates and runs as normal.

For this run, it replaces the main file's advice to skip grey sketches. That advice has a reason: in early craft runs, a layout fixed in grey before anyone judged its look came out working and generic. To hi-fi answers it, because each look may move, resize, or regroup what the layout placed where the look needs it, and says what it moved.

## Brief and References

Run them as normal. The pattern write-up feeds the drafts. Gather the pictures now and use them in To hi-fi.

## Layout drafts

In place of Candidates, before any look:

Write about ten possible layouts, one line each: what the user sees on arrival, the order of what follows, and the fact in the job or `## Users` that makes it right. Keep the three that would look most different in arrangement. One follows the agreed pattern closely to test a familiar layout. The other two differ from it in composition, density, or emphasis for a reason the job gives.

Write `content.md` as Candidates says. Build the three drafts in parallel, one builder per draft, as standalone HTML under `drafts/` at both widths, with the arrival place and the places the pick depends on reachable with `?state=<name>`. Give each builder the Habits section, the job, users, and hierarchy from `log.md`, its layout line, `content.md`, the pattern write-up, [controls-systems](controls-systems.md), both widths, and this section.

A draft is a wireframe, so it is quick to make and change and is judged on arrangement and words alone:

- Paste [the wireframe kit](../assets/wireframe.css) whole into the draft's `<style>` and draw with plain HTML elements and the kit's classes. Write only layout of your own: position, size of boxes and of text, spacing, columns, and order. Every draft then wears the same plain look, nobody's design system, and differs only in arrangement. Size and position carry the hierarchy's ranks, so the main action and what the user needs first stand out.
- Every heading, label, button, and message carries its real words at their real length, so the draft shows where a long name wraps, a label crowds, or a message needs room. Under `## Words not from the brief` in `drafts/<name>.md`, list the words the builder wrote itself, so the user can correct them.

Draft builders keep the habits that judge arrangement and words: look before you move on, the questions before making, and the questions about text, separation, hundreds and none, and whether the user would miss it. The questions about direction, cleanness beside the inspiration, and hanging together, and the One more pass, belong to To hi-fi. Each writes a short `## What I think`. Done when three drafts have screenshots at both widths.

## Layout rounds

In place of Pick, for the drafts:

Show the drafts on a canvas with `scripts/make_canvas.py .craft/<slug>/drafts --title "<screen> layout drafts, round 1: <what this round decides>"`, as Pick says for candidates, with each layout line, the builder's `## What I think`, and its words not from the brief. Tell the user the grey is deliberate and the look comes later, so they judge arrangement, order, and words. Each round decides one thing, such as which arrangement serves the job or where help sits on a phone; name it in the title and in your message.

The user asks for changes as many times as they like. Send each change to the builder who made that draft so it keeps its context. When the user wants a change beside the original, make it a new draft under the next free letter. Rebuild the canvas after every round with that round's question in the title.

When the user picks a layout, rebuild with `--picked`. Write the layout under `## Layout` in `direction.md`: the picked draft's file under `drafts/`, what the user sees on arrival at each width, the order of the regions, what is largest, what sits behind a menu or on another screen, and each state the draft shows. Show it to the user to confirm, and copy the draft's decisions into `log.md`. On the no-stops path, choose the layout yourself and record why, as Pick says. Done when the user has confirmed the written layout. Then go on to To hi-fi.

## To hi-fi

Start here once the user confirms the layout, or when they come back to it later with `--to-hi-fi` or words such as "make it hi-fi". Work from the draft file that `## Layout` in `direction.md` names, not from any other prototype or page in the project, which may be an older design of the same thing. If `direction.md` names no confirmed draft, say so and stop rather than guess: plain `/craft` makes finished designs from the start, and `--low-fi` begins with the grey drafts.

Hi-fi means finished designs as standalone pages under `candidates/`, shown on the canvas. It never changes the app's code; that is Build, after the user says to build it.

Run Candidates and Pick as normal, with the confirmed layout in place of each direction's layout, so the three kept differ in type, colour, and density, each from its own reference pictures. Give each builder what a candidate builder gets, plus the confirmed draft's HTML, its screenshots, and `## Layout` from `direction.md`. Each keeps the draft's structure, words, and screens, deletes the wireframe kit, and writes its own styles from its pictures. It may move, resize, or regroup where its look needs it, and lists every departure from the confirmed layout, with its reason, under `## What moved` in `candidates/<name>.md`.

When the app has a design system, the system sets the look. Build one finished version of the confirmed layout in the app's real styles and tokens, as a standalone page under `candidates/`, and show it on the canvas for the user to accept or change.

If a look shows that the layout itself fails the job, tell the user and offer another layout round before more looks.

## From Behaviour on

Run as normal. The handoff also lists what moved from the confirmed layout, and why.
