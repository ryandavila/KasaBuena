# Releasing KasaBuena

**Merge the Release Please PR when you want to ship.** Leave it open to collect
more changes. Use conventional commits on `main`. A `fix:` normally bumps the
patch version, a `feat:` bumps the minor version and a breaking change bumps
the major version.

## Normal release

1. On each push to `main`, [Release Please](../.github/workflows/release-please.yml)
   runs the shared CI suite. After it passes, Release Please opens or updates
   a PR when there are releasable changes. The starting point is tag `v1.0.0`.
2. Review the changelog and proposed version. Check that CI passed on the PR's
   latest commit. Release PRs use the same pull_request CI as human
   and Renovate PRs. There is no additional branch dispatch.
3. Merge the PR with its release title and labels intact. After main CI passes,
   Release Please creates the GitHub release and `vX.Y.Z` tag, then dispatches
   [Publish container](../.github/workflows/publish.yml) on that tag.
4. Check **Publish container** separately. It runs CI on the tag, verifies the
   version and builds a multi-platform image. The runner starts each platform
   (AMD64 natively and ARM64 under QEMU) and checks the architecture, readiness,
   API and frontend. Both tests must pass before it pushes the tested image to
   `ghcr.io/ryandavila/kasabuena` with tag `X.Y.Z` and eligible aliases.
   The GitHub release can appear before the images are available.

## Set up release PR checks

Before merging the workflow, sign in as the personal repository owner.
GitHub [limits fine-grained tokens for collaborators](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).
New release PRs will be authored by the token owner.

1. [Create a fine-grained token](https://github.com/settings/personal-access-tokens/new).
   Name it `KasaBuena release PRs`, choose `ryandavila` as resource owner,
   and set an expiration. Rotate the token before that date.
2. Choose **Only select repositories** and select **KasaBuena**. Give
   **Contents**, **Issues** and **Pull requests** read and write access.
   Keep the required read-only Metadata permission and leave other permissions
   unset.
3. Generate the token. Copy it directly into a [new Actions repository
   secret](https://github.com/ryandavila/KasaBuena/settings/secrets/actions/new)
   named `RELEASE_PR_TOKEN`. Keep the token out of logs, issues and chat.
4. Confirm the secret name appears in repository settings. After merge,
   check that Release Please updates the release branch and that its latest
   commit gets one CI run without approval. Repeat when a new release PR opens.

GitHub requires approval for PR events generated with
`GITHUB_TOKEN`, so the PR step fails explicitly if the secret is absent.
Tagging and the publisher dispatch still use `GITHUB_TOKEN` to avoid a
second tag-triggered publication. Only the publishing job needs package
write access. The GHCR package must be linked to this repository and public
for anonymous pulls.

## Validation and recovery

- To validate both architectures without uploading, run **Publish container**
  on `main` with **publish** unchecked. This runs both smoke tests and skips
  GHCR login and push. For a local native build use `just docker-smoke`.
  To test a loaded image, run `bash scripts/container-smoke.sh IMAGE linux/amd64`
  or use `linux/arm64` on a compatible host.
- If a release exists but the image failed, rerun its failed publishing job.
  If dispatch failed, use the existing tag, for example
  `gh workflow run publish.yml --ref vX.Y.Z -f publish=true`. The publisher
  serializes writes across versions.
  It verifies and reuses an existing exact tag for the same revision.
  Only the highest stable version advances `latest`, and only the highest
  patch on each line advances `X.Y`. Keep this workflow the sole writer.
  A branch cannot publish, even with the input enabled.
- Verify the multi-platform image with
  `docker buildx imagetools inspect ghcr.io/ryandavila/kasabuena:X.Y.Z`.
  Manually pushed stable tags also trigger publishing. Never move existing tags.

## Version files

The Python strategy updates `pyproject.toml` and the changelog. The manifest
tracks the root package. The extra-file rules update the Compose image default
and the KasaBuena package in `uv.lock`. Keep the Compose version marker.
The TOML updater wraps scalar fields, so the package selector matches
`name.value`. Verify that selector when upgrading Release Please.

Run `just check-version` to check the four versions. For local repair,
`just sync-version` derives the other files from `pyproject.toml`.
`just set-version X.Y.Z` is a manual fallback. Neither command tags or
publishes. Use the release PR for routine bumps.

## Enabling main protection

Wait for a human PR, a Renovate PR and both opening and updating a release
PR. On each head, use `gh pr checks NUMBER` to confirm one successful
`check`, `container-smoke` and `e2e` from GitHub Actions. Require those
job names on main, without the reusable workflow's `ci /` prefix. Require
a PR, select the owner's agreed bypass policy and keep Renovate outside
the bypass list. On a disposable PR with a failing check confirm GitHub
reports BLOCKED and automerge cannot complete. Close it without merging.

## Release scans

Trivy gates dry runs and publication on fixable HIGH and CRITICAL
vulnerabilities in repository dependencies (including development tools)
and each locally exported image. Scanner errors block publication. Unfixed
findings are deferred until a fix exists. Any exception in `.trivyignore`
must have a review comment with owner and reason, and an `exp:YYYY-MM-DD`
expiry on the CVE line within 30 days. Renew only after review.

## Verify platform attestations

BuildKit includes SLSA provenance and SPDX SBOM statements in the tested
OCI index. Use the expected index digest from the release build. With
`crane`, `jq` and Bash, check that each statement names its platform
manifest as a subject. This verifies the digest binding. These BuildKit
statements do not independently authenticate the publisher.

```bash
set -euo pipefail
image=ghcr.io/ryandavila/kasabuena
index=$(crane manifest "$image@${DIGEST:?set the expected sha256 index digest}")
for arch in amd64 arm64; do
  platform=$(jq -er --arg a "$arch" '.manifests[] |
    select(.platform.os=="linux" and .platform.architecture==$a).digest' <<<"$index")
  att=$(jq -er --arg d "$platform" '.manifests[] |
    select(.annotations["vnd.docker.reference.digest"]==$d).digest' <<<"$index")
  layers=$(crane manifest "$image@$att")
  for predicate in https://slsa.dev/provenance/ https://spdx.dev/Document; do
    blob=$(jq -er --arg p "$predicate" '.layers[] |
      select((.annotations["in-toto.io/predicate-type"] // "") | startswith($p)).digest' <<<"$layers")
    crane blob "$image@$blob" | jq -e --arg p "$predicate" --arg d "${platform#sha256:}" \
      '(.predicateType | startswith($p)) and any(.subject[]; .digest.sha256==$d)'
  done
done
```
