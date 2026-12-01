# AI Log

> Keep this file honest. The examples below are starter entries describing checks made while developing this generated prototype. Before submission, replace or supplement them with the exact prompts you personally used, the actual AI output, and the corrections you verified.

## Prompt 1 — Plan the application
**Prompt:** Design a visitor photo slideshow with returning-visitor support, consent, upload validation and an admin area.

**Result / decision:** Used Flask, SQLite and a browser slideshow to keep setup simple for a student demonstration.

## Prompt 2 — Create the database
**Prompt:** Create a relational schema for visitors and uploaded photos.

**Result / decision:** Separate `visitors` and `photos` tables with a foreign key. A unique email constraint supports returning-visitor lookup.

## Prompt 3 — Build photo upload
**Prompt:** Add multi-file photo upload with size and file-type restrictions.

**Result / decision:** Added extension checks, an 8 MB per-file limit, a 10-file limit, Pillow image verification and UUID storage names.

## Prompt 4 — AI mistake check: trusting file extensions
**Potential AI mistake:** An implementation that checks only `.jpg` or `.png` in the filename can accept a renamed non-image file.

**How it was noticed:** Reviewed the upload path and considered a text file renamed to `picture.jpg`.

**Fix:** Added Pillow verification of the actual image bytes. Verify this behavior with a deliberately invalid upload before submission.

## Prompt 5 — Build returning visitor support
**Prompt:** Show previous photos when a visitor returns.

**Result / decision:** Normalize email to lowercase and reuse the matching visitor row. All that visitor's photo records remain in the slideshow.

## Prompt 6 — AI mistake check: duplicate filenames
**Potential AI mistake:** Saving uploads using the original filename can overwrite another visitor's photo when both files are named `image.jpg`.

**How it was noticed:** Reviewed storage behavior for two uploads with the same client filename.

**Fix:** Generate a UUID filename for every stored image and keep the original filename only as metadata.

## Prompt 7 — Build the slideshow
**Prompt:** Create a full-screen slideshow that refreshes for new uploads.

**Result / decision:** Browser polls `/api/slides` every four seconds and advances every six seconds.

## Prompt 8 — Add admin management
**Prompt:** Add a protected admin dashboard to review visitors and remove photos.

**Result / decision:** Added password-hash configuration through an environment variable and a delete action.

## Prompt 9 — Test the main flow
**Prompt:** Write tests for page loading, consent, upload, and returning visitor behavior.

**Result / decision:** Added tests in `tests/test_app.py`. Run them locally and record the actual results below.

## Manual verification to complete before submission
- [ ] Test invalid file renamed as `.jpg`; verify it is rejected.
- [ ] Test a file larger than 8 MB; verify it is rejected.
- [ ] Upload from two browser sessions close together; verify both appear.
- [ ] Upload again using the same email with different capitalization; verify one visitor profile is reused.
- [ ] Delete a photo as admin; verify it disappears from the slideshow.
- [ ] Confirm no real secrets or `.env` file are committed.
