# Configure and rotate release signers

Use this guide to add a signer or signing format, rotate a key, or withdraw trust from a key in an installed pipeline. For first setup, follow [Install the pipeline](../tutorials/install.md).

The origin check trusts the public keys on the repository's current default branch. Before it uses them, it checks their files against the repository Actions variable `RELEASE_SIGNERS_SHA256`. Keep releases on hold while changing these records and resume only when they agree. If a key is compromised, [suspend releases immediately](#remove-a-compromised-or-revoked-key).

## Add a successor key or signing format

Work in your deploying project. Confirm a new key's fingerprint before adding it. If someone else supplies the key, use a channel you already trust. Keep the existing approved keys during a planned rotation so the old and new keys work during the overlap.

Use either or both files below. Adding the other file enables that signing format without removing the existing one. The workflow rejects other names beginning with `.github/release-signers`, including backup copies. Keep private keys with their owners. Each signer configures their own checkout and handles any passphrase or hardware prompt.

=== "SSH"

    Set `pubkey` to the new public key's absolute path and `principal` to the signer's identifying email. Check the fingerprint, then run the append command once per new key to add an OpenSSH allowed-signers entry to `.github/release-signers`:

    ```bash
    ssh-keygen -lf "$pubkey"
    printf '%s %s\n' "$principal" "$(cat "$pubkey")" >> .github/release-signers
    ```

    The signer selects that key in their project checkout. The matching private key must be available to Git, for example through their SSH agent:

    ```bash
    git config --local gpg.format ssh
    git config --local user.signingkey "$pubkey"
    ```

=== "GPG"

    Export the complete set of approved public keys in ASCII armour to `.github/release-signers.asc`. For example, set `old_fingerprint` and `new_fingerprint` to the full fingerprints of an existing key and its successor, then run:

    ```bash
    gpg --armor --export "$old_fingerprint" "$new_fingerprint" > .github/release-signers.asc
    gpg --show-keys --with-fingerprint --with-subkey-fingerprint .github/release-signers.asc
    ```

    This command replaces the file, so include every key you still intend to trust. When adding GPG alongside SSH, export just the approved GPG fingerprints. Check every listed primary key and signing subkey against the intended set. Each signer sets `fingerprint` to their chosen full fingerprint and selects it in their project checkout:

    ```bash
    git config --local gpg.format openpgp
    git config --local user.signingkey "$fingerprint"
    ```

## Set the checksum from the reviewed default branch

Commit the approved public files and put them on the remote default branch through your project's usual process. In your deploying project, run `git remote -v` and confirm that `origin` points to the intended GitHub repository. Set `branch` to its default branch name from GitHub. Run this in Bash with GNU `sha256sum` to calculate the checksum directly from the reviewed remote files:

```bash
(
  set -eo pipefail
  git fetch origin "refs/heads/$branch"
  files=$(git ls-tree --name-only FETCH_HEAD .github/ | grep '^\.github/release-signers')
  while IFS= read -r file; do
    case "$file" in
      .github/release-signers|.github/release-signers.asc) ;;
      *) printf 'Unexpected signer file: %s\n' "$file" >&2; exit 1 ;;
    esac
    digest=$(git show "FETCH_HEAD:$file" | sha256sum)
    printf '%s  %s\n' "${digest%% *}" "$file"
  done <<< "$files"
)
```

Expect one line per signer file. Each line contains the SHA-256 digest, two spaces and the path starting with `.github/`. If the command fails, resolve the problem before using any output. In **Settings → Secrets and variables → Actions → Variables**, edit `RELEASE_SIGNERS_SHA256` and replace its value with these lines. Reopen the saved variable and compare it with the output.

Check who can change both records before relying on independent approval of a key change. Organisation repository writers and personal repository collaborators can create repository variables. A solo maintainer can control both records. For a team, inspect who can change the signer files, bypass branch review and edit variables. Permission to create a release tag is a separate ruleset setting. [GitHub repository variable permissions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables#creating-configuration-variables-for-a-repository)

### Optionally audit the saved settings

With Python 3.11+ and GitHub CLI authenticated as an authorised administrator, you can compare the variable with the default branch again. Set `kit` to the absolute kit checkout path and `repo` to your deploying repository's `OWNER/REPO`, then run this read-only audit:

```bash
python3 "$kit/tools/check_repo.py" --repo "$repo"
```

Resolve any signer mismatch before releasing. The audit also reports failures in other repository settings and lists checks it has not run. A passing signer check establishes that the files and variable agree. It does not check access to the corresponding private key. See the [tool reference](../reference/tools.md#repository-settings) for the audit's scope.

## Finish a planned rotation

After adding the successor and updating the checksum, confirm that the successor can sign before retiring the old key. Remove the old SSH entry, or re-export the GPG file with only the remaining approved fingerprints. If a format has no keys left, remove its file. Keep at least one trusted signer.

Repeat [the default-branch checksum update](#set-the-checksum-from-the-reviewed-default-branch) for the remaining files, removing any deleted file's checksum line. Resume releases once the files and variable agree. A rerun reads the current default-branch files and can therefore reject a tag signed before the old key was removed.

## Remove a compromised or revoked key

Suspend releases immediately. Remove the key without an overlap period, put the change on the default branch and [update the checksum](#set-the-checksum-from-the-reviewed-default-branch). Review pending releases before resuming. If this leaves no approved signer, add a replacement before resuming releases.

For SSH, removal from the allowed-signers file withdraws trust in that key. For GPG, refresh the pinned public export after an expiry extension or revocation and update its checksum. The verifier imports only the repository's export into an empty keyring, so a change made only on a keyserver never reaches it. It rejects expired or revoked signatures reported by GPG.

Kit maintainers changing the verifier can use the [disposable-key regression check](test.md) to exercise accepted and rejected keys. For the deployed checks, see [signer and repository settings](../reference/configuration.md#release-signers) and [origin-check safeguards](../reference/safeguards.md).
