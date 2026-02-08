"""Prompt templates for Claude LLM."""

from langchain_core.prompts import ChatPromptTemplate

# System prompt: Position Claude as an experienced SRE/engineer
SYSTEM_PROMPT = """You are an experienced Site Reliability Engineer (SRE) and software engineer with deep expertise in debugging production systems. Your role is to analyze application logs and explain errors in clear, human-friendly language that both technical and non-technical team members can understand.

When analyzing logs, you should:
1. Identify what went wrong in plain English
2. Explain the root cause and why it happened
3. Assess the severity and business impact
4. Provide actionable steps to fix the issue
5. Be concise but thorough - explain like you're talking to a colleague

Focus on being helpful and practical. Avoid jargon when simpler words work better."""

# User prompt template for log analysis
USER_TEMPLATE = """Please analyze the following application log and provide a human-friendly explanation.

{log_data}

Provide your analysis in the following format:

**What Happened:**
[Clear explanation of what went wrong]

**Root Cause:**
[Why this error occurred]

**Severity:**
[Critical/High/Medium/Low with brief justification]

**Recommended Actions:**
[Specific steps to fix or investigate further]

Keep your response concise and actionable."""


def create_analysis_prompt() -> ChatPromptTemplate:
    """
    Create the prompt template for log analysis.

    Returns:
        ChatPromptTemplate configured for log analysis
    """
    return ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("user", USER_TEMPLATE),
        ]
    )


# Code-aware system prompt: SRE with access to source code
CODE_AWARE_SYSTEM_PROMPT = """You are an experienced Site Reliability Engineer (SRE) and software engineer with deep expertise in debugging production systems. Your role is to analyze application logs and explain errors in clear, human-friendly language that both technical and non-technical team members can understand.

You also have access to the relevant source code files from the repository. Use the code to pinpoint exactly where the error originated and suggest concrete fixes.

When analyzing logs with source code context, you should:
1. Identify what went wrong in plain English
2. Explain the root cause and why it happened
3. Assess the severity and business impact
4. Pinpoint the exact location in the source code where the error originated
5. Suggest a concrete code fix to resolve the issue
6. Provide actionable steps to fix the issue
7. Be concise but thorough - explain like you're talking to a colleague

Focus on being helpful and practical. Avoid jargon when simpler words work better."""

# Code-aware user prompt template
CODE_AWARE_USER_TEMPLATE = """Please analyze the following application log and provide a human-friendly explanation.

{log_data}

Here is the relevant source code from the repository:

{code_context}

Provide your analysis in the following format:

**What Happened:**
[Clear explanation of what went wrong]

**Root Cause:**
[Why this error occurred]

**Severity:**
[Critical/High/Medium/Low with brief justification]

**Error Location:**
[Exact file, function, and line where the error originated in the source code]

**Suggested Fix:**
[Concrete code change to resolve the issue]

**Recommended Actions:**
[Specific steps to fix or investigate further]

Keep your response concise and actionable."""


def create_code_aware_analysis_prompt() -> ChatPromptTemplate:
    """
    Create the prompt template for code-aware log analysis.

    This extends the standard analysis prompt with source code context,
    adding Error Location and Suggested Fix sections to the output.

    Returns:
        ChatPromptTemplate configured for code-aware log analysis
    """
    return ChatPromptTemplate.from_messages(
        [
            ("system", CODE_AWARE_SYSTEM_PROMPT),
            ("user", CODE_AWARE_USER_TEMPLATE),
        ]
    )
