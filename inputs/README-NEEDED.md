# Final Pre-Submission Checklist (`inputs/README-NEEDED.md`)

Only **3 personal/course items** not stored in the repository need to be filled in before Canvas/Moodle upload:

1. **Team Member Names & Emails (`docs/presentation.html` Slide 1 + `docs/PRESENTATION.md`):**
   Replace `[Team Members: Name 1 (email), Name 2 (email), Name 3 (email)]` and `[Speaker 1/2/3]` with your actual group roster and speaker assignments.
2. **Milestone 1 Feedback Items Addressed (`docs/presentation.html` Slide 6 + `docs/PRESENTATION.md`):**
   Replace the `[Milestone 1 Feedback Addressed: ...]` bullets on Slide 6 with the exact instructor/TA comments you received on Milestone 1, then re-export PDF (`chrome --headless --print-to-pdf=docs/presentation.pdf --no-pdf-header-footer docs/presentation.html`).
3. **Final LMS Upload Format & Additional Session Logs:**
   Confirm Canvas/Moodle upload requirements (`.zip` repository + `docs/presentation.pdf` + `docs/AI-TRANSCRIPT-APPENDIX.md`), and if you have any extra ChatGPT/Claude/Antigravity conversation links/JSONL files from your browser, pass `--jsonl` to `.venv/bin/python scripts/export_ai_transcript.py`.
