# KasaBuena roadmap

## CI/CD

The primary release checks are verified. See the [product and performance
review](docs/product.md) for application priorities and the follow-ups below
for work awaiting deployment or a release.

### Current baseline

[Release Please](.github/workflows/release-please.yml) runs [shared CI](.github/workflows/ci.yml)
on main, manages the release PR and dispatches [Docker publishing](.github/workflows/publish.yml)
on the release tag. The publisher tests AMD64 natively and ARM64
under QEMU before pushing. The [v1.1.2 verification](#v112-verification)
covers signed index provenance and both platform SBOMs. See the
[release and recovery guide](docs/publishing.md).

### Release PR checks

- [x] Resolve the duplicate CI run before requiring checks on main.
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
  - [x] [Release Please](https://github.com/ryandavila/KasaBuena/actions/runs/49206554125)
    opened [PR #8](https://github.com/ryandavila/KasaBuena/pull/8) with
    [one successful automatic run](https://github.com/ryandavila/KasaBuena/actions/runs/49206740383)
    and no manual approval.

### High priority

- [x] **1. Protect main.** Verify check names on ordinary, Renovate and release
  PRs, then require passing checks before merge. Confirm the owner's preference
  for direct pushes before changing bypass permissions. Test that failing
  checks block automerge.
  [Ordinary PR #4](https://github.com/ryandavila/KasaBuena/actions/runs/49201843262)
  and [release PR #3](https://github.com/ryandavila/KasaBuena/actions/runs/49203801990)
  use the same `check`, `container-smoke` and `e2e` jobs as
  [Renovate PR #6](https://github.com/ryandavila/KasaBuena/pull/6).
  [Main rules](https://github.com/ryandavila/KasaBuena/rules/29447896)
  require an up-to-date PR with all three checks and no bypass, even for admins.
  [Probe #7](https://github.com/ryandavila/KasaBuena/pull/7) was blocked with
  one failed check and two passing checks, then closed without merging.
  Native auto-merge is off. Renovate handles eligible patches.
- [x] **2. Scan dependencies and images.** Run Trivy against project dependencies
  and both built platforms before publishing. Document severity thresholds,
  handling of unfixed findings and expiry dates for exceptions.
  The [first dry run][blocked] blocked both images on pip’s vendored setuptools.
  Removed unused pip. The [corrected dry run][dry] passed both smoke tests
  and all scans. GHCR login and push were skipped.
- [x] **3. Verify GHCR after publishing.** Check the version tag and applicable
  aliases against the expected digest. Verify both platforms, version and
  source revision. Fail visibly on missing or mismatched images.
  The [publisher][publish] verified all three tags after pushing. Independent
  GHCR reads confirmed the build digest, source, revision and version on
  both platforms. See [v1.1.1 verification](#v111-verification).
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
- [x] **9. Publish provenance and SBOMs.** Attach build attestations and a
  software bill of materials to the published image. Document how to verify
  them against the digest for each platform.
  Verified the [published statements][publish] against both platform
  digests using the [verification guide](docs/publishing.md#verify-platform-attestations).
- [x] **10. Share CI setup.** Extract repeated just, uv, Bun, Node and locked
  dependency installation into a composite action. Keep Playwright browser
  setup specific to the end-to-end job.
  Both [CI jobs][dry] passed with the composite action. Browser setup remains in
  e2e.

### Follow-ups

[PR #9](https://github.com/ryandavila/KasaBuena/pull/9) adds these changes.
The [publisher dry run](https://github.com/ryandavila/KasaBuena/actions/runs/49207119269)
passed both hardened platform tests, Trivy and the check summary. Publishing
and signing were skipped.

- [x] **11. Track coverage.** Report pytest and Vitest coverage on PRs and
  establish baselines before enforcing regression limits.
  `just coverage` reports line coverage for all API modules and frontend
  TypeScript and Svelte sources. Initial local baseline was 93.06% (2936/3155)
  and 22.39% (411/1836). No minimum is enforced.
- [x] **12. Evaluate native ARM64 runners.** Compare runtime, cost and reliability
  with QEMU while preserving the requirement to publish the tested images.
  [Three trials per runner](https://github.com/ryandavila/KasaBuena/actions/runs/49206636798)
  used the same v1.1.1 index. All six passed. Native ARM64 median smoke time
  was 2.428 s versus 29.292 s under QEMU, excluding setup and pull. Both
  [standard public runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
  have no per-minute charge. Keep QEMU for publication until a full comparison
  includes transferring the exact tested image between runners. Three trials
  are insufficient to establish long-term reliability.
- [x] **13. Summarize releases.** Include digests, pull commands, platform
  results and release links in the GitHub Actions job summary.
  Added dry-run results and publication details using the verified registry
  digest, including recovery when a rebuild differs from the original.
  The [live summary step][publish112] passed. Reproduced the summary writer
  locally with the verified v1.1.2 digests to check the release URL and all
  four pull commands. GitHub’s rendered summary was unavailable anonymously.
- [ ] **14. Schedule rescans.** Periodically scan published images for newly
  disclosed vulnerabilities and report actionable findings without duplicates.
  [Tuesday scans](.github/workflows/rescan.yml) cover supported lines starting
  at 1.1. The [manual verification](https://github.com/ryandavila/KasaBuena/actions/runs/49216643348)
  scanned both 1.1.2 platforms once across `1.1` and `latest`, with zero fixable
  high or critical findings. Confirm the first scheduled event separately.

### Release hardening

- [x] Confirm [signed index provenance](docs/publishing.md#verify-signed-release-identity)
  for [v1.1.2][release112]. Verified the signature and workflow identity
  independently. The v1.1.1 image predates signing.
- [x] Retire 1.0.x effective December 14, 2026. The
  [previous scan](https://github.com/ryandavila/KasaBuena/actions/runs/49208100872)
  flagged 34 fixable high or critical package-version findings on 1.0.
  The historical `v1.0.0` Git tag and GHCR `1.0` and `1.0.0` tags remain intact.
  Follow the [1.1.2 upgrade guide](README.md#upgrade-from-10-to-112).
  An isolated migration retained energy history and confirmed non-root
  database and log writes on the published 1.1.2 image.

### Verification

[release112]: https://github.com/ryandavila/KasaBuena/releases/tag/v1.1.2
[publish112]: https://github.com/ryandavila/KasaBuena/actions/runs/49209982574/job/151387633289
[blocked]: https://github.com/ryandavila/KasaBuena/actions/runs/49200426457
[publish]: https://github.com/ryandavila/KasaBuena/actions/runs/49204417444
[dry]: https://github.com/ryandavila/KasaBuena/actions/runs/49200765154

Run `just ci`, `just e2e` and `just docker-smoke` for relevant changes. For a
publisher dry run, push the working branch and run
`gh workflow run publish.yml --ref <branch> -f publish=false`. Verify both
architecture checks pass and GHCR login and push are skipped. Exercise tag
selection and registry failure cases with fixtures. Repeat the registry and attestation
checks below after each approved release.

#### v1.1.2 verification

[PR #8](https://github.com/ryandavila/KasaBuena/pull/8) merged as
[`3a69305`](https://github.com/ryandavila/KasaBuena/commit/3a69305532bdf77138cdca5c5dce81752d88a05f).
[Release Please](https://github.com/ryandavila/KasaBuena/actions/runs/49209786315)
created [v1.1.2][release112] at that commit. The [publisher][publish112] passed
both smoke tests and Trivy scans. Independent GHCR reads confirmed `1.1.2`,
`1.1` and `latest` matched the tested index. The `1.1.1` digest stayed unchanged.

```text
ghcr.io/ryandavila/kasabuena@sha256:02739477288a4035f721dd3b8396c752abaa48f93dbc473ad1c9d5901a23a717
```

The [signing job](https://github.com/ryandavila/KasaBuena/actions/runs/49209982574/job/151389517414)
signed the index. Independent `gh attestation verify` checks confirmed the
[SLSA v1 attestation](https://github.com/ryandavila/KasaBuena/attestations/80772320)
for that digest came from a GitHub-hosted runner executing
`ryandavila/KasaBuena/.github/workflows/publish.yml@refs/tags/v1.1.2`
at the release commit.

| Linux platform | Manifest digest | BuildKit provenance | SBOM |
| --- | --- | --- | --- |
| amd64 | `sha256:5c1fed24bb991f8c895b932b7a6051a587ac9f5198cbef70a84bd8b12614db52` | SLSA v1 | SPDX 2.3 (130 entries) |
| arm64 | `sha256:7310fe189588f0d5ea5849c8de539b20bea1d73cfcfb4c48822ab88f4fc0d7ef` | SLSA v1 | SPDX 2.3 (130 entries) |

The signed index binds both platform images and their attestation manifests.
Recomputed the descriptor hashes and verified each statement named its
platform digest. Both provenance records matched the release revision and
both inventories listed KasaBuena 1.1.2.

#### v1.1.1 verification

[PR #3](https://github.com/ryandavila/KasaBuena/pull/3) merged as `632bc3b`.
[Release Please](https://github.com/ryandavila/KasaBuena/actions/runs/49204251768)
created [v1.1.1](https://github.com/ryandavila/KasaBuena/releases/tag/v1.1.1).
The [Docker workflow][publish] passed both smoke tests and all Trivy scans.
GHCR tags `1.1.1`, `1.1` and `latest` resolved to the same tested index at publication.

```text
ghcr.io/ryandavila/kasabuena@sha256:96b3cc45e7f6325dc710808f7442a0057a084d1c0e88151a37cdea4eb91e55dc
```

| Linux platform | Manifest digest | Provenance | SBOM |
| --- | --- | --- | --- |
| amd64 | `sha256:cbc2b1c49e37f3651bfc58f346485e2a33495a28924a92e83e2bc4bdc7963e7b` | SLSA v1 | SPDX-2.3 (696 entries) |
| arm64 | `sha256:3639ef267b10a0bbf4aadbe11d3d463809e579b2693666acfe89dabb482fb3cd` | SLSA v1 | SPDX-2.3 (696 entries) |

Both statements named the corresponding platform manifest as a subject.
Each provenance recorded the tagged revision and both inventories included
KasaBuena 1.1.1. These checks verify digest bindings and statement contents.
They do not authenticate a signing identity.
