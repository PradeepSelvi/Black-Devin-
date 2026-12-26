# Contributing to Black Devin

Thank you for contributing to **Black Devin**!

## Development Standards

- **Unix LF Line Endings:** Every text, script, YAML, JSON, XML, and Markdown file must use LF (`\n`). `.gitattributes` enforces this automatically; verify before committing and remove any `__pycache__` directories.
- **Keep Base ISO Lean & Modular:** Put core packages in `config/package-lists/custom.list.chroot`, domain packs in their dedicated `.list.chroot` files (`dev-languages`, `dev-testing`, `office-docs`, `dfir-osint`, `lab-runtime`, `reverse-engineering`, `security-observability`, `ides-desktop`), profile tools in `config/profiles/{dev,cyber}.list`, and heavy optional suites in `config/includes.chroot/usr/local/bin/black-devin-setup`.
- **Zero Unwanted Daemons:** Packages whose `Recommends:` pull in MTAs (`exim4`) or geolocation services (`geoclue-2.0`) must be installed with `--no-install-recommends` inside `config/hooks/normal/0100-custom-setup.hook.chroot` (and heavy/opt-in services disabled at boot).
- **Supply-Chain Pinning:** Pin upstream archives downloaded during ISO builds inside `config/toolchains.lock` with exact 64-hex SHA256 checksums.
- **No Distro-Owned File Collisions in `black-devin-base`:** Never package files owned by upstream Debian packages (such as `/etc/calamares/modules/welcome.conf` or `/etc/bluetooth/main.conf`) inside `scripts/build-deb.sh`. Edit them idempotently in chroot hooks instead.
- **Never Commit Large Binaries:** Never commit `*.iso`, `*.sha256`, `*.sbom.cdx.json`, `*.packages.txt`, `*.qcow2`, `*.deb`, or `build.log`.

## Running Local Validation

Before opening a pull request, run the same checks enforced by `.github/workflows/ci.yml`:

```bash
# 1. Shell syntax & lint
bash -n build.sh configure.sh test-iso.sh scripts/build-deb.sh config/toolchains.lock \
  config/hooks/normal/*.hook.chroot \
  config/includes.chroot/usr/local/bin/{black-devin-ctl,black-devin-setup,black-devin-panel-status,black-devin-panic,adlab,adlab-avd} \
  config/includes.chroot/usr/local/sbin/{black-devin-bootloader-config,black-devin-postinstall,black-devin-provision,black-devin-mount-harden} \
  config/includes.chroot/etc/bash_completion.d/black-devin

shellcheck -S error build.sh configure.sh test-iso.sh scripts/build-deb.sh config/toolchains.lock \
  config/hooks/normal/*.hook.chroot \
  config/includes.chroot/usr/local/bin/{black-devin-ctl,black-devin-setup,black-devin-panel-status,black-devin-panic,adlab,adlab-avd,black-devin-oobe-session,install-black-devin,firefox-lab} \
  config/includes.chroot/usr/local/sbin/{black-devin-bootloader-config,black-devin-postinstall,black-devin-provision,black-devin-mount-harden,black-devin-oobe-handoff-cleanup}

# 2. Python syntax & headless GUI self-tests
PYTHONPATH=config/includes.chroot/usr/local/lib/black-devin-oobe \
  python3 config/includes.chroot/usr/local/bin/black-devin-oobe --check
PYTHONPATH=config/includes.chroot/usr/local/lib/black-devin-center \
  python3 config/includes.chroot/usr/local/bin/black-devin-center --check
python3 config/includes.chroot/usr/local/sbin/black-devin-oobe-apply --self-test

# 3. Build & inspect black-devin-base .deb
bash ./scripts/build-deb.sh /tmp/bd-deb-check
dpkg-deb --info /tmp/bd-deb-check/black-devin-base_*.deb
rm -rf /tmp/bd-deb-check
```

## Full ISO Testing (Linux / WSL2)

```bash
sudo ./build.sh
sudo ./test-iso.sh smoke
sudo ./test-iso.sh smoke-gui
```

Both `smoke` and `smoke-gui` must pass with **zero `[FAILED]` systemd units**.

## Code of Conduct

Participation in this project is governed by our [Code of Conduct](CODE_OF_CONDUCT.md).
