# Contributing to Black Devin

Thank you for contributing to **Black Devin**!

## Development Standards

- **Unix LF Line Endings:** Every text, script, and config file must use LF (`\n`). `.gitattributes` enforces this automatically; verify on Windows/WSL before committing.
- **Keep Base ISO Lean:** Add core tools to `config/package-lists/custom.list.chroot`, profile-specific tools to `config/profiles/{dev,cyber}.list`, and heavy IDEs/SDKs/wordlists to `config/includes.chroot/usr/local/bin/black-devin-setup`.
- **Single Source of Truth:** When adding or editing files owned by `black-devin-base`, update `scripts/build-deb.sh` and `packages/black-devin-base/DEBIAN/conffiles` accordingly.

## Running Local Validation

Before opening a pull request, run the same checks as CI:

```bash
# Shell syntax & lint
bash -n build.sh configure.sh test-iso.sh scripts/build-deb.sh \
  config/hooks/normal/0100-custom-setup.hook.chroot \
  config/includes.chroot/usr/local/bin/black-devin-ctl \
  config/includes.chroot/usr/local/bin/black-devin-setup \
  config/includes.chroot/etc/bash_completion.d/black-devin
sh -n config/includes.chroot/usr/local/bin/install-black-devin \
  config/includes.chroot/usr/local/bin/firefox-lab \
  config/includes.chroot/lib/live/config/9991-black-devin-groups
shellcheck -S error build.sh configure.sh test-iso.sh scripts/build-deb.sh

# Build & inspect .deb package
bash ./scripts/build-deb.sh dist
dpkg-deb --info dist/black-devin-base_*.deb
dpkg-deb --contents dist/black-devin-base_*.deb
```

## Full ISO Testing (Linux / WSL2)

```bash
sudo ./build.sh
sudo ./test-iso.sh smoke
```

For interactive installer testing on a virtual disk:

```bash
sudo ./test-iso.sh uefi --disk ./test-install.qcow2
```

## Commit Guidelines

Use clear, concise commit messages describing *what* changed and *why*. Never commit `*.iso`, `*.sha256`, `*.sbom.cdx.json`, `*.packages.txt`, `*.qcow2`, `*.deb`, or `build.log`.
