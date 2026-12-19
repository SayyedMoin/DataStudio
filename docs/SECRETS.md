# Synthetic data and Git hygiene

**VERIFIED** The example reads synthetic local files. The sample .env contains resource knobs only. The ignore list excludes data/, results/, .env, local environments, various credential filenames, Power BI caches and common generated datasets. The notebook examples ship without saved outputs.

**VERIFIED** Doctor opens the Git index and scans `git ls-files --cached --others --exclude-standard -z` paths on disk. It checks the staged bytes separately, even when a file has since been edited. A newly initialised ZIP can show zero indexed files with a positive working-tree count. An empty scan warns. Forced additions of analyses, known data and secret paths, and notebooks with outputs, execution counts, attachments or widget state are rejected. Tests use synthetic strings and temporary repositories.

**VERIFIED** The guard checks names, common credential patterns and notebook fields. It rejects non-regular entries and files larger than 8 MiB. It does not classify arbitrary personal information, read history, inspect ignored untracked files or detect every possible credential. Keep everything synthetic, including the contents of SQL and Markdown. Local projects, .ds and analyses stay outside Git. Copy only reviewed, sanitised source to a tracked directory.

## Activate the hook once per clone

**NEEDS-DEVICE-CHECK** Review `.githooks/pre-commit` first. Run the following in the VS Code terminal at the repo root. If you have an existing hook or custom hook path, keep it and integrate the guard manually. A local hooks path is opt-in and does not travel with the bundle.

~~~powershell
$oldHookPath = git config --get core.hooksPath
if ($oldHookPath -or (Test-Path .git\hooks\pre-commit)) {
    Write-Warning 'Keep the existing hooks. Add the staged check there after review.'
} else {
    git config --local core.hooksPath .githooks
}
git config --show-origin --get core.hooksPath
.\.venv\Scripts\python.exe -B -m studio.guard
~~~

**NEEDS-DEVICE-CHECK** After staging, run `.\.venv\Scripts\python.exe -B -m studio.guard --index-only` to check the proposed snapshot. If blocked, use Clear All Outputs in the notebook editor, save, inspect attachments and widget metadata, then stage only the reviewed file again. The hook rejects dirty notebooks without rewriting them. On the ZIP route use `git add --chmod=+x .githooks/pre-commit` when staging the hook for the first commit. The workflow repeats the staged check after push. Only the local checks can prevent a first upload.

**NEEDS-DEVICE-CHECK** Before each commit, review git status --short and git diff --cached in the integrated terminal, clear notebook outputs and run .\doctor.ps1. Do not force-add ignored files. Keep templates, SQL and Markdown free of keys. Do not place credentials in a profile, workflow, AI prompt, notebook, shell history, query text or shared screenshot.

**NEEDS-DEVICE-CHECK** Sign in with official provider flows. Use only synthetic inputs. Treat all code and SQL as trusted local instructions, never a sandbox. A SELECT can read files. Filters in the CSV runner are for usability, not isolation. Keep raw output out of spreadsheets if formulas or text came from untrusted sources.

**NEEDS-DEVICE-CHECK** If a credential appears in Git, stop, revoke or rotate it at the provider and notify its owner. Unstage the affected paths without deleting your only copy. Coordinate any history cleanup with the repository owner before publishing again.
