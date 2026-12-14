# KasaBuena roadmap

## CI/CD

Start with the release PR check below, then work through items 1–10 in
logical Conventional Commits. Keep 11–14 as separate follow-ups. Check off
each item when verified and link the relevant PR or Actions run.

### Current baseline

[Release Please](.github/workflows/release-please.yml) runs [shared CI](.github/workflows/ci.yml)
on main, manages the release PR and dispatches [Docker publishing](.github/workflows/publish.yml)
on the release tag. The publisher already tests AMD64 natively and ARM64
under QEMU before pushing. See the [successful dry run](https://github.com/ryandavila/KasaBuena/actions/runs/49197527008)
and [release and recovery guide](docs/publishing.md).

### Start here — release PR checks

- [ ] Resolve the duplicate CI run before requiring checks on main.
  On [release PR #2](https://github.com/ryandavila/KasaBuena/pull/2), the
  [explicit dispatch](https://github.com/ryandavila/KasaBuena/actions/runs/49196305879)
  passed while the [automatic PR run](https://github.com/ryandavila/KasaBuena/actions/runs/49196306112)
  awaited approval and later failed without running jobs. Verify that opening
  and updating a release PR produces one usable set of checks on the latest
  commit without manual intervention. Preserve CI for human and Renovate PRs.
  Removed branch dispatch. Configure `RELEASE_PR_TOKEN` before merging, then verify open and synchronize on the next release PR.

### High priority

- [ ] **1. Protect main.** Verify check names on ordinary, Renovate and release
  PRs, then require passing checks before merge. Confirm the owner's preference
  for direct pushes before changing bypass permissions. Test that failing
  checks block automerge.
  Protection deferred until all three PR types have run. See the [activation checklist](docs/publishing.md#enabling-main-protection).
- [ ] **2. Scan dependencies and images.** Run Trivy against project dependencies
  and both built platforms before publishing. Document severity thresholds,
  handling of unfixed findings and expiry dates for exceptions.
  Removed unused pip after its vendored setuptools triggered the gate. Native rescan passed.
- [ ] **3. Verify GHCR after publishing.** Check the version tag and applicable
  aliases against the expected digest. Verify both platforms, version and
  source revision. Fail visibly on missing or mismatched images.
  Registry fixtures cover missing images, digest, platform and label failures. Live verification awaits an approved release.
- [ ] **4. Prevent tag downgrades.** Ensure older releases and overlapping runs
  cannot move `latest` or `X.Y` backwards. Test numeric version ordering,
  backports and reruns. Keep exact version tags immutable.
  Serialized registry writes and tested numeric ordering, backports and exact-tag recovery.
- [ ] **5. Pin GitHub Actions.** Use full commit SHAs with readable version
  comments. Confirm [Renovate](renovate.json) can propose updates.
  Resolved action releases through GitHub. Renovate extraction pending.

### Medium priority

- [ ] **6. Lint workflows and scripts.** Add actionlint and ShellCheck to CI
  with a matching local command in the [justfile](justfile).
  Local `just ci-lint` passed with actionlint 1.7.12 and ShellCheck.
- [ ] **7. Limit redundant runs.** Cancel superseded PR checks and set job
  timeouts. Preserve in-flight release and publication jobs.
  PR concurrency uses the PR number. Other CI calls use unique run IDs. All runner jobs have timeouts.
- [ ] **8. Save failure evidence.** Upload Playwright traces from
  `web/build/.playwright`, screenshots and test reports on failure. Verify
  that hidden directories are included and set a short retention period.
  Forced a local Playwright failure and confirmed trace.zip, PNG and JUnit XML. Hidden files enabled for five-day uploads.
- [ ] **9. Publish provenance and SBOMs.** Attach build attestations and a
  software bill of materials to the published image. Document how to verify
  them against the digest for each platform.
  Enabled BuildKit provenance and SPDX SBOMs. [Verification](docs/publishing.md#verify-platform-attestations) awaits the next approved publication.
- [ ] **10. Share CI setup.** Extract repeated just, uv, Bun, Node and locked
  dependency installation into a composite action. Keep Playwright browser
  setup specific to the end-to-end job.
  Shared locked setup extracted. Browser installation remains in e2e.

### Follow-ups

- [ ] **11. Track coverage.** Report pytest and Vitest coverage on PRs and
  establish baselines before enforcing regression limits.
- [ ] **12. Evaluate native ARM64 runners.** Compare runtime, cost and reliability
  with QEMU while preserving the requirement to publish the tested images.
- [ ] **13. Summarize releases.** Include digests, pull commands, platform
  results and release links in the GitHub Actions job summary.
- [ ] **14. Schedule rescans.** Periodically scan published images for newly
  disclosed vulnerabilities and report actionable findings without duplicates.

### Verification

Run `just ci`, `just e2e` and `just docker-smoke` for relevant changes. For a
publisher dry run, push the working branch and run
`gh workflow run publish.yml --ref <branch> -f publish=false`. Verify both
architecture checks pass and GHCR login and push are skipped. Exercise tag
selection and registry failure cases with fixtures. Confirm live publication
checks on the next approved release.
