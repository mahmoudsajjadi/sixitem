<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# conda-forge submission notes (submit after the PyPI release)

Steps from https://conda-forge.org/docs/maintainer/adding_pkgs/ (fetched 2026-11-24):

1. Fork and clone `conda-forge/staged-recipes`, branch from `main`.
2. Create `recipes/sixitem/` with either `recipe.yaml` (v1 format, built by rattler-build) or
   `meta.yaml` (v0). `recipe.yaml` in this folder is a v1 draft; `meta.yaml` is the v0
   alternative. Submit only one.
3. Build from the PyPI sdist URL (not a git repository) and paste the SHA256 that PyPI lists.
4. Keep a `test`/`tests` section, an SPDX `license` (MIT), and remove the template comments.
5. Optional generator: `grayskull pypi --use-v1-format --strict-conda-forge sixitem`.
6. After the PR is merged, conda-forge creates `sixitem-feedstock` automatically.

The package is pure Python with no runtime dependencies, so it qualifies as `noarch: python`.
