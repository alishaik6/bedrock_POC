"""
AWS Lambda handler for Log Analysis using Amazon Bedrock.

This Lambda function analyzes application logs using Claude via AWS Bedrock.
"""

import json
import os
from typing import Any, Dict

from src.parsers.log_parser import parse_log, format_parsed_log
from src.agent.prompts import create_analysis_prompt, create_code_aware_analysis_prompt
from src.github.repo_fetcher import fetch_files_for_log, format_code_context


def get_bedrock_claude():
    """
    Initialize Claude model via AWS Bedrock.

    Returns:
        ChatBedrock instance configured for Claude
    """
    from langchain_aws import ChatBedrock

    model_id = os.environ.get('BEDROCK_MODEL_ID', 'us.anthropic.claude-3-5-sonnet-20241022-v2:0')
    region = os.environ.get('AWS_REGION', 'us-east-1')
    temperature = float(os.environ.get('MODEL_TEMPERATURE', '0.3'))
    max_tokens = int(os.environ.get('MODEL_MAX_TOKENS', '2048'))

    return ChatBedrock(
        model_id=model_id,
        region_name=region,
        model_kwargs={
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
    )


def analyze_log(
    log_string: str,
    github_repo_url: str = None,
    github_token: str = None,
) -> Dict[str, Any]:
    """
    Analyze a log string using Claude via Bedrock.

    When a GitHub repo URL is provided, fetches relevant source files
    referenced in the stack trace and includes them as context for Claude.

    Args:
        log_string: Raw log string to analyze
        github_repo_url: Optional GitHub repo URL for source code context
        github_token: Optional GitHub PAT for private repos

    Returns:
        Dictionary with analysis results
    """
    result = {
        "success": False,
        "log_string": log_string,
        "parsed_data": {},
        "analysis": {},
        "error": None
    }

    try:
        # Step 1: Parse the log
        print(f"Parsing log...")
        parsed = parse_log(log_string)

        result["parsed_data"] = {
            "timestamp": parsed.timestamp,
            "level": parsed.level,
            "service": parsed.service,
            "message": parsed.message,
            "has_stack_trace": parsed.stack_trace is not None,
            "file_references": [
                {"file": f, "line": l} for f, l in parsed.file_references
            ],
        }
        print(f"Parsed: level={parsed.level}, service={parsed.service}")
        if parsed.file_references:
            print(f"Found {len(parsed.file_references)} file reference(s) in stack trace")

        # Step 2: Format for LLM
        formatted_log = format_parsed_log(parsed)

        # Step 3: Optionally fetch source code from GitHub
        code_context = ""
        source_files_fetched = []

        if github_repo_url and parsed.file_references:
            print(f"Fetching source files from {github_repo_url}...")
            fetched_files = fetch_files_for_log(
                github_repo_url, parsed.file_references, token=github_token
            )
            if fetched_files:
                code_context = format_code_context(fetched_files)
                source_files_fetched = list(fetched_files.keys())
                print(f"Fetched {len(source_files_fetched)} file(s): {source_files_fetched}")
            else:
                print("No source files could be fetched from GitHub")
        elif github_repo_url:
            print("GitHub repo provided but no file references found in log")

        # Step 4: Invoke Bedrock with appropriate prompt
        print(f"Calling Bedrock Claude...")
        llm = get_bedrock_claude()

        if code_context:
            prompt = create_code_aware_analysis_prompt()
            chain = prompt | llm
            response = chain.invoke({
                "log_data": formatted_log,
                "code_context": code_context,
            })
        else:
            prompt = create_analysis_prompt()
            chain = prompt | llm
            response = chain.invoke({"log_data": formatted_log})

        analysis_text = response.content
        print(f"Received analysis ({len(analysis_text)} chars)")

        # Step 5: Parse structured sections
        sections = parse_analysis_sections(analysis_text)

        result["analysis"] = {
            "full_text": analysis_text,
            "what_happened": sections.get("what_happened"),
            "root_cause": sections.get("root_cause"),
            "severity": sections.get("severity"),
            "recommended_actions": sections.get("recommended_actions"),
        }

        if code_context:
            result["analysis"]["error_location"] = sections.get("error_location")
            result["analysis"]["suggested_fix"] = sections.get("suggested_fix")
            result["source_files_fetched"] = source_files_fetched

        result["success"] = True

        # Print formatted analysis to CloudWatch logs
        print("\n" + "=" * 60)
        print("LOG ANALYSIS REPORT")
        print("=" * 60)
        print(f"Timestamp: {parsed.timestamp or 'N/A'}")
        print(f"Level:     {parsed.level or 'N/A'}")
        print(f"Service:   {parsed.service or 'N/A'}")
        print("-" * 60)
        print(f"\nWHAT HAPPENED:\n{sections.get('what_happened', 'N/A')}")
        print(f"\nROOT CAUSE:\n{sections.get('root_cause', 'N/A')}")
        print(f"\nSEVERITY:\n{sections.get('severity', 'N/A')}")
        if code_context:
            print(f"\nERROR LOCATION:\n{sections.get('error_location', 'N/A')}")
            print(f"\nSUGGESTED FIX:\n{sections.get('suggested_fix', 'N/A')}")
        print(f"\nRECOMMENDED ACTIONS:\n{sections.get('recommended_actions', 'N/A')}")
        print("=" * 60)
        print("Analysis complete")

    except Exception as e:
        print(f"Error during analysis: {str(e)}")
        result["error"] = str(e)
        result["error_type"] = type(e).__name__

    return result


def parse_analysis_sections(analysis: str) -> Dict[str, str]:
    """
    Parse structured sections from Claude's analysis.

    Args:
        analysis: Full analysis text from Claude

    Returns:
        Dictionary with parsed sections
    """
    sections = {
        "what_happened": None,
        "root_cause": None,
        "severity": None,
        "error_location": None,
        "suggested_fix": None,
        "recommended_actions": None,
    }

    # Map of lowercase keywords to section keys
    section_headers = [
        ("what happened", "what_happened"),
        ("root cause", "root_cause"),
        ("severity", "severity"),
        ("error location", "error_location"),
        ("suggested fix", "suggested_fix"),
        ("recommended action", "recommended_actions"),
    ]

    lines = analysis.split("\n")
    current_section = None
    current_content = []

    for line in lines:
        line_lower = line.lower()

        # Detect section headers
        matched_section = None
        for keyword, section_key in section_headers:
            if keyword in line_lower:
                matched_section = section_key
                break

        if matched_section:
            if current_section and current_content:
                sections[current_section] = "\n".join(current_content).strip()
            current_section = matched_section
            current_content = []
        elif current_section and line.strip():
            # Add content to current section (skip markdown headers)
            if not line.startswith("**") and not line.startswith("#"):
                current_content.append(line)

    # Save last section
    if current_section and current_content:
        sections[current_section] = "\n".join(current_content).strip()

    return sections


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler function.

    Supports multiple invocation patterns:
    1. API Gateway: event['body'] contains JSON with 'log' field
    2. Direct invocation: event['log'] or event['log_string']
    3. CloudWatch Logs: event['awslogs']['data'] (base64 encoded)
    4. S3: event['Records'][0]['s3'] (file reference)

    Args:
        event: Lambda event data
        context: Lambda context object

    Returns:
        Response dictionary with statusCode and body
    """
    print(f"Lambda invoked: {context.function_name}")
    print(f"Event keys: {list(event.keys())}")

    log_string = None
    github_repo_url = None
    github_token = None

    try:
        # Pattern 1: API Gateway
        if 'body' in event:
            body = event['body']
            if isinstance(body, str):
                body = json.loads(body)
            log_string = body.get('log') or body.get('log_string')
            github_repo_url = body.get('github_repo_url')
            github_token = body.get('github_token')

        # Pattern 2: Direct invocation
        elif 'log' in event or 'log_string' in event:
            log_string = event.get('log') or event.get('log_string')
            github_repo_url = event.get('github_repo_url')
            github_token = event.get('github_token')

        # Pattern 3: CloudWatch Logs
        elif 'awslogs' in event:
            import base64
            import gzip
            compressed_payload = base64.b64decode(event['awslogs']['data'])
            uncompressed_payload = gzip.decompress(compressed_payload)
            payload = json.loads(uncompressed_payload)
            if payload.get('logEvents'):
                log_string = payload['logEvents'][0]['message']

        # Pattern 4: S3 Event
        elif 'Records' in event and event['Records']:
            record = event['Records'][0]
            if 's3' in record:
                import boto3
                s3 = boto3.client('s3')
                bucket = record['s3']['bucket']['name']
                key = record['s3']['object']['key']
                print(f"Reading from S3: s3://{bucket}/{key}")
                response = s3.get_object(Bucket=bucket, Key=key)
                log_string = response['Body'].read().decode('utf-8')

        # Also check top-level event for GitHub params (fallback for any pattern)
        if not github_repo_url:
            github_repo_url = event.get('github_repo_url')
        if not github_token:
            github_token = event.get('github_token')

        if not log_string:
            return {
                'statusCode': 400,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({
                    'error': 'No log string provided',
                    'message': 'Provide log in: body.log, event.log, or as CloudWatch/S3 event'
                })
            }

        # Analyze the log
        print(f"Analyzing log (length: {len(log_string)} chars)")
        if github_repo_url:
            print(f"GitHub repo context: {github_repo_url}")
        result = analyze_log(
            log_string,
            github_repo_url=github_repo_url,
            github_token=github_token,
        )

        status_code = 200 if result['success'] else 500

        return {
            'statusCode': status_code,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(result, indent=2)
        }

    except Exception as e:
        print(f"Lambda error: {str(e)}")
        import traceback
        traceback.print_exc()

        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({
                'error': str(e),
                'error_type': type(e).__name__
            })
        }
