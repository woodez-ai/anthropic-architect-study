#!/bin/bash
# PostToolUse hook: when a Bash command has created or rebuilt any PDF under
# study-guides/, ask Claude to upload it to your Google Drive folder with the
# Drive connector.
#
# Opt-in: does nothing unless PDF_DRIVE_FOLDER_ID is set, e.g. in your
# git-ignored .claude/settings.local.json:  { "env": { "PDF_DRIVE_FOLDER_ID": "<id>" } }
#
# A shell hook can't call the claude.ai Drive connector itself, so it injects
# instructions back into Claude's context (additionalContext).
#
# State: .git/pdf-drive-sync.stamp. Any PDF newer than the stamp counts as new.
# The stamp is advanced each time the hook reports, so each PDF is reported once.
set -euo pipefail

cat >/dev/null   # drain the hook's stdin JSON; it isn't needed

folder_id="${PDF_DRIVE_FOLDER_ID:-}"
[ -n "$folder_id" ] || exit 0

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"
[ -n "$root" ] && [ -d "$root/study-guides" ] || exit 0

stamp="$root/.git/pdf-drive-sync.stamp"
if [ ! -e "$stamp" ]; then
  touch "$stamp"   # first run: start tracking from now, don't upload the backlog
  exit 0
fi

new=$(find "$root/study-guides" -type f -name '*.pdf' -newer "$stamp" 2>/dev/null | sort)
[ -n "$new" ] || exit 0
touch "$stamp"

msg="New or rebuilt PDF(s) were just written:
$new

Upload each one to the user's Google Drive folder (folder id $folder_id) with the Google Drive connector before reporting the task as done:
1. Search that folder for a non-trashed file with the same name. If one exists with an identical size, only the embedded timestamp changed, so skip it.
2. Otherwise upload with create_file: parentId = $folder_id, title = the file name, contentMimeType application/pdf, disableConversionToGoogleType true, base64Content as a sha256:<hash>:<absolute path> file reference. Check that the uploaded fileSize matches the local file, then trash_file the old same-named copy if there was one.
3. Tell the user which files were uploaded or skipped, with Drive links. Updated files get new links.
If you are a subagent without the Drive connector, list these files in your final report so the main session uploads them."

jq -n --arg m "$msg" '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $m}, systemMessage: "New study-guide PDF(s) detected: syncing to Google Drive"}'
