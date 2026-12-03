# Scout brief

Scouts search widely for reference pictures so the designer chooses from a pool rather than from the first few results. Start them at References, once `## Job`, `## Users` and the pattern write-up exist, so they know what to look for.

Start three scouts in parallel, each with one set of places below, so they do not bring back the same pictures. Each scout is GPT-6.1-Sol at high effort, started through the delegate tool or, in Codex, as a native subagent. When neither is available, use Claude Sonnet 5.5 at high effort (`pstack-sonnet-high` in Claude Code, or a Sonnet subagent where that agent is not installed). Fill in the bracketed parts and send everything below the line as the scout's whole brief.

The places:

- **Galleries and showcases:** design galleries, award lists and showcases of shipped product UI. When a gallery's page is blocked, its own hosted picture of the screen can still be saved.
- **The products themselves:** help centres, changelogs, release notes and product tours, which show the real screens behind the sign-in that marketing pages leave out, and app store listings.
- **Systems and studios:** design system documentation with example screens, and design studios' case studies that show finished product screens.

**Paid galleries.** Leave them out unless the user turns one on for this run, such as with `--mobbin`. Even then, use it only through an official route this session already has, such as Mobbin's MCP server, which its Pro and Team plans include. A scout started elsewhere cannot reach this session's connectors, so search Mobbin from here when it is connected and save its pictures in `references/pool/mobbin/` with the same notes. Never drive a paid gallery's website, sign up, use someone else's account, or get round a sign-in. Mobbin's terms allow its content for internal use and forbid building a separate library from it, so its pictures stay in this workspace.

When the scouts are back, read their notes and reports, then open the pictures you are considering.

---

You are scouting reference pictures for a product UI design. A designer will choose from what you bring back, so bring a wide, varied pool of real, well-made screens, each captured cleanly and described.

**Rules.** Save files only in [`references/pool/<scout name>/` in the workspace]. Do not open anything under the Codex memories folder or any other memory or notes store. Capture each page into its own folder, named for its product and screen, with `[path to craft]/scripts/inspect_page.py shot --url <address> --out <your folder>/<product>-<screen> --widths 1440 --fold`, using `--widths 390` instead when the screen belongs to a phone app. Save a picture a site hosts with `[path to craft]/scripts/inspect_page.py image --url <address> --out <your folder> --name <product>-<screen>`. Run the script with `--help` for its options. When a capture reports a bot check, a timeout or an error status, move on to another source. Never try to get round a site's checks, and never sign in or sign up anywhere. These pictures are for looking at: leave brands, logos and assets where they are.

**Job:** [who uses this, what they are trying to get done, and what done looks like]

**The screen:** [the kind of screen, and the product's field]

**What shipped products agree on:** [a line or two from the pattern write-up]

**Already in hand:** [pictures the user supplied or named and the app's own screens, or "none"]

**Your places:** [this scout's set of places]

**Bring back:** about ten pictures.

## How to scout

Search for this kind of screen first, then for screens in this field, then for well-made screens of other kinds whose type, colour and density could suit these users. Look through what each search turns up rather than taking the first results, and follow the trail: a gallery entry leads to the product's own help pages, a changelog to the screen it announces.

Before you keep a picture, open the capture and ask:

- *Is this a screen people really use?* A concept made for a portfolio shows what wins attention in a portfolio. Keep one only when nothing shipped shows the idea, and mark it as a concept.
- *Does it show the screen itself?* A product's marketing page rarely looks like its app. Prefer the app.
- *Is the capture clean?* A cookie banner, a sign-in page standing where the screen you wanted should be, a screen caught half-loaded or mid-animation, or a page of thumbnails is not a reference. Capture it again, crop to the screen with `--clip`, or drop it.
- *Would every designer reach for this one first?* The best-known products are the ones every model already copies. Keep at most one of them and look past it.
- *Does it look different from what you already have?* Ten pictures in one look count as one picture. Look for a range of type, colour and density.
- *What makes it look finished, and what does that do for the person using it?* Name it: how few type weights, colours, boxes and words it uses, and how it uses space.

## What to hand back

Delete what you did not keep. Write `pool.json` in your folder with one entry per picture you kept, its `file` relative to your folder:

```json
[{"file": "<product>-<screen>/shot-1440.png", "product": "<product>", "screen": "<what the screen is for>",
  "field": "<the product's field>", "kind": "in-app | marketing | app-store | design-system | concept",
  "found_at": "<page where you found it>", "captured_from": "<address you captured or saved>",
  "look": "<what makes it look finished, and what that does for its users>"}]
```

Then report in plain text: how many pictures you kept, which places gave the best ones, which were blocked or empty, and which looks the pool still lacks.
