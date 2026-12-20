# Dependency updates

The hosted Renovate app reads [renovate.json](../renovate.json) on the default
branch. It needs repository access. The Dependency Dashboard issue shows
pending work when the app is active.

- Routine PRs open on Mondays from midnight to 6 a.m. in New York.
- Python packages, frontend packages, Docker images and GitHub Actions each
  get separate patch and minor groups. Keep Vitest and its coverage provider
  together. Review all action updates manually because workflows handle release
  credentials. Only routine Python dependency, Bun and Docker image patches
  qualify for Renovate-managed auto-merge after all required checks pass.
  GitHub native auto-merge is off. Renovate must rebase outdated PRs.
- Review minor updates, individual major updates and weekly lockfile
  maintenance manually. Review Python runtime changes together across
  `.python-version`, the Docker image and the project minimum. CI uses the
  checkout's Python pin. Check the Ruff target and classifier on minor upgrades.
- GitHub vulnerability alerts bypass the weekly window and open for review
  on the next Renovate run. Keep Dependabot alerts enabled.
- Keep both Python development dependency lists and Renovate on ty 1.5.x.
- Keep TypeScript 6 for `typescript-eslint` until it supports TypeScript 7.
  The native checker uses TypeScript 7.1 or later through the
  `@typescript/native` alias and `@sveltejs/ts-content-mapper`.

Run `just ci`, `just e2e` and `just docker-smoke` to reproduce the checks.
CI installs from both committed lockfiles. To update dependencies locally,
regenerate the affected lockfile with uv or Bun and commit it with its manifest.
