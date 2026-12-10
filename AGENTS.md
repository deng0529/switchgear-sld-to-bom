# Switchgear application development

- Start from the latest working revision. Check the repository root, branch, Git status and diffs before editing. Preserve approved changes and unrelated local work.
- Create a recoverable Git checkpoint before each page or component change. Keep secrets, local environments and confidential drawing assets out of commits.
- Limit edits to the pages and components requested. Preserve approved layouts and behaviour elsewhere. Review staged and unstaged diffs for unintended changes.
- Verify the requested behaviour in Streamlit and smoke-test all seven tabs. Save each approved revision in a separate, focused commit.
- Avoid destructive Git operations, history rewrites and force pushes. Never replace approved content with an older template.
- Confirm the existing Streamlit Cloud repository and branch before updating it. Deploy only when authorised and verify that the hosted app serves the updated revision.
