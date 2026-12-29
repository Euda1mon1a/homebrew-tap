# Changelog

## [Unreleased]

## 2026-12-29

- Add Fettle 0.2.1 as `object-healer` with a `fettle` alias, two commands,
  a real mesh inspection check and the manifold extra.
- Add Marquetry 0.1.1 and Slipper 0.1.0. Test a colour trace and a generated
  Dock app without launching a live server.
- Upgrade cac-sign to 0.3.0 and check the installed version and form modules.
- Share the wheel generator with cac-sign. Check the source version and lock
  before writing a formula. Keep the GitHub release wheel option.
- Check each formula against the public release and its download hash.
- Run one set of Mac tests per pull request revision and another on main.

## 2026-10-27

- Upgrade cac-sign to 0.2.0 for local DOCX conversion, automatic printed-field
  suggestions and manual text entry in the review page.
- Use the checksummed wheel attached to the matching GitHub release; preserve
  all 25 dependency resources from cac-sign's lock file.
- Add an explicit GitHub wheel-source option to the formula generator. PyPI
  remains its default source.
- Explain the optional LibreOffice requirement and test imports of both new modules.
