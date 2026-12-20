# Changelog

## [1.1.3](https://github.com/ryandavila/KasaBuena/compare/v1.1.2...v1.1.3) (2026-12-20)


### Documentation

* record the 1.0 retirement and supported image scan results ([45e2f73](https://github.com/ryandavila/KasaBuena/commit/45e2f73a19546d2c64e6793a3fc626fae9f6d7e4))
* **release:** record signed v1.1.2 index and platform verification ([#10](https://github.com/ryandavila/KasaBuena/issues/10)) ([356e612](https://github.com/ryandavila/KasaBuena/commit/356e6124cac133ce011005f81b91141c178632c7))
* retire KasaBuena 1.0 and document the non-root upgrade to 1.1.2 ([f26e6d2](https://github.com/ryandavila/KasaBuena/commit/f26e6d2b0a0c44649b215334d2f02a7dbc41f1a3))

## [1.1.2](https://github.com/ryandavila/KasaBuena/compare/v1.1.1...v1.1.2) (2026-12-14)


### Bug Fixes

* **ci:** include SvelteKit virtual imports in frontend coverage ([c856381](https://github.com/ryandavila/KasaBuena/commit/c856381abd7f7bb0c867458529185eb074658108))
* **docker:** run the API without root or build tools on a read-only filesystem ([47d1084](https://github.com/ryandavila/KasaBuena/commit/47d1084abf68a58a8c7ac4e32b92dcb2406d0230))


### Documentation

* **ci:** merge v1.1.1 verification results ([#5](https://github.com/ryandavila/KasaBuena/issues/5)) ([de002ed](https://github.com/ryandavila/KasaBuena/commit/de002ed52b64d73e2a9c96f321ad284339a36c6e))
* **ci:** record release checks and v1.1.1 verification ([de002ed](https://github.com/ryandavila/KasaBuena/commit/de002ed52b64d73e2a9c96f321ad284339a36c6e))
* **ci:** record v1.1.1 publication and platform attestations ([2b3c23a](https://github.com/ryandavila/KasaBuena/commit/2b3c23aa227dc682c01b993083362e12419ea5ed))
* record protected main and prioritize product reliability work ([1d18843](https://github.com/ryandavila/KasaBuena/commit/1d188439adcdfd850d264fa1f29f07cd765a2a72))

## [1.1.1](https://github.com/ryandavila/KasaBuena/compare/v1.1.0...v1.1.1) (2026-12-14)


### Bug Fixes

* **ci:** trigger release PR checks once with a dedicated PR identity ([f5ef9b4](https://github.com/ryandavila/KasaBuena/commit/f5ef9b4d5b71a079da505a9739711450c72914b2))
* **docker:** remove pip and its vulnerable vendored dependencies ([19f1da0](https://github.com/ryandavila/KasaBuena/commit/19f1da08eae8a2b2d7ee03adfe88941baaef8e4a))
* **docker:** serialize releases and advance only eligible aliases ([5ec1960](https://github.com/ryandavila/KasaBuena/commit/5ec1960a5507fb1c70358baefd3237eecbe70d2b))


### Documentation

* add CI/CD roadmap and verification checklist ([4b265b9](https://github.com/ryandavila/KasaBuena/commit/4b265b96450e4def218b1e215154abf004b0dc13))
* **ci:** define main protection verification gates ([3fd334d](https://github.com/ryandavila/KasaBuena/commit/3fd334d95c668177def46e439829d98bd53af893))
* **ci:** record PR check names and verified cancellation ([e1f931f](https://github.com/ryandavila/KasaBuena/commit/e1f931f311322d698c277a5021b27ea771d50a73))
* **ci:** record verification results and remaining live checks ([2455774](https://github.com/ryandavila/KasaBuena/commit/2455774f5b9cfaa69abb6e182dc8934443d63a1d))
* **release:** clarify personal repository token ownership ([6429a8e](https://github.com/ryandavila/KasaBuena/commit/6429a8e8d9a58eaa35c49e9c1e66aa9d03dc4165))
* **release:** walk through scoped release PR token setup ([4b8b082](https://github.com/ryandavila/KasaBuena/commit/4b8b0821d2531c673a62827aad3e9212fc58864f))

## [1.1.0](https://github.com/ryandavila/KasaBuena/compare/v1.0.0...v1.1.0) (2026-12-14)


### Features

* **backup:** include vacation settings and recover interrupted restores ([dd0fc07](https://github.com/ryandavila/KasaBuena/commit/dd0fc070db42d0b1e34f050dd8ca3f6327833fdc))
* **diagnostics:** expose readiness and device health ([196ada7](https://github.com/ryandavila/KasaBuena/commit/196ada797019c1a1dc912c9ea64c8455542818a7))
* **diagnostics:** retain job and webhook outcomes ([ae4bdff](https://github.com/ryandavila/KasaBuena/commit/ae4bdff5076f067c985def2f6673c079cb3b43ed))
* **discovery:** expose scan outcomes and unsupported hosts ([e015538](https://github.com/ryandavila/KasaBuena/commit/e015538d7eaffaca00dccd13afbc81d1b369d3ed))
* **logging:** add structured logs and request correlation ([be13f80](https://github.com/ryandavila/KasaBuena/commit/be13f800aefb37f212b507458b73bdc706e1f2b2))
* **schedules:** configure the automation timezone and preview upcoming runs ([fe9524b](https://github.com/ryandavila/KasaBuena/commit/fe9524baa63e6a443c87e0eec45f35112f58bd37))
* upgrade to Python 3.15 ([f06af0a](https://github.com/ryandavila/KasaBuena/commit/f06af0ac110d85e3291a709e693ccb7c1718e942))
* **web:** correlate API errors and report client failures ([fd2a1b1](https://github.com/ryandavila/KasaBuena/commit/fd2a1b104f0b3900b61e2ccb552928e4b88640b7))
* **workers:** retry failed background tasks and report their status ([81bdfb0](https://github.com/ryandavila/KasaBuena/commit/81bdfb02b7c9217d8857732cce655a66ab1051df))


### Bug Fixes

* **docker:** use installed dependencies at startup ([d313688](https://github.com/ryandavila/KasaBuena/commit/d31368899f0f1fd60d9a8ebb17bbfe11d0883590))


### Documentation

* **discovery:** explain compatibility and credential requirements ([8b98d57](https://github.com/ryandavila/KasaBuena/commit/8b98d57db3e5a8c747b8feab358cb08950415aa7))

## 1.0.x — end of life (2026-12-14)

Support, security patches and scheduled image scans have ended for 1.0.x.
The existing `v1.0.0` Git tag and GHCR tags `1.0` and `1.0.0` are preserved.
[Upgrade to 1.1.2](README.md#upgrade-from-10-to-112) and check that the
non-root container can write existing data and logs.
