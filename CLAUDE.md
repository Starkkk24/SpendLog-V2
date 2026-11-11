# CLAUDE.md

## SpendLog Handbook Maintenance Rule

The project contains a comprehensive technical study handbook in `STUDY_HANDBOOK/`.

Whenever I send the exact prompt:

**UPDATE HANDBOOK**

You must:

1. Review the recent code changes using Git diff, modified files, and relevant project context.
2. Identify all affected features, functions, APIs, models, serializers, views, services, components, configurations, database structures, and architectural flows.
3. Update the relevant existing handbook chapters with accurate explanations of the new implementation.
4. Update file trees, connection maps, Mermaid diagrams, API references, feature walkthroughs, and other documentation wherever affected.
5. Update `PROJECT_INVENTORY.md`, `LEARNING_PROGRESS.md`, and the documentation changelog when applicable.
   - `STUDY_HANDBOOK/00_START_HERE/PROJECT_INVENTORY.md`
   - `STUDY_HANDBOOK/00_START_HERE/LEARNING_PROGRESS.md`
   - `STUDY_HANDBOOK/14_APPENDICES/07_DOCUMENTATION_CHANGELOG.md`
6. Explain new concepts and code in the same beginner-friendly, detailed teaching style as the existing handbook.
7. Preserve existing documentation and avoid unnecessary duplication.
8. Verify internal Markdown links and ensure documentation matches the actual source code.
9. Never invent implementation details or document unimplemented functionality.
10. Never modify application code while performing a handbook update.

**Important:** Treat `UPDATE HANDBOOK` as an instruction to perform the documentation updates, not merely explain what needs updating. Inspect the changes, make the necessary edits, and report exactly which handbook files were updated.

This rule applies throughout the SpendLog project unless I explicitly instruct otherwise.
