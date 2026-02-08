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
