# Release a new version

The `release-please` workflow turns Conventional Commit titles on `main` into
a version, a `CHANGELOG.md` entry, a `vX.Y.Z` tag and a GitHub release.
Ordinary changes on `main` release nothing. Run the workflow by hand, then
merge the release pull request it opens.

The release pull request also sets the version in `.claude-plugin/plugin.json`,
so plugin and skills-CLI installs pick up the new version.

## One-time setup

In the repository settings, open Settings, Actions, General, Workflow
permissions. Enable "Allow GitHub Actions to create and approve pull requests".

## When to release

Release when `main` holds `feat` or `fix` changes worth recording under a
version. There is no schedule. Each manual run updates an open release pull
request with changes merged since.

## Cut a release

1. Run the workflow from the Actions tab or a shell:

   ```sh
   gh workflow run release-please.yml --repo chuks-qua/metier
   ```

   It opens or updates a release pull request. This changes `CHANGELOG.md`,
   `.release-please-manifest.json` and the plugin version. Find it by its label:

   ```sh
   gh pr list --repo chuks-qua/metier --label "autorelease: pending"
   ```

2. Review the version and changelog. The verify workflow does not run on a
   release pull request opened with `GITHUB_TOKEN`. Check that the latest verify
   run on `main` passed before merging. This is accepted because the release
   pull request only changes the changelog, manifest and plugin version.
   Keep its title, description and branch intact. The release run reads them.
   To correct an entry, edit the description of the merged pull request it
   came from. Add the corrected title in a block like this and rerun the workflow:

   ```text
   BEGIN_COMMIT_OVERRIDE
   fix(craft): correct a canvas link
   END_COMMIT_OVERRIDE
   ```

3. Squash-merge the release pull request. The manifest change starts a second
   run. It creates the tag and GitHub release without opening another pull request.
4. Confirm the new tag and changelog notes:

   ```sh
   gh release view --repo chuks-qua/metier
   ```

## How the version is chosen

Release Please reads Conventional Commit titles since the last release.
The first release is 0.1.0. Below 1.0.0, the largest change sets the next version.

| Merged since the last release | Next version after 0.1.0 |
| --- | --- |
| A breaking change, such as `feat!:` or a `BREAKING CHANGE:` footer | 0.2.0 |
| A `feat` | 0.2.0 |
| A `fix` | 0.1.1 |
| Only `perf`, `revert`, `docs`, `ci`, `chore`, `refactor`, `test`, `build`, or `style` | No release pull request |

A breaking change raises the minor version. To release 1.0.0, merge a pull
request whose squash commit body holds `Release-As: 1.0.0`. The next run
proposes that version.

## If a release run fails

If the run after a merge fails, the merged release pull request keeps its
`autorelease: pending` label until the release completes. Run the workflow
again as in step 1. It creates the pending tag and release first. It opens a
new release pull request only if more `feat` or `fix` changes have merged.
Confirm as in step 4.

For a permissions failure, check the workflow permissions and the one-time
setup above. Read the failed step in the Actions log before rerunning it.
