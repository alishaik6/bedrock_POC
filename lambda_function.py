"""
AWS Lambda handler for Log Analysis using Amazon Bedrock.

This Lambda function analyzes application logs using Claude via AWS Bedrock.
"""

import json
import os
from typing import Any, Dict

from src.parsers.log_parser import parse_log, format_parsed_log
from src.agent.prompts import create_analysis_prompt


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


def analyze_log(log_string: str) -> Dict[str, Any]:
    """
    Analyze a log string using Claude via Bedrock.

    Args:
        log_string: Raw log string to analyze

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
            "has_stack_trace": parsed.stack_trace is not None
        }
        print(f"Parsed: level={parsed.level}, service={parsed.service}")

        # Step 2: Format for LLM
        formatted_log = format_parsed_log(parsed)

        # Step 3: Invoke Bedrock
        print(f"Calling Bedrock Claude...")
        prompt = create_analysis_prompt()
        llm = get_bedrock_claude()
        chain = prompt | llm

        response = chain.invoke({"log_data": formatted_log})
        analysis_text = response.content
        print(f"Received analysis ({len(analysis_text)} chars)")

        # Step 4: Parse structured sections
        sections = parse_analysis_sections(analysis_text)

        result["analysis"] = {
            "full_text": analysis_text,
            "what_happened": sections.get("what_happened"),
            "root_cause": sections.get("root_cause"),
            "severity": sections.get("severity"),
            "recommended_actions": sections.get("recommended_actions")
        }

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
        "recommended_actions": None
    }

    lines = analysis.split("\n")
    current_section = None
    current_content = []

    for line in lines:
        line_lower = line.lower()

        # Detect section headers
        if "what happened" in line_lower:
            if current_section and current_content:
                sections[current_section] = "\n".join(current_content).strip()
            current_section = "what_happened"
            current_content = []
        elif "root cause" in line_lower:
            if current_section and current_content:
                sections[current_section] = "\n".join(current_content).strip()
            current_section = "root_cause"
            current_content = []
        elif "severity" in line_lower:
            if current_section and current_content:
                sections[current_section] = "\n".join(current_content).strip()
            current_section = "severity"
            current_content = []
        elif "recommended action" in line_lower:
            if current_section and current_content:
                sections[current_section] = "\n".join(current_content).strip()
            current_section = "recommended_actions"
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

    try:
        # Pattern 1: API Gateway
        if 'body' in event:
            body = event['body']
            if isinstance(body, str):
                body = json.loads(body)
            log_string = body.get('log') or body.get('log_string')

        # Pattern 2: Direct invocation
        elif 'log' in event:
            log_string = event['log']
        elif 'log_string' in event:
            log_string = event['log_string']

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
        result = analyze_log(log_string)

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
