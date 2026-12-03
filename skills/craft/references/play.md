# Play

Open when the user asks to see the picked design move, such as `/craft --play` or "prototype the transitions". A play mode runs the design's flow live in its own page: each screen turns into the next with the planned motion, and named paths play hands-free or let the user click through. Still screens show each place. Play shows how one becomes the next, which a motion plan written as a table cannot show the user.

## When

Add a play mode only when the user asks for one. Most ask once they have settled on a design. Work from the candidate that `direction.md` names as picked, not from any other page in the project, which may be an older design of the same thing. If nothing has been picked, say so and stop. When `--play` comes with the first request, note it in `log.md` and add the play mode after Behaviour is approved, before Build. The Short path has no design page to play, so say so.

A play mode never changes the app's code, and asking for one is not asking for the build.

## Make it

Send it to the builder who made the picked candidate, with `## Flow`, the states and the motion plan from `log.md`, and [behaviour-motion](behaviour-motion.md). If Behaviour has not run, the builder first drafts the motion plan as Behaviour says, and you review it.

- **One more state of the same page.** The play mode lives in the picked candidate's page and opens with `?state=play` on the flow's first screen, playing nothing until a path is picked. Every other `?state=` screen stays as it was and runs none of the play script, so captures and reviewers see what they saw before. Capture every still screen before and after, and compare them.
- **Paths are the user's journeys.** Make one for each route in `## Flow` and each failure the design shows, ending the way the user's would: a task that finishes, or an error and the retry that works. Name each path in the user's words. A path presses the page's real controls rather than jumping between screens, so it shows what the user's own clicks would do. Play repeated steps, such as several wrong tries, quickly after the first.
- **A bar under the design**, outside it, for when the page is opened on its own: the paths, then Start again, Pause or Carry on, Next step, a track of the chosen path's steps with "Step N of M", and Reduced motion. Choosing a path plays it hands-free: each control lights up just before it is pressed so the viewer can follow, and each screen stays long enough to read. Pause stops before the next action. Next step plays one step and stays paused. A step on the track jumps there and pauses. A click inside the design while a path plays pauses it.
- **The canvas plays it through `window.craftPlay`.** Give the bar `data-craft-play`, and the canvas offers Play for the design, hides the bar, and works the page through an object the page sets at `?state=play` before its `load` event ends. The bar's own buttons call the same functions, so the page plays the same way in the canvas and on its own.

  ```js
  window.craftPlay = {
    paths: [{id: 'sign-in', name: 'Sign in with my password', steps: ['Type the email', 'Press Continue']}],
    start(id),    // play path `id` from its first step, hands-free
    pause(),      // stop before the next action; what is moving finishes
    resume(),     // carry on from where it paused
    next(),       // play the next step now with its lit control; if paused, stay paused after it
    jump(n),      // show the path as it stands after step n (1-based), built instantly with no motion, then pause
    restart(),    // the current path from its first step, playing
    reduced(on),  // turn reduced motion on or off
    listen(fn)    // call fn(status) now and after every change
  };
  // status: {path: id or null, step: 0..total, total, playing, ended, reduced}
  // step is the step running now or last run, 0 before the first; ended is true once the last step's screen shows.
  ```

  Keep the play script's own names out of the global scope: a global `status`, for one, replaces `window.status`, and the canvas then reads nothing.
- **Motion comes from the plan.** Every move takes its duration and easing from the app's motion tokens or from `tokens.json`. Where neither exists yet, name them as CSS custom properties in the page and in the motion plan, so System can carry them into `tokens.json`. Animate transform and opacity, and height only where a panel changes size. Motion that only play has, such as the lit control and the pause on each screen, gets its own table in the motion plan. Reduced motion, from the system setting or the bar, turns glides into short fades and keeps every state.
- **Fakes are named.** Timers stand in for work the page cannot do, such as a copy that fills up. List them under `## Shortcuts` in `log.md`.

## Check and show

Play every path hands-free to the end, paused and stepped to the end with Next step, jumped to a middle step and carried on, restarted, and with reduced motion, and check what `listen` reports at each point. Capture the transitions with `scripts/inspect_page.py frames --states play` and look at the strips for what plays too fast to see: two labels overlapping while one replaces the other, a height that jumps, a frame of the wrong screen. Fix them before showing it.

Rebuild the canvas with `--picked`, show it, and tell the user to choose Play under the design in the canvas's list. The list then shows the paths, and choosing one plays it with the canvas's player bar under the design. Also give the page's path with `?state=play`, so they can open it full screen with its own bar.
