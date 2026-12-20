# CI and runner retries

`test.yml` runs the Windows and macOS test matrix for pull requests targeting
`master` and pushes to `master`. `retry-ci.yml` watches its completion and runs
on Linux. No retry steps are needed inside the test jobs: a job without a runner
cannot execute its own retry logic.

Automatic retries require every unsuccessful job to be a macOS job with no
executed steps and GitHub's explicit hosted-runner allocation error. Successful
matrix jobs are retained. Setup/test failures, unknown errors and manually
cancelled workflows are left stopped. The limit is nine total CI attempts:
the initial attempt plus up to eight retries, including existing manual attempts.

Retries cover current, open PRs (including forks) and master push runs without
requiring a release. Closed or superseded PR runs are skipped. The helper
verifies the repository and `test.yml` workflow ID using the GitHub API and
executes only trusted code checked out from `master`; it never loads PR code or
artifacts into the privileged retry workflow. The rerun retains the original CI
run's commit, event and permissions.

A schedule checks completed CI runs created in the last 24 hours approximately
every six hours. This recovers delayed or suppressed completion events without
keeping a Linux runner occupied while macOS jobs wait. Scheduled checks do not
retry runs whose attempt budget is exhausted. GitHub may delay scheduled runs
during high load. Per-run concurrency and a fresh status check prevent duplicate
requests when automatic and manual retries overlap.

The retry workflow's logs and job summary show which attempt was requested.
Exhaustion detected on a completion event and unsuccessful API requests fail the
retry workflow visibly; actual setup/test failures remain visible in the original
CI run. Enable GitHub Actions failure notifications for email/web updates.

`release.yml` separately waits for successful master push CI on the exact tagged
commit. It can show **Awaiting macOS runner**, but has no permission to request
CI reruns. Publication status and release failure issues remain managed there.
The workflows and helpers must be merged into `master` before they take effect.

The draft helper requires HEAD to match the current remote `master` tip.
For a published tag left on a pre-merge commit without master push CI, run
**Publish release** on `master` with the tag and the full `tested_commit` SHA.
The coordinator verifies identical Git trees and checks the latest master push
CI for that SHA. It still builds the tagged commit. An existing tag CI run
always takes precedence. If the alternate CI is pending, repeat the manual
dispatch with both inputs once it passes.
