# euda1mon1a/tap

Install one tool by its full name. Each command below installs one formula.

```sh
brew install euda1mon1a/tap/object-healer
brew install euda1mon1a/tap/marquetry
brew install euda1mon1a/tap/slipper
brew install euda1mon1a/tap/photogrep
brew install euda1mon1a/tap/cac-sign
```

| Tool | What it does | Python package |
| --- | --- | --- |
| [Fettle](https://github.com/Euda1mon1a/object-healer) | Inspect a mesh, repair a copy in Blender and check Bambu 3MF plates. Both `fettle` and `object-healer` open the workbench. | [object-healer](https://pypi.org/project/object-healer/) |
| [Marquetry](https://github.com/Euda1mon1a/marquetry) | Trace a flat logo into one SVG path per colour for a multicolour print. | [marquetry-svg](https://pypi.org/project/marquetry-svg/) |
| [Slipper](https://github.com/Euda1mon1a/slipper) | Turn a local web app into a Dock app that starts its server in Terminal and opens the browser. | Shell tool distributed through [GitHub Releases](https://github.com/Euda1mon1a/slipper/releases) |
| [photogrep](https://github.com/Euda1mon1a/photogrep) | Search Apple Photos by image content and identify the source of a photo. | [photogrep](https://pypi.org/project/photogrep/) |
| [cac-sign](https://github.com/Euda1mon1a/cac-sign) | Convert Word forms, detect printed fields, fill forms and CAC-sign locally. Run `cac-sign --setup` for Finder integration. DOCX intake requires LibreOffice. | [cac-sign](https://pypi.org/project/cac-sign/) |

Fettle, Marquetry and cac-sign use Apple silicon wheels. Marquetry and Slipper
require at least macOS Monterey. Homebrew and individual dependencies may
require newer systems.

## Fettle

You can also install the same formula with `brew install euda1mon1a/tap/fettle`.
The formula includes the manifold repair tools. Mesh repair needs Blender 4 or
later. Slicing requires a compatible installation of Bambu Studio.

```sh
fettle --version
fettle tool inspect part.stl
```

For scan cleanup, use the optional Python extras instead of installing two
sets of launchers. The PyPI project named `fettle` is unrelated.

```sh
uvx --from 'object-healer[scan,manifold]' fettle --version
```

When a command reports an older version, run `type -a fettle` to see which
launcher your shell found. To check Homebrew directly, run
`"$(brew --prefix euda1mon1a/tap/object-healer)/bin/fettle" --version`.

## Updating a release

Run `brew update` and then `brew upgrade euda1mon1a/tap/object-healer`, replacing
`object-healer` with the formula you installed.

Run `cac-sign --version` after upgrading cac-sign. Use `cac-sign --setup` to
refresh its Finder actions if you use them.

For maintainers, run `python3 .github/scripts/check_releases.py` to compare the
tap with GitHub Releases and PyPI and check the downloaded file hashes. A
weekly workflow also checks photogrep and opens a pull request for new versions.

Generate the wheel-based formulae from a clean checkout of the matching
release tag. Use Python 3.11 or newer with `packaging` and `uv` installed.

```sh
python3 .github/scripts/wheel_formula.py object-healer ../object-healer 0.2.1 Formula/object-healer.rb
python3 .github/scripts/wheel_formula.py marquetry ../marquetry 0.1.1 Formula/marquetry.rb
CAC_SIGN_WHEEL_SOURCE=github python3 .github/scripts/cac_sign_formula.py ../cac-sign 0.3.0 Formula/cac-sign.rb
```

The generator reads the dependency versions and file hashes from `uv.lock`.
The main wheel comes from PyPI by default. The cac-sign example uses the wheel
attached to its GitHub release. Before merging, build, test and audit each
changed formula. Check a fresh user installation after the merge.
