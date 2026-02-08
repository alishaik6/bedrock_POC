"""GitHub API client for fetching source files referenced in stack traces."""

import base64
import json
import re
import urllib3
from typing import Dict, List, Optional, Tuple

http = urllib3.PoolManager()

GITHUB_API_BASE = "https://api.github.com"


def parse_repo_url(repo_url: str) -> Tuple[str, str]:
    """
    Parse a GitHub repo URL into (owner, repo).

    Supports:
        https://github.com/owner/repo
        https://github.com/owner/repo.git
        https://github.com/owner/repo/tree/branch/...

    Args:
        repo_url: GitHub repository URL

    Returns:
        Tuple of (owner, repo)

    Raises:
        ValueError: If URL cannot be parsed
    """
    pattern = r"github\.com/([^/]+)/([^/.]+)"
    match = re.search(pattern, repo_url)
    if not match:
        raise ValueError(f"Cannot parse GitHub repo URL: {repo_url}")
    return match.group(1), match.group(2)


def fetch_file_content(
    owner: str,
    repo: str,
    file_path: str,
    token: Optional[str] = None,
    ref: Optional[str] = None,
) -> Optional[str]:
    """
    Fetch a single file's content from GitHub via the Contents API.

    Args:
        owner: Repository owner
        repo: Repository name
        file_path: Path to file within the repo
        token: Optional GitHub PAT for private repos
        ref: Optional git ref (branch, tag, commit SHA)

    Returns:
        File content as string, or None if not found
    """
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{file_path}"
    if ref:
        url += f"?ref={ref}"

    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "lambda-log-analyzer",
    }
    if token:
        headers["Authorization"] = f"token {token}"

    try:
        response = http.request("GET", url, headers=headers)

        if response.status == 404:
            print(f"[github] File not found: {file_path}")
            return None
        if response.status == 403:
            print(f"[github] Access denied or rate limited for: {file_path}")
            return None
        if response.status != 200:
            print(f"[github] Unexpected status {response.status} for: {file_path}")
            return None

        data = json.loads(response.data.decode("utf-8"))

        if data.get("encoding") == "base64" and data.get("content"):
            return base64.b64decode(data["content"]).decode("utf-8")

        print(f"[github] Unexpected encoding for {file_path}: {data.get('encoding')}")
        return None

    except Exception as e:
        print(f"[github] Error fetching {file_path}: {e}")
        return None


def _extract_snippet(content: str, line_number: int, context_lines: int = 30) -> str:
    """
    Extract a snippet of code around a specific line number.

    Args:
        content: Full file content
        line_number: Target line number (1-based)
        context_lines: Number of lines to include above and below

    Returns:
        Code snippet with line numbers
    """
    lines = content.split("\n")
    start = max(0, line_number - context_lines - 1)
    end = min(len(lines), line_number + context_lines)

    snippet_lines = []
    for i in range(start, end):
        marker = " >>>" if i == line_number - 1 else "    "
        snippet_lines.append(f"{marker} {i + 1:4d} | {lines[i]}")

    return "\n".join(snippet_lines)


def fetch_files_for_log(
    repo_url: str,
    file_references: List[Tuple[str, int]],
    token: Optional[str] = None,
) -> Dict[str, Dict]:
    """
    Fetch files referenced in a log/stack trace from GitHub.

    Args:
        repo_url: GitHub repository URL
        file_references: List of (file_path, line_number) tuples
        token: Optional GitHub PAT for private repos

    Returns:
        Dict mapping file_path -> {"content": str, "line_number": int}
    """
    owner, repo = parse_repo_url(repo_url)
    results = {}

    # Deduplicate by file path, keeping first line reference
    seen_paths = set()
    unique_refs = []
    for file_path, line_number in file_references:
        if file_path not in seen_paths:
            seen_paths.add(file_path)
            unique_refs.append((file_path, line_number))

    for file_path, line_number in unique_refs:
        content = fetch_file_content(owner, repo, file_path, token=token)
        if content:
            results[file_path] = {
                "content": content,
                "line_number": line_number,
            }

    return results


def format_code_context(fetched_files: Dict[str, Dict]) -> str:
    """
    Format fetched source files into a string for inclusion in the LLM prompt.

    Args:
        fetched_files: Dict from fetch_files_for_log()

    Returns:
        Formatted string with code snippets focused around relevant line numbers
    """
    if not fetched_files:
        return ""

    sections = []
    for file_path, info in fetched_files.items():
        line_number = info["line_number"]
        content = info["content"]
        snippet = _extract_snippet(content, line_number)
        sections.append(
            f"--- {file_path} (error near line {line_number}) ---\n{snippet}"
        )

    return "\n\n".join(sections)
