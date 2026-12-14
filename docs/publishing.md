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
second tag-triggered publication. Only the publisher and signing jobs need package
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

The [active main ruleset](https://github.com/ryandavila/KasaBuena/rules/29447896)
requires an up-to-date PR with resolved discussions and GitHub Actions checks
`check`, `container-smoke` and `e2e`. Nobody has bypass, including admins.
No second reviewer is required. Keep Renovate under the same rules.
Before renaming jobs, update the ruleset in stages so the old checks
continue running until the replacements are available.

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

## Verify signed release identity

Starting with the first release built from the signing workflow, the separate
`sign` job signs the published index digest using GitHub Actions OIDC.
The index binds both platform manifests and their BuildKit statements.
Check the signing job before treating a release as verified. v1.1.1 predates
signing. To verify a later release, use the index digest from the build and
the commit of the trusted Git tag in your local checkout.

```bash
repo=ryandavila/KasaBuena
gh attestation verify "oci://ghcr.io/ryandavila/kasabuena@${DIGEST:?set index digest}" \
  --repo "$repo" --signer-workflow "$repo/.github/workflows/publish.yml" \
  --source-ref "refs/tags/${TAG:?set release tag including v}" \
  --source-digest "$(git rev-parse "$TAG^{commit}")" --deny-self-hosted-runners
```

If signing fails, rerun the failed signing job on the original build. A full
rerun with a different digest will only verify existing provenance for the
immutable release. Never move an exact tag to repair a missing signature.

## Scheduled image checks

The read-only [rescan workflow](../.github/workflows/rescan.yml) runs Tuesdays
at 12:17 UTC and on manual dispatch. It resolves supported numeric `X.Y`
aliases starting at 1.1, checks that `latest` matches a supported index,
scans both platforms by digest, and combines identical findings
across releases and architectures in a single job summary. A scanner error
or fixable HIGH/CRITICAL finding fails that run. It opens no issues. Check the
affected lines and fixed versions before preparing a patch or advising an
upgrade.

The [1.0 line is retired](../README.md#upgrade-from-10-to-112). Keep
`v1.0.0`, `1.0` and `1.0.0` intact. Do not publish new 1.0 patches or point
its alias at a newer line. Future releases are included automatically.
When retiring another line, update `MIN_SUPPORTED_LINE` in
[scripts/rescan.py](../scripts/rescan.py) and its tests.

With crane and Trivy on PATH, reproduce it with `python3 -m scripts.rescan`.
