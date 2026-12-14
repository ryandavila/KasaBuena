# KasaBuena roadmap

## CI/CD

Start with the release PR check below, then work through items 1–10 in
logical Conventional Commits. Keep 11–14 as separate follow-ups. Check off
each item when verified and link the relevant PR or Actions run.

### Current baseline

[Release Please](.github/workflows/release-please.yml) runs [shared CI](.github/workflows/ci.yml)
on main, manages the release PR and dispatches [Docker publishing](.github/workflows/publish.yml)
on the release tag. The publisher tests AMD64 natively and ARM64
under QEMU before pushing. See the [successful dry run][dry]
and [release and recovery guide](docs/publishing.md).

### Start here — release PR checks

- [ ] Resolve the duplicate CI run before requiring checks on main.
  [PR #4](https://github.com/ryandavila/KasaBuena/pull/4) removed the extra
  dispatch and uses `RELEASE_PR_TOKEN` for release PR writes. Tagging still
  uses `GITHUB_TOKEN`.

  - [x] Verify an update. Before the fix, [PR #3](https://github.com/ryandavila/KasaBuena/pull/3)
    had a [dispatched run](https://github.com/ryandavila/KasaBuena/actions/runs/49199605857)
    and an [approval request](https://github.com/ryandavila/KasaBuena/actions/runs/49199608187).
    After the merge, [Release Please](https://github.com/ryandavila/KasaBuena/actions/runs/49203570253)
    updated PR #3 to `b5b2cfa`. Exactly [one automatic CI run](https://github.com/ryandavila/KasaBuena/actions/runs/49203801990)
    started immediately on `pull_request` without manual approval or dispatch.
    All three checks passed on the first attempt.
  - [ ] Confirm the same behavior when Release Please opens its next new PR.

### High priority

- [ ] **1. Protect main.** Verify check names on ordinary, Renovate and release
  PRs, then require passing checks before merge. Confirm the owner's preference
  for direct pushes before changing bypass permissions. Test that failing
  checks block automerge.
  [Ordinary PR #4](https://github.com/ryandavila/KasaBuena/actions/runs/49201843262)
  and [release PR #3](https://github.com/ryandavila/KasaBuena/actions/runs/49203801990)
  both report `check`, `container-smoke` and `e2e`. Verify Renovate PRs and
  the next release PR opening before enabling protection. See the
  [activation checklist](docs/publishing.md#enabling-main-protection).
- [x] **2. Scan dependencies and images.** Run Trivy against project dependencies
  and both built platforms before publishing. Document severity thresholds,
  handling of unfixed findings and expiry dates for exceptions.
  The [first dry run][blocked] blocked both images on pip’s vendored setuptools.
  Removed unused pip. The [corrected dry run][dry] passed both smoke tests
  and all scans. GHCR login and push were skipped.
- [ ] **3. Verify GHCR after publishing.** Check the version tag and applicable
  aliases against the expected digest. Verify both platforms, version and
  source revision. Fail visibly on missing or mismatched images.
  Verified [v1.1.0][release] and both aliases read-only.
  Fixtures cover failed lookups and incorrect digests,
  platforms and labels. Confirm post-push checks on the next approved release.
- [x] **4. Prevent tag downgrades.** Ensure older releases and overlapping runs
  cannot move `latest` or `X.Y` backwards. Test numeric version ordering,
  backports and reruns. Keep exact version tags immutable.
  Tested numeric ordering, backports, reruns and failures. Recovered aliases against
  a local registry. The [second dry run][dry] queued behind the first.
- [x] **5. Pin GitHub Actions.** Use full commit SHAs with readable version
  comments. Confirm [Renovate](renovate.json) can propose updates.
  GitHub resolved every pin. Local Renovate extraction recognized 18 version and SHA
  pairs in the workflows and composite action used by the [dry run][dry].

### Medium priority

- [x] **6. Lint workflows and scripts.** Add actionlint and ShellCheck to CI
  with a matching local command in the [justfile](justfile).
  Passed local `just ci-lint` and the [Actions lint step][dry].
- [x] **7. Limit redundant runs.** Cancel superseded PR checks and set job
  timeouts. Preserve in-flight release and publication jobs.
  Updating PR #4 [cancelled all three running jobs](https://github.com/ryandavila/KasaBuena/actions/runs/49201711879)
  and started [one replacement run](https://github.com/ryandavila/KasaBuena/actions/runs/49201770794).
  The [second publisher dry run][dry] waited for the first to finish.
- [x] **8. Save failure evidence.** Upload Playwright traces from
  `web/build/.playwright`, screenshots and test reports on failure. Verify
  that hidden directories are included and set a short retention period.
  A forced failure produced trace.zip, PNG and JUnit XML. The [workflow][dry] paths
  matched all three with the upload action’s glob library. Retention is five days.
- [ ] **9. Publish provenance and SBOMs.** Attach build attestations and a
  software bill of materials to the published image. Document how to verify
  them against the digest for each platform.
  Tested the
  [verification commands](docs/publishing.md#verify-platform-attestations) against a local
  two-platform BuildKit index. Confirm both predicates on GHCR after the next
  approved release.
- [x] **10. Share CI setup.** Extract repeated just, uv, Bun, Node and locked
  dependency installation into a composite action. Keep Playwright browser
  setup specific to the end-to-end job.
  Both [CI jobs][dry] passed with the composite action. Browser setup remains in
  e2e.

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

[blocked]: https://github.com/ryandavila/KasaBuena/actions/runs/49200426457
[release]: https://github.com/ryandavila/KasaBuena/actions/runs/49196718027
[dry]: https://github.com/ryandavila/KasaBuena/actions/runs/49200765154

Run `just ci`, `just e2e` and `just docker-smoke` for relevant changes. For a
publisher dry run, push the working branch and run
`gh workflow run publish.yml --ref <branch> -f publish=false`. Verify both
architecture checks pass and GHCR login and push are skipped. Exercise tag
selection and registry failure cases with fixtures. Confirm live publication
checks on the next approved release.
