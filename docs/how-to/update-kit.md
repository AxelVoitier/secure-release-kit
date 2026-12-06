# Apply upstream kit changes

Compare the installed files and the upstream revision you want to adopt against your kit baseline. That shared baseline distinguishes local adaptations from upstream changes. A direct comparison with the latest template can otherwise make a local security check look like an upstream deletion.

## 1. Find the baseline and fetch the requested revision

Start in the adopting project's checkout. Find the kit URL, full baseline commit and mapping from kit paths to installed files in its [deployment notes](../reference/deployment-notes.md) or existing project documentation. If the baseline is missing, establish which kit revision supplied the installed files before preparing an update.

Use Bash and Git. Set `kit_url` and `old` from the baseline. Set `requested_ref` to the branch or tag you want to review, for example `refs/heads/main`. The clone below stores the comparison outside the deployment.

```bash
project=$(git rev-parse --show-toplevel)
scratch=$(mktemp -d)
kit="$scratch/kit"
git clone --no-checkout "$kit_url" "$kit"
git -C "$kit" fetch origin "$requested_ref"
new=$(git -C "$kit" rev-parse --verify 'FETCH_HEAD^{commit}')
git -C "$kit" cat-file -e "$old^{commit}"
git -C "$kit" log -1 --oneline "$new"
git -C "$kit" diff --stat "$old" "$new"
git -C "$kit" diff --name-status --find-renames "$old" "$new" -- template/_github
git -C "$kit" diff "$old" "$new" -- template/_github
```

Stop if a command fails or the commit differs from the requested revision. Read the upstream diff, including changes to the kit tools or tests that apply to this update. The file list shows additions, deletions and renames as well as edits.

## 2. Merge the changes while preserving local adaptations

For a file that exists at both revisions, compare all three versions. This example uses the CI workflow. Substitute the correct kit path and installed path from your notes for each file.

```bash
source_path=template/_github/workflows/ci.yml
installed="$project/.github/workflows/ci.yml"
git -C "$kit" show "$old:$source_path" > "$scratch/base"
git -C "$kit" show "$new:$source_path" > "$scratch/upstream"
diff -u "$scratch/base" "$installed"
diff -u "$scratch/base" "$scratch/upstream"
diff -u "$scratch/upstream" "$installed"
```

For `diff`, exit status 0 means the files match, 1 means they differ and a higher status means the comparison failed. The first diff identifies your adaptations. The second shows what the kit changed. Use both to edit the installed file, then repeat the third comparison. Its remaining differences should match the adaptations you intend to keep. Copying the new template over the installed file would discard those adaptations.

If both sides changed the same block, inspect the whole job, including permissions and downstream consumers. For example, an upstream CI change can depend on a new builder output while the project still needs its own Python matrix and wheel tests. Keep both requirements. If they conflict and the decision remains unresolved, leave the baseline at the old revision.

For a new file, inspect it at the new revision and check whether its destination already exists. Merge any existing project configuration by hand. For a deletion, check whether the installed file has another purpose before removing it. For a rename, use the old source name in the first `git show` and the new name in the second. Review each destination change explicitly.

## 3. Check the source and the installed files

Check whether the update changes the build backend, cooldown, signer files, repository protections or trusted publishers. Recheck the reason for each [workflow adaptation](adapt.md). Check which files Renovate and Dependabot will scan after the update. Review any change to service permissions or automatic merging. See [Configure notifications and scans](notifications.md).

Check out the selected revision in the disposable kit clone:

```bash
git -C "$kit" checkout --detach "$new"
```

Run the [quick checks](test.md#run-the-quick-checks) from that kit checkout. The suite reads the kit's own templates. Then lint the actual workflows in the adopting checkout and run local cases against the installed files affected by the diff, following the [installed-file checks](test.md#check-the-installed-files-as-well). A passing source suite cannot detect a local merge error.

Use targeted checks for changed behaviour and a hosted check when the claim depends on GitHub or a package index. Reuse an upstream result only for a matching revision, configuration and path, and identify any hosted behaviour still untested in this deployment. An upstream update does not require the full kit regression campaign.

## 4. Update the baseline when reconciliation is complete

Once every upstream change is either applied or recorded as an intentional local difference, put the full value of `new`, the revised path map and the reasons for remaining differences in the project notes. For a partial update, keep the original baseline and describe the individual changes carried forward.

Follow the project's usual review process.

??? note "Agent checks"

    Give the maintainer a brief account of the changes, checks run and hosted behaviour left untested. Record the reconciled baseline and local adaptations in the project's existing documentation.
