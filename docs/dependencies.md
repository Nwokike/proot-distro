# Python dependencies and how to update them

The Flet packages move together. `pyproject.toml` uses floors (`>=`) and
`uv.lock` pins the resolved set; the Flet extensions declare their own `flet`
requirement, so a range that resolves a different core can fail the build or
the device. Move all Flet packages in one commit.

## Runtime set

| Package | Pin | Why |
|---|---|---|
| `flet` | `>=1.1.4` | UI framework |
| `flet-ads` | `>=1.1.4` | banner/interstitial/consent |
| `flet-notifications` | `>=1.1.4` | foreground service + notifications |
| `flet-audio-recorder` | `>=1.1.4` | RECORD_AUDIO grant |
| `flet-terminal` | `>=0.4.2` | terminal widget; depends on bare flet |
| `flet-x11` | `0.1.3`, release wheel URL + sha256 | Termux:X11/Xlorie native display (prebuilt AAR + Activity; GPL-3.0). `uv.lock` and CI pin the exact wheel and hash; the Android build consumes the same wheel through `PIP_FIND_LINKS`. |
| `proot-distro` | `>=5.11.0` | container engine (pure Python orchestrator) |
| `httpx` | `>=0.29.0` | release-feed check |

Everything else (anyio, httpcore, h11, certifi, idna, msgpack, repath, six,
oauthlib, tzdata, …) is a transitive of the above. The full resolved graph is
`uv.lock`; the license/provenance table is generated into
`THIRD-PARTY-SOURCES.md`.

The native payload wheels (`flet-proot`, `flet-pulseaudio`, `flet-qemu`) are
declared under `[tool.flet.android].dependencies` by name only. Their versions
are the pins in the wheel builders (`scripts/build_flet_*_wheel.py`); CI builds
them into `wheels/` and `flet build` resolves them from `PIP_FIND_LINKS`. A
release artifact must be reproducible; the ordinary Python dependencies are not
pinned beyond the resolved `uv.lock`.

## Update procedure

1. Edit the Flet package floors in `pyproject.toml` together.
2. `uv lock` (or `uv lock --upgrade-package <name>`), then `uv sync`.
3. Bump `README.md`'s Flet badge if the family version changed.
4. Run the gates:
   ```sh
   uv run ruff check src tests scripts
   uv run ruff format --check src tests scripts
   uv run python -m pytest -q -m "not live"
   for f in $(find src -name "*.py"); do uv run --no-sync python tests/check_flet_api.py "$f"; done
   ```
5. `tests/test_imports_vs_deps.py` enforces that `src/` only imports declared
   dependencies; `tests/test_version_sync.py` enforces the app version identity.
6. Ship: commit, delete + re-push the `v*` tag (CI builds the wheels and APKs).

## Rules learned the hard way

- Never add a Python package that has native code without checking for an
  Android wheel on `pypi.flet.dev`/PyPI. `flet-x11` is GPL-3.0 and vendors
  Termux:X11; its own repository carries the corresponding source and pins.
- `flet-desktop`, `flet-cli`, `pytest`, `ruff` are dev-only; a guard test
  forbids importing them from `src/`.
- `jnius` is provided by the Flet/serious_python runtime. It is also declared
  as `pyjnius` under `[tool.flet.android].dependencies` because flet-x11's
  Activity bridge imports it; it is not a uv dependency.
- `certifi` is transitive but functionally required (OCI TLS via
  `SSL_CERT_FILE`).
- Termux rotates its `.deb` pool. Build every payload wheel locally with the
  current pins before retagging; a stale pin fails CI with HTTP 404.
