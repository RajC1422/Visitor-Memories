# Architecture

## Stack

- **Flask (Python):** small server-rendered web framework with straightforward routing and JSON endpoints.
- **SQLite:** file-based relational database suitable for a local demonstration and a small single-server prototype.
- **HTML/CSS/JavaScript:** lightweight browser UI without a frontend build step.
- **Pillow:** verifies that uploaded bytes are readable image files.

## Main components

1. Visitor browser: collects visitor name, email, photos and public-display consent.
2. Flask application: validates form data and image content, identifies visitor by normalized email, and stores uploads.
3. SQLite database: stores visitor profiles and photo metadata.
4. Upload directory: stores uniquely named image files; original client filenames are not used as storage paths.
5. Slideshow browser: requests `/api/slides` every four seconds and advances one photo every six seconds.
6. Admin browser: password-protected page to review visitor counts and delete photos.

## Data model

- `visitors(id, name, email, created_at)` — one profile per normalized email.
- `photos(id, visitor_id, filename, original_name, uploaded_at)` — photo metadata linked to a visitor.

`photos.visitor_id` references `visitors.id` with cascading deletion.

## Flow diagram

```mermaid
flowchart TD
    V[Visitor browser] -->|Name, email, photos, consent| F[Flask application]
    F -->|Find or create profile| D[(SQLite database)]
    F -->|Validate and save image| S[Upload storage]
    D --> A[Slideshow API]
    S --> A
    A -->|Photo list| TV[TV / computer browser]
    Admin[Admin browser] -->|Password login| F
    F -->|Visitor and photo list| Admin
    Admin -->|Delete request| F
```

## Returning visitor identification

The email address is trimmed and lowercased before lookup. If it exists, the existing visitor row is reused; otherwise, a new visitor is created. This is a convenience identifier, not verified authentication. A production version should verify email ownership with a one-time link or code.

## Concurrent uploads

Every stored file gets a UUID filename, avoiding filename collisions. SQLite writes are committed as transactions. The slideshow endpoint orders photos by upload timestamp and row ID, creating one shared sequence. This educational implementation is intended for a single server; a higher-volume deployment should use a production database and object storage.

## Privacy and security

- Consent is required before upload.
- Only JPG/JPEG/PNG extensions are accepted, and Pillow checks that file bytes are a valid image.
- Per-file and per-request limits constrain upload sizes.
- `secure_filename` is used for display metadata; storage uses random UUID names.
- The admin password hash is configured outside source code.
- Only database-listed uploaded files are served.
- Production hardening still needed: HTTPS, CSRF protection, rate limiting, email verification, secure session configuration, malware scanning, backups, retention/deletion policy and privacy notice.
