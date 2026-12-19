# Plan for #5866 — PRD 057.1: a cloud dev session's leaves run as a non-root user

- [ ] CL1: with `CLAUDE_CODE_REMOTE=true` and an effective uid of 0, the command `run_leaf.launch_spec` returns starts `claude` as the non-root cloud user (a privilege drop to that user's non-zero uid ahead of the `claude` argv); root is decided from an effective uid `launch_spec` is handed, `main` passing `os.geteuid()`, so a unit case fakes uid 0 without being root ⟦criterion 1⟧
- [ ] CL4: with `CLAUDE_CODE_REMOTE` unset and an effective uid of 0 handed to `launch_spec`, the argv and the whole env it returns are identical to those of the same call with a non-zero uid ⟦criterion 4⟧
- [ ] CL4: with `CLAUDE_CODE_REMOTE=true` and a non-zero effective uid handed to `launch_spec`, the argv and the whole env it returns are identical to those of the same call with `CLAUDE_CODE_REMOTE` unset ⟦criterion 4⟧
- [ ] CL2: a cloud-root launch (`CLAUDE_CODE_REMOTE=true`, effective uid 0) sets `SSL_CERT_FILE`, `NODE_EXTRA_CA_CERTS`, `GIT_SSL_CAINFO`, `CURL_CA_BUNDLE` and `REQUESTS_CA_BUNDLE` in the leaf's env, all five to the session's CA bundle ⟦criterion 2⟧
- [ ] CL2: a cloud-root launch puts `$VERI_VENV/bin` on the leaf's PATH ahead of every PATH entry the session's environment carries ⟦criterion 2⟧
- [ ] CL2: a cloud-root launch hands `claude` `CLAUDE_CODE_OAUTH_TOKEN` set from `VERI_OAUTH_TOKEN` through its environment alone, through the privilege drop: the value is in the env the dropped `claude` gets and in no argv element ⟦criterion 2⟧
- [ ] CL3: in a cloud session, `cloud-setup.sh` creates the non-root user the cloud-root launch drops to, with a home directory of its own (user creation faked at the process boundary) ⟦criterion 3⟧
- [ ] CL3: in a cloud session, `cloud-setup.sh` writes that user a git config with `commit.gpgsign=false` and none of `gpg.format`, `gpg.ssh.program` or `user.signingkey`, even when root's `~/.gitconfig` sets them ⟦criterion 3⟧
- [ ] CL3: in a cloud session, `cloud-setup.sh` leaves the session's `git` credentials readable by that user, so it can `git push` the run's branch ⟦criterion 3⟧
- [ ] CL3: in a cloud session, `cloud-setup.sh` leaves the session's `gh` credentials readable by that user, so it can call `gh api` on the repository ⟦criterion 3⟧
- [ ] CL3: a cloud-root launch's `GIT_CONFIG_GLOBAL` names a git config the non-root user can read, holding `commit.gpgsign=false` and none of `gpg.format`, `gpg.ssh.program` or `user.signingkey`, never a root-only copy of root's `~/.gitconfig` ⟦criterion 3⟧
- [ ] CL3: a cloud-root launch's `HOME` is the non-root user's home, where the setup left its `gh` credentials ⟦criterion 3⟧
