## Summary

<!-- Briefly describe what this PR changes and why. -->

## Type of Change

- [ ] Bug fix
- [ ] Privacy / Security / Hardening
- [ ] Profile or package list change (`core` / `dev` / `cyber` / `full`)
- [ ] Control Plane / OOBE / Provisioner / Control Center GUI
- [ ] Office / OSINT / DFIR / QA Testing / Emulation
- [ ] Packaging / CI / Documentation

## Verification Checklist

- [ ] All modified/added text files use Unix **LF** line endings (no `__pycache__`)
- [ ] `bash -n` / `sh -n` and `shellcheck -S error` pass
- [ ] `config/toolchains.lock` SHA256 pins verified (if upstream archives changed)
- [ ] JSON / XML / YAML configs and Calamares regression guards pass
- [ ] `black-devin-oobe --check`, `black-devin-center --check`, and `black-devin-oobe-apply --self-test` pass
- [ ] `./scripts/build-deb.sh` builds cleanly without distro-owned conffile collisions
- [ ] `./build.sh` and `./test-iso.sh smoke` + `smoke-gui` pass with zero `[FAILED]` systemd units (if ISO behavior changed)
