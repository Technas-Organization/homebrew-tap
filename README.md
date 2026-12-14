# Technas Homebrew tap

The `technas` command (WhatsApp bots, payments, accounts, AI), for macOS and Linux:

```bash
brew install technas-organization/tap/technas
technas --version
```

Update: `brew upgrade technas`. Remove: `brew uninstall technas`.

The formula installs [technas-python](https://github.com/Technas-Organization/technas-python) in its
own virtualenv. Every package is pinned with its checksum. Other ways to install (pip, npm, install
script) are in the README of that repository.

## How the formula is kept up to date

`Formula/technas.rb` is written by `scripts/update_formula.py`. The release workflow of
technas-python runs it at each `vX.Y.Z` tag and pushes the result here. By hand:

```bash
python3 scripts/update_formula.py 0.5.0
```
