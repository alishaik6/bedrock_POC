"""Log parsing utilities to extract structured data from raw log strings."""

import re
from datetime import datetime
from typing import List, Optional, Tuple


class ParsedLog:
    """Structured representation of a parsed log entry."""

    def __init__(
        self,
        raw_log: str,
        level: Optional[str] = None,
        timestamp: Optional[str] = None,
        service: Optional[str] = None,
        message: Optional[str] = None,
        stack_trace: Optional[str] = None,
        file_references: Optional[List[Tuple[str, int]]] = None,
    ):
        self.raw_log = raw_log
        self.level = level
        self.timestamp = timestamp
        self.service = service
        self.message = message
        self.stack_trace = stack_trace
        self.file_references = file_references or []

    def to_dict(self):
        """Convert to dictionary representation."""
        return {
            "raw_log": self.raw_log,
            "level": self.level,
            "timestamp": self.timestamp,
            "service": self.service,
            "message": self.message,
            "stack_trace": self.stack_trace,
            "file_references": self.file_references,
        }

    def __repr__(self):
        return f"ParsedLog(level={self.level}, service={self.service}, message={self.message[:50]}...)"


def parse_log(log_string: str) -> ParsedLog:
    """
    Parse a raw log string into structured components.

    Supports common log formats including:
    - Standard format: "YYYY-MM-DD HH:MM:SS LEVEL [service] message"
    - ISO timestamps: "YYYY-MM-DDTHH:MM:SS.mmmZ"
    - Stack traces (Java, Python, etc.)

    Args:
        log_string: Raw log string to parse

    Returns:
        ParsedLog object with extracted fields
    """
    log_string = log_string.strip()

    # Initialize parsed log
    parsed = ParsedLog(raw_log=log_string)

    # Pattern 1: Standard format with timestamp, level, service, and message
    # Example: "2026-02-08 10:45:23 ERROR [payment-service] Failed to process payment"
    standard_pattern = r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)\s+\[([^\]]+)\]\s+(.+)$"
    match = re.match(standard_pattern, log_string, re.MULTILINE | re.DOTALL)

    if match:
        parsed.timestamp = match.group(1)
        parsed.level = match.group(2)
        parsed.service = match.group(3)
        rest = match.group(4)

        # Check if there's a stack trace
        lines = rest.split("\n")
        parsed.message = lines[0]

        if len(lines) > 1:
            # Check if there's stack trace content in remaining lines
            remaining = "\n".join(lines[1:]).strip()
            if remaining and any(
                indicator in remaining
                for indicator in ["at ", "File ", "Traceback", "Exception", "Error", "Caused by:"]
            ):
                parsed.stack_trace = remaining

        parsed.file_references = extract_file_references(log_string)
        return parsed

    # Pattern 2: ISO timestamp format
    # Example: "2026-02-08T10:45:23.123Z ERROR payment-service Failed to process payment"
    iso_pattern = r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z?)\s+(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)\s+([^\s]+)\s+(.+)$"
    match = re.match(iso_pattern, log_string, re.MULTILINE | re.DOTALL)

    if match:
        parsed.timestamp = match.group(1)
        parsed.level = match.group(2)
        parsed.service = match.group(3)
        rest = match.group(4)

        lines = rest.split("\n")
        parsed.message = lines[0]

        if len(lines) > 1:
            parsed.stack_trace = "\n".join(lines[1:])

        parsed.file_references = extract_file_references(log_string)
        return parsed

    # Pattern 3: Simple level and message (no timestamp/service)
    # Example: "ERROR: Database connection failed"
    simple_pattern = r"^(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)[:\s]+(.+)$"
    match = re.match(simple_pattern, log_string, re.MULTILINE | re.DOTALL)

    if match:
        parsed.level = match.group(1)
        rest = match.group(2)

        lines = rest.split("\n")
        parsed.message = lines[0]

        if len(lines) > 1:
            parsed.stack_trace = "\n".join(lines[1:])

        parsed.file_references = extract_file_references(log_string)
        return parsed

    # Fallback: Try to extract level anywhere in the first line
    first_line = log_string.split("\n")[0]
    level_match = re.search(r"\b(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)\b", first_line)

    if level_match:
        parsed.level = level_match.group(1)

    # Extract service name in brackets if present
    service_match = re.search(r"\[([^\]]+)\]", first_line)
    if service_match:
        parsed.service = service_match.group(1)

    # Use entire log as message if no better parsing available
    lines = log_string.split("\n")
    parsed.message = lines[0] if not parsed.message else parsed.message

    # Check for stack trace in remaining lines
    if len(lines) > 1 and not parsed.stack_trace:
        remaining = "\n".join(lines[1:]).strip()
        if remaining and any(
            indicator in remaining
            for indicator in ["at ", "File ", "Traceback", "Exception", "Error", "Caused by:"]
        ):
            parsed.stack_trace = remaining

    parsed.file_references = extract_file_references(log_string)
    return parsed


def extract_file_references(log_string: str) -> List[Tuple[str, int]]:
    """
    Extract file path and line number references from a log/stack trace.

    Supports:
        - Python: File "path/to/file.py", line 42
        - Java/Kotlin: at com.example.MyClass.method(MyClass.java:42)
        - Node.js/TypeScript: at Object.<anonymous> (/app/src/handler.ts:15:3)
        - Go: main.go:42
        - Generic: filename.ext:line_number patterns

    Args:
        log_string: Raw log string potentially containing stack traces

    Returns:
        List of (file_path, line_number) tuples
    """
    refs = []
    seen = set()

    patterns = [
        # Python: File "path/to/file.py", line 42
        r'File "([^"]+\.py)", line (\d+)',
        # Java/Kotlin: at package.Class.method(File.java:42)
        r'\(([A-Za-z0-9_]+\.(?:java|kt|scala)):(\d+)\)',
        # Node.js/TS: at ... (/path/to/file.js:15:3) or (path/to/file.ts:15:3)
        r'\((?:/[^)]*?/)?([^):]+\.(?:js|ts|mjs|cjs)):(\d+)(?::\d+)?\)',
        # Go: filename.go:42
        r'\b([A-Za-z0-9_/.-]+\.go):(\d+)\b',
        # Generic: path/to/file.ext:line_number (common extensions)
        r'\b([A-Za-z0-9_/.-]+\.(?:py|js|ts|rb|rs|cpp|c|h|cs|php|swift|java|kt|go|scala)):(\d+)\b',
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, log_string):
            file_path = match.group(1)
            line_number = int(match.group(2))
            key = (file_path, line_number)
            if key not in seen:
                seen.add(key)
                refs.append((file_path, line_number))

    return refs


def format_parsed_log(parsed_log: ParsedLog) -> str:
    """
    Format a ParsedLog into a structured string for LLM consumption.

    Args:
        parsed_log: ParsedLog object

    Returns:
        Formatted string with structured log data
    """
    output = []

    if parsed_log.timestamp:
        output.append(f"Timestamp: {parsed_log.timestamp}")

    if parsed_log.level:
        output.append(f"Level: {parsed_log.level}")

    if parsed_log.service:
        output.append(f"Service: {parsed_log.service}")

    if parsed_log.message:
        output.append(f"Message: {parsed_log.message}")

    if parsed_log.stack_trace:
        output.append(f"Stack Trace:\n{parsed_log.stack_trace}")

    if not output:
        output.append(f"Raw Log:\n{parsed_log.raw_log}")

    return "\n".join(output)
