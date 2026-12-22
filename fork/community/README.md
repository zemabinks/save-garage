# Community Creations development service

This optional service is for synthetic entries on one computer. It binds only to IPv4 loopback. Keep the service, database and ownership secret out of packages and shared directories. It needs the same Python environment as the editor and imports the editor’s portable format validators. The editor works offline without this process.

## Run locally

From the repository root, use a fresh, private data directory outside the repository. Start the server in a separate terminal with the desired database path.

    python -IB fork/community/server.py /path/to/private/community.sqlite3 --port 18674

Set SAVEGARAGE_COMMUNITY_PORT to 18674 in the development editor process only. Leave SAVEGARAGE_COMMUNITY_OWNER unset for guest browsing. To test publishing with a temporary identity, set it in that shell with the following command and start the development editor as usual.

    export SAVEGARAGE_COMMUNITY_OWNER="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"

Keep the same identity for subsequent edits or deletion. A new random identity cannot edit earlier posts. The local browser never receives this value. The development server keeps its SHA-256 digest. The port must belong to a trusted local process. Unset both variables to disable integration. No service is started by the app.

## HTTP API v1

The editor’s local proxy sends a JSON POST to /v1/creations. Only the exact local Host is accepted. Browser-origin requests are refused. Optional Authorization uses a bearer token. Responses include version 1. The maximum JSON request is 160 KiB. A single shared development rate limit allows 90 requests per minute. Requests have a three-second client timeout. The proxy does not follow redirects.

| op | Request fields | Result |
| --- | --- | --- |
| browse | optional query, kind, page (zero based), mine | items, more, no payloads, newest first, 12 per page |
| get | id | item with portable value |
| publish | entry, owner required | item with random id |
| edit | id, entry, owner required | replacement at the same id |
| delete | id, owner required | deleted |
| report | id, reason (spam, unsafe or other) | reported, deduplicated per reporter |

An entry contains exactly name, description, tags, author, kind and value. Vehicle and outfit values use Save Garage sharing codes. Character and preset values use the local library’s restricted schemas. No model files, URLs, image data, local record IDs, save paths, original plates, collections or private favorite flags are requested. The proxy replaces the plate with the game’s empty marker and embedded preset names with the approved title. The recipient still runs normal destination checks. Free text must be reviewed manually for personal information.

Use the same server command with --reports to list reported IDs and --hide ID to hide a post from browsing and imports. These operations are local to the service host. No moderation credentials are accepted from the browser.

## Limits

This is a development prototype. Do not expose it on a network. It assumes a trusted local machine, has one shared rate limit, and does not provide production identity recovery, secure remote transport, a moderation team, persistent audit trails, abuse-resistant ranking, or backups. Images are resolved locally from the recipient’s catalogue when possible. Publication does not establish model fit, asset availability, console safety or rights to third-party material. Review the license and NOTICE before any distribution.
