# Critique stages

Open only when the user brings the critics back.

## Candidates

After the candidate builders hand in, before Pick:

Have each candidate builder also list in `candidates/<name>.md` its page's `?state=` names and what the page fakes because it has no server, such as accepting any password. Send the job critic all three candidates for the candidate walk-through: each page, that list, and the screenshots. Add "and the walk-through is complete" to the Candidates done line.

## Pick

When showing the candidates, also show anything the walk-through found that blocks the job. When writing `direction.md`, include the walk-through findings to fix.

In place of the designer's no-stops pick:

On the no-stops path, send the candidates and reference pictures to the look critic for the candidate pick round and follow its pick. Record what you would have shown the user and why the critic picked that direction in `direction.md`. Open the handoff with that choice so the user can overrule it.

## Polish the look

Use after Click-through, before Handoff.

Send the look critic the final screenshots, the sheets, the picked candidate's screenshot, and the reference pictures for the refine round. Have the builder fix what the critic lists. Removing a border or box is one possible fix. Keep cards and panels that hold a group together because they give the page structure. Send the fixed screenshots back to the same critic once for the refine check so it can confirm the fixes and score again. Short path skips this stage. Done when the critic has confirmed the fixes or the leftovers are listed for the handoff.

## Handoff

In place of the pause note in the handoff:

Report the look critic's final design-quality score out of 10 when that round ran. The score is information for the user and never decides whether the work is done.

## The builder

Give that builder the fixes from Polish the look, and have it re-capture only the states and sheets the fixes touched.

## The critics

Use these critics for the rounds above.

Critics are fresh reviewers that see only what they are sent, never the designer's reasoning beyond `log.md`. Self-review barely moves a design; a separate critic does. Send each [critic.md](critic.md) as its brief, filled in for the round. Its defect lists drive the fixes; its scores are information only.

- **Job critic** (candidate walk-through): the same critic as in the Click-through stage.
- **Look critic** (candidate pick on the no-stops path, refine round, refine check): Claude Opus 5.5 at medium effort, a `pstack-opus-medium` subagent in Claude Code (an Opus subagent where that agent is not installed) or a Claude child through the delegate tool elsewhere.
