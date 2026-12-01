# Assumptions

The assignment leaves several product decisions open. This first version uses the following assumptions.

1. **Visitor identity:** Email address is the returning-visitor identifier. It is easy for a visitor to reuse, and a unique database constraint prevents duplicate profiles. Email is not treated as proof of legal identity.
2. **Name changes:** If the same email is used again with a different name, the latest submitted name is stored on the visitor profile.
3. **Photo formats:** Only JPG, JPEG and PNG are supported. These formats cover common phone and camera exports and are straightforward to validate.
4. **Upload limits:** Each image is limited to 8 MB and each submission to 10 images. This helps keep storage and upload time manageable.
5. **Display duration:** Each photo is shown for 6 seconds. This is a reasonable default and can be changed through `SLIDE_SECONDS` in `app.py`.
6. **Display order:** Photos are shown in upload order, oldest first. New uploads are appended to the shared slideshow.
7. **Returning visitors:** All photos previously uploaded under the same email are retained and shown again. There is no automatic expiry in this prototype.
8. **Public display consent:** A visitor must tick an explicit consent checkbox before uploading. They confirm they have permission to share the images and understand the images will be publicly displayed.
9. **Removal:** An administrator can delete a photo from the admin dashboard if consent is withdrawn or a photo is inappropriate. A production deployment should also provide a public removal-request contact.
10. **Simultaneous uploads:** Each submission is saved as separate uniquely named files. SQLite transactions and upload timestamps record entries; the slideshow API returns a single ordered list, so multiple visitors' photos join the same queue.
11. **TV/computer display:** The slideshow page is opened in a browser on the display device. It polls the server for new photos every four seconds.
12. **Admin account:** The admin password hash is supplied through an environment variable and is not stored in source code. No default production password is provided.
13. **Prototype scope:** This is a single-server educational prototype. A production service should add HTTPS, CSRF protection, rate limiting, stronger email verification, backups, malware scanning, storage quotas, and a privacy/retention policy.
