"""Pull defects straight from Jira Cloud (optional; the CSV export works without it).

Set environment variables (never commit them):
    JIRA_URL=https://your-site.atlassian.net
    JIRA_EMAIL=you@example.com
    JIRA_API_TOKEN=...            # https://id.atlassian.com/manage-profile/security/api-tokens
    JIRA_SEVERITY_FIELD=customfield_10050      # your site's custom field ids
    JIRA_ROOT_CAUSE_FIELD=customfield_10051
    JIRA_ENVIRONMENT_FIELD=customfield_10052
    JIRA_SPRINT_FIELD=customfield_10020
"""
from __future__ import annotations

import os

import pandas as pd
import requests

from qametrics.loader import normalise_defects


def _value(field):
    """Jira returns custom select fields as {"value": ...} and users/components as {"name": ...}."""
    if field is None:
        return None
    if isinstance(field, dict):
        return field.get("value") or field.get("name")
    if isinstance(field, list):
        return _value(field[-1]) if field else None  # e.g. last sprint
    return field


def issue_to_row(issue: dict, fields_map: dict) -> dict:
    f = issue["fields"]
    components = f.get("components") or []
    return {
        "Issue key": issue["key"],
        "Summary": f.get("summary"),
        "Status": _value(f.get("status")),
        "Severity": _value(f.get(fields_map["severity"])) or _value(f.get("priority")),
        "Priority": _value(f.get("priority")),
        "Component/s": components[0]["name"] if components else "Unassigned",
        "Sprint": _value(f.get(fields_map["sprint"])),
        "Environment Found": _value(f.get(fields_map["environment"])) or "QA",
        "Root Cause": _value(f.get(fields_map["root_cause"])) or "",
        "Reopened Count": 0,
        "Created": (f.get("created") or "")[:16].replace("T", " "),
        "Resolved": (f.get("resolutiondate") or "")[:16].replace("T", " "),
    }


def fetch_defects(jql: str, page_size: int = 100) -> pd.DataFrame:
    base = os.environ["JIRA_URL"].rstrip("/")
    auth = (os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"])
    fields_map = {
        "severity": os.getenv("JIRA_SEVERITY_FIELD", "customfield_10050"),
        "root_cause": os.getenv("JIRA_ROOT_CAUSE_FIELD", "customfield_10051"),
        "environment": os.getenv("JIRA_ENVIRONMENT_FIELD", "customfield_10052"),
        "sprint": os.getenv("JIRA_SPRINT_FIELD", "customfield_10020"),
    }
    rows, next_token = [], None
    while True:
        params = {"jql": jql, "maxResults": page_size, "fields": "*all"}
        if next_token:
            params["nextPageToken"] = next_token
        resp = requests.get(f"{base}/rest/api/3/search/jql", params=params, auth=auth, timeout=60)
        resp.raise_for_status()
        body = resp.json()
        rows += [issue_to_row(issue, fields_map) for issue in body.get("issues", [])]
        next_token = body.get("nextPageToken")
        if not next_token:
            break
    return normalise_defects(pd.DataFrame(rows))
