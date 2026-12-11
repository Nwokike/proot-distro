# Release process

One page, so nothing is folklore.

## Version truth

Four places must agree before a release (CI's `quality` job fails otherwise):

| Where | Field |
| --- | --- |
| `pyproject.toml` | `project.version`, `tool.flet.build_number` |
| `src/core/constants.py` | `APP_VERSION`, `APP_BUILD_NUMBER` |
| workflow env | `BUILD_VERSION`, `BUILD_NUMBER` fallbacks |
| `version.json` | `version` + `build_number` (held back until the release is live) |

`version.json` is gitignored. Keep it out of the repository until the draft
release is published; a feed ahead of the shipped build tells installed users
to update to a version that does not exist yet.

## Checklist before tagging

```sh
uv sync --frozen --group dev
uv run ruff check src tests scripts/*.py
uv run ruff format --check src tests scripts/*.py
uv run pytest -q -m "not live"
for f in $(find src -name "*.py"); do uv run --no-sync python tests/check_flet_api.py "$f"; done
uv run python scripts/generate_third_party_sources.py && git diff --exit-code -- THIRD-PARTY-SOURCES.md
```

Build every payload wheel locally with the current Termux pins before tagging;
the pool rotates and a stale pin fails CI with HTTP 404:

```sh
uv run python scripts/build_flet_proot_wheel.py --out wheels
uv run python scripts/build_flet_pulseaudio_wheel.py --out wheels
uv run python scripts/build_flet_qemu_wheel.py --out wheels
```

Then an **independent verifier** pass on the exact tree: a fresh reviewer checks
every Flet constructor keyword against the installed package, reads the full
diff for behavioural regressions, verifies every changelog/README claim against
the code, and must return PASS. Only then commit and tag.

## Building and releasing

`flet build` never runs locally. Push the commit, then **delete and re-push the
`v*` tag**; that triggers GitHub Actions:

```bash
git push
git tag -d v2.0.0 && git push origin :refs/tags/v2.0.0
git tag v2.0.0 && git push origin v2.0.0
```

The workflow creates a **draft** release, builds the payload wheels, the split
APK and the AAB, and uploads them to that draft. It never publishes.

After CI succeeds:

1. Inspect the draft assets: APKs under the 64 MiB budget, every native payload
   present per ABI, merged manifest contains the `:x11` components, 16 KiB
   alignment passes, THIRD-PARTY-SOURCES.md is attached.
2. Install the draft APK and run `docs/testing.md` on the device.
3. Only after device PASS, edit the draft:
   ```bash
   gh release edit v2.0.0 --draft=false --prerelease=false --latest \
     --title "Proot Distro X11 2.0.0"
   ```
4. Upload the AAB from the draft to Play Console with the same notes.
5. Add the final `version.json` to `main` (force-add; it is gitignored), push,
   and verify the raw feed URL and the in-app update check.
6. Delete the old v1.3.0 draft release; keep its tag for history.

## Release notes

The GitHub release body is generated, never written by hand:

1. `src/core/changelog.py` `CHANGELOG[version]` is the same entry the in-app
   Release notes dialog shows.
2. `scripts/generate_release_notes.py` renders it to `release_notes.md`.
3. The workflow's `prepare-release` job uploads that file as `body_path`.

So: edit the changelog, tag, and both the app and the GitHub release show the
same notes.
