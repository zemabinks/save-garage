"""Triage newly opened fork issues. Only fixed labels and replies leave this module."""
import http.client
import json
import os
import re
from pathlib import Path

REPO = "zemabinks/save-garage"
MARK = "<!-- fork-feedback-v1 -->"
TRIAGE = "📨 Needs Triage"
FORMS = {
    "🐛 Bug": ("Affected section", "Thanks for reporting this bug. I’ll review what happened and may ask for steps to reproduce it."),
    "💡 Enhancement": ("Feature area", "Thanks for the idea! I’ll review how it would help and may ask for an example. This doesn’t guarantee implementation."),
    "🔄 Update Request": ("Update category", "Thanks for flagging this. I’ll review the requested update and may ask which versions are affected."),
    "❓ Support": ("Support category", "Thanks for reaching out! I’ll review your question and may ask which steps you’ve tried."),
}
GROUPS = {
    "Vehicle Editor": ("Vehicle editor", "Vehicle editing", "Vehicle customization", "Advanced customization",
                       "Liveries", "Wheels", "Paint and colors", "License plates", "Missing vehicles", "Missing customization options"),
    "3D Preview": ("3D vehicle preview", "3D previews"),
    "Assets": ("Asset downloads", "Missing assets", "Outdated assets"),
    "PS5 Pairing": ("PS5 pairing",),
    "Save Management": ("Save importing", "Save exporting", "Save library", "Save management", "Save importing/exporting"),
    "Updater": ("Automatic updates", "Application updates"),
    "User Interface": ("User interface", "UI/UX improvements", "Accessibility"),
    "Installation": ("Installation", "Application startup"),
    "Networking": ("Console communication", "Network connectivity"),
    "Other": ("Other",),
}
COMPONENT = {option: key for key, options in GROUPS.items() for option in options}


def handle(event, api):
    repo = event["repository"]
    if event["action"] != "opened" or repo["full_name"] != REPO or repo["id"] != 1491077250:
        return
    number = int(event["issue"]["number"])
    route = f"/issues/{number}"
    # Re-read current labels and comments so reruns respect subsequent maintainer edits.
    issue = api(route)
    labels = {row["name"] for row in issue["labels"]}
    body = (issue.get("body") or "").replace("\r\n", "\n")
    types = labels.intersection(FORMS)
    if not types:
        types = {name for name, (field, _) in FORMS.items() if f"### {field}\n" in body}
    if len(types) != 1:
        return
    kind, = types
    field, thanks = FORMS[kind]
    page = 1
    while True:
        comments = api(f"{route}/comments?per_page=100&page={page}")
        if any(c["user"]["login"] == "github-actions[bot]" and MARK in (c["body"] or "") for c in comments):
            return
        if len(comments) < 100:
            break
        page += 1
    wanted = [kind, TRIAGE]
    values = re.findall(rf"^### {re.escape(field)}\n\n([^\n]+)$", body, re.M)
    if len(values) == 1 and values[0] in COMPONENT and not labels.intersection(GROUPS):
        wanted.append(COMPONENT[values[0]])
    missing = [label for label in wanted if label not in labels]
    if missing:
        api(route + "/labels", {"labels": missing})
    api(route + "/comments", {"body": f"{thanks} Please keep updates here. "
                              f"Keep saves, account details and raw logs private.\n\n— zema · automatic reply\n\n{MARK}"})


def request(path, data=None):
    connection = http.client.HTTPSConnection("api.github.com", timeout=20)
    try:
        connection.request("POST" if data else "GET", "/repos/" + REPO + path,
                           json.dumps(data).encode() if data else None,
                           {"User-Agent": "fork-feedback", "Content-Type": "application/json",
                            "Authorization": "Bearer " + os.environ["GH_TOKEN"]})
        response = connection.getresponse()
        if response.status not in (200, 201):
            raise RuntimeError(f"GitHub API status {response.status}")
        return json.load(response)
    finally:
        connection.close()


if __name__ == "__main__":
    handle(json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes()), request)
