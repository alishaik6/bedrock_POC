# AWS Lambda Deployment Package - Log Analyzer

Clean, production-ready Lambda package for analyzing application logs using Claude via AWS Bedrock.

## 📦 What's Included

```
lambda_deployment/
├── lambda_function.py          # Lambda handler (entry point)
├── requirements.txt            # Python dependencies
├── src/
│   ├── parsers/
│   │   └── log_parser.py      # Log parsing logic
│   └── agent/
│       └── prompts.py         # Claude prompt templates
├── package_for_lambda.sh      # Creates deployment ZIP ⭐
└── README.md                  # This file
```

## 🚀 Quick Start - 3 Steps

### Step 1: Create ZIP Package

```bash
cd /Users/alishaik/lambda_deployment
./package_for_lambda.sh
```

This creates `lambda_deployment.zip` - ready to upload!

### Step 2: Upload to Lambda

**Upload via AWS Console:**
1. Go to: https://console.aws.amazon.com/lambda
2. Click: "Create function" or select existing function
3. Runtime: Python 3.11
4. Click: "Upload from" → ".zip file"
5. Select: `lambda_deployment.zip`
6. Click: "Save"

**Configure:**
- Handler: `lambda_function.lambda_handler`
- Timeout: 60 seconds
- Memory: 512 MB

### Step 3: Set Environment Variables

In Lambda Configuration → Environment variables:

```
BEDROCK_MODEL_ID = anthropic.claude-3-5-sonnet-20241022-v2:0
AWS_REGION = us-east-1
MODEL_TEMPERATURE = 0.3
MODEL_MAX_TOKENS = 2048
```

## ⚙️ IAM Role Requirements

Your Lambda execution role needs:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel"
      ],
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "*"
    }
  ]
}
```

## 🔐 Enable Bedrock Access (Required!)

**Before first use:**
1. AWS Console → Amazon Bedrock
2. Left sidebar → "Model access"
3. Click: "Enable specific models"
4. Select: ✅ Claude 3.5 Sonnet
5. Click: "Request model access"
6. Wait: ~1 minute (usually instant)

## 🧪 Test Your Lambda

**Test Event (in Lambda console):**
```json
{
  "log": "2026-02-08 10:45:23 ERROR [payment-service] Failed to process payment\njava.lang.NullPointerException: customerId is null"
}
```

**Expected Response:**
```json
{
  "success": true,
  "parsed_data": {
    "timestamp": "2026-02-08 10:45:23",
    "level": "ERROR",
    "service": "payment-service",
    "message": "Failed to process payment",
    "has_stack_trace": true
  },
  "analysis": {
    "what_happened": "Payment failed due to null customer ID...",
    "root_cause": "Missing customer ID validation...",
    "severity": "High - blocking payments...",
    "recommended_actions": "1. Add null checking..."
  }
}
```

## 📋 Supported Input Formats

### 1. Direct Invocation
```json
{
  "log": "your log string here"
}
```

### 2. API Gateway
```json
{
  "body": "{\"log\": \"your log string\"}"
}
```

### 3. CloudWatch Logs
Automatically handled - subscribe your log group to this Lambda

### 4. S3 Events
Automatically handled - reads log files from S3

## 🔄 Update Lambda Code

After making changes:

```bash
# Repackage
./package_for_lambda.sh

# Upload new ZIP in Lambda console
# OR use CLI:
aws lambda update-function-code \
  --function-name YOUR_FUNCTION_NAME \
  --zip-file fileb://lambda_deployment.zip
```

## 📊 Log Formats Supported

✅ Standard format: `2026-02-08 10:45:23 ERROR [service] message`
✅ ISO timestamps: `2026-02-08T10:45:23.123Z ERROR service message`
✅ Stack traces (Java, Python, Node.js, etc.)
✅ Simple format: `ERROR: message`
✅ Malformed logs (graceful handling)

## 💰 Cost Estimate

**Per log analysis:**
- Lambda (512MB, 5s): $0.000042
- Bedrock (Claude Sonnet): $0.006
- **Total: ~$0.0064** (less than 1 cent!)

**Monthly costs:**
- 1,000 logs/day ≈ $192/month
- 10,000 logs/day ≈ $1,920/month

**Tip:** Use Claude Haiku for 80% cost savings!

## 🔧 Configuration Options

### Available Bedrock Models

| Model | Model ID | Best For | Cost |
|-------|----------|----------|------|
| Claude 3.5 Sonnet | `anthropic.claude-3-5-sonnet-20241022-v2:0` | Best quality | $$ |
| Claude 3 Haiku | `anthropic.claude-3-haiku-20240307-v1:0` | Fast & cheap | $ |

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `BEDROCK_MODEL_ID` | Sonnet | Which Claude model to use |
| `AWS_REGION` | `us-east-1` | AWS region for Bedrock |
| `MODEL_TEMPERATURE` | `0.3` | Response randomness (0-1) |
| `MODEL_MAX_TOKENS` | `2048` | Max response length |

## 🔍 Monitoring

**View logs:**
```bash
aws logs tail /aws/lambda/YOUR_FUNCTION_NAME --follow
```

**In Console:**
- CloudWatch → Log groups → `/aws/lambda/YOUR_FUNCTION_NAME`
- CloudWatch → Metrics → Lambda → YOUR_FUNCTION_NAME

## 🚨 Troubleshooting

### Error: "Access Denied" from Bedrock
**Fix:** Enable Claude models in Bedrock Console (see "Enable Bedrock Access" above)

### Error: "Module not found"
**Fix:** Run `./package_for_lambda.sh` to repackage with dependencies

### Error: "Task timed out after 3.00 seconds"
**Fix:** Increase Lambda timeout to 60 seconds in Configuration

### Error: "No log string provided"
**Fix:** Ensure your event has `"log"` field with log string

## 📁 Package Contents After Building

After running `./package_for_lambda.sh`:

```
package/                        # Build directory
├── lambda_function.py
├── src/
├── langchain_aws/              # Installed dependencies
├── langchain_core/
├── pydantic/
└── ... (other dependencies)

lambda_deployment.zip           # Upload this to Lambda! ⭐
```

## 🧹 Clean Up

```bash
# Remove build artifacts
rm -rf package/
rm lambda_deployment.zip

# Keep source code:
# - lambda_function.py
# - src/
# - requirements.txt
# - package_for_lambda.sh
```

## 📞 Support

- **AWS Lambda:** https://docs.aws.amazon.com/lambda/
- **AWS Bedrock:** https://docs.aws.amazon.com/bedrock/
- **LangChain-AWS:** https://python.langchain.com/docs/integrations/platforms/aws

---

**You're all set!** 🚀
Run `./package_for_lambda.sh` and upload `lambda_deployment.zip` to Lambda.
