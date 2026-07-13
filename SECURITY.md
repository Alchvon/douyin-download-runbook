# Security Policy

## Credential handling

Cookie values, passwords, SMS codes, QR login images and account tokens are secrets.

Do not include them in:

- Git commits or pull requests.
- GitHub Issues or Discussions.
- Screenshots, logs or terminal transcripts.
- Task YAML files shared with other people.

The supported workflow requires the user to complete login manually in Microsoft Edge. The helper reports only cookie-key counts and missing key names, never values.

After every task, run clear-douyin-session.ps1. This removes local cookie files and resets the selected task YAML. It does not revoke a server-side session; log out in Douyin separately when needed.

## Reporting a vulnerability

Open a GitHub security advisory when private reporting is available. Never attach a real Cookie or account credential. Use synthetic values and a minimal reproduction.

## Deletion safety

finalize-mp4.ps1 permanently removes non-MP4 files only after:

1. Resolving the output directory from a project-local YAML config.
2. Rejecting dangerous roots and reparse paths.
3. Validating every MP4.
4. Showing a no-delete preview unless ConfirmCleanup is explicitly supplied.

Always use a dedicated output folder and run preview mode first.