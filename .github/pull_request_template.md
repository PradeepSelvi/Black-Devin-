## Summary

<!-- Briefly describe what this PR changes and why. -->

## Type of Change

- [ ] Bug fix
- [ ] Core OS / Security hardening
- [ ] Profile package change (`core` / `dev` / `cyber` / `full`)
- [ ] `black-devin-ctl` / `black-devin-setup` CLI
- [ ] Packaging / CI / Documentation

## Verification Checklist

- [ ] All modified/added text files use Unix **LF** line endings
- [ ] `bash -n` / `sh -n` and `shellcheck -S error` pass
- [ ] JSON / XML / YAML configs validated
- [ ] `./scripts/build-deb.sh dist` builds cleanly (if base files changed)
- [ ] `./build.sh` and `./test-iso.sh smoke` pass (if ISO behavior changed)
