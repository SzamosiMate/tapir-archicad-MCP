# Release procedure

The local helper requires Python 3.12+, `uv`, Git and an authenticated GitHub CLI
(`gh auth login`). It can be run directly or through an agent using this skill.

Before generation, update the exact MultiConn dependency, refresh the lock and
sync the environment. Wait until that MultiConn version is available on PyPI.
Generator metadata comes from the corresponding Git tag. Review the generated
changes before preparing this package's release.

```powershell
git fetch origin --tags
python scripts/release.py bump VERSION
# Review/commit the version files with the source changes; review/merge and push.
python scripts/release.py check
python scripts/release.py draft --previous vPREVIOUS --notes-file PATH_TO_SUMMARY.md
```

Choose this package's version independently of MultiConn. `bump` updates both
`pyproject.toml` and `manifest.json`, then refreshes `uv.lock` while retaining
existing dependency resolutions.

The notes file contains the descriptive summary following
[the release-note style](release-notes.md). `draft` appends GitHub's exact generated
PR list, authors, contributor credits and comparison link. It targets committed,
HEAD at the current GitHub `master` tip and never moves an existing tag. Use an OS temporary file for notes;
no local release-state directory is needed.

Review the draft in GitHub. Edit it, discard it or click **Publish release**.
Publishing triggers `.github/workflows/release.yml`, which requires a successful
`test.yml` push run on `master` for the exact tagged commit, then
builds and validates the wheel, source distribution and MCPB, uploads the Python
packages to PyPI, and attaches all release files to GitHub. Both the versioned
MCPB and `tapir-archicad.mcpb` download alias are included. The release is visible
while the job runs. A publishing status notice links to CI or the publishing
workflow; the original release notes and generated credits are preserved.

The full test suite runs in normal CI rather than again during publishing. If CI
is queued or running, the release displays **Awaiting CI** and publishing exits
without holding a runner. Completion of a master push CI run automatically
resumes publishing for published releases targeting that exact commit. The
latest CI run is checked again, so stale events cannot bypass a newer run.

The separate `retry-ci.yml` workflow handles macOS runner allocation retries for
both normal PRs and master push CI, independently of releases. It retries only
confirmed allocation failures with no executed steps, retaining successful matrix
jobs. The limit is nine total CI attempts (initial attempt plus up to eight
retries, including manual attempts). See [CI and runner retries](../../../../docs/ci.md).
The release workflow only reads that retry eligibility and displays **Awaiting
macOS runner**, with the next attempt number, without opening a failure issue
while retries remain. It does not request CI reruns and has no Actions write
permission. Actual setup/test failures or explicitly cancelled workflows are not
retried.

Both workflows have scheduled recovery approximately every six hours for
delayed or suppressed completion events. The CI retry schedule considers only
recent CI for open/current PRs and master pushes; the release schedule considers
only published releases already marked as waiting. GitHub may delay scheduled
runs during high load. Neither workflow holds a runner while waiting for CI.

Exhausted capacity retries, actual setup/test failures, cancelled or missing CI
block publication and create or update one tracking issue per release, mentioning
the release author. Build or upload failures use the same issue. Retry-request
failures are reported by the separate CI retry workflow in Actions.
Rerunning CI successfully automatically retries a blocked release; rerun
**Publish release** with the same tag to retry a build or upload failure. Successful publication changes the notice to
**Packages and downloads published** and closes the tracking issue. Email and web delivery of
mentions depends on the author's GitHub notification settings.

The coordinator is loaded from master; package files are built from the exact
commit checked by CI. Per-tag concurrency prevents overlapping publication.
Draft releases and CI from pull requests or other repositories cannot publish.
Merge this workflow change before using it. For an older release created with
the previous workflow, manually run **Publish release** on master with its tag
to opt into the updated flow. Infrastructure failures before the coordinator
starts, or forced workflow cancellation, may prevent status/issue updates; enable
GitHub Actions failure notifications as a fallback.

If a published pre-merge tag has no master push CI, supply the full merged
`tested_commit` SHA on manual dispatch. This requires identical Git trees and
passing master push CI. See [CI and runner retries](../../../../docs/ci.md).

## One-time publisher setup

Configure a [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)
for `tapir-archicad-mcp` with owner `SzamosiMate`, repository
`tapir-archicad-MCP` and workflow filename `release.yml`. Leave the environment
field empty; this workflow does not specify an environment. No PyPI API token
needs to be stored in GitHub.

Merge the automation before using it for a release. To retry a failed publisher,
re-run the workflow or manually run **Publish release** with the existing published
tag. Drafts are rejected. Identical PyPI uploads can be retried; investigate
conflicting files instead of deleting or replacing a published version. GitHub
attachments are replaced by the same tag's build on retry.
