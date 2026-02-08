# 📤 Upload Instructions for AWS Lambda

## ✅ Your Package is Ready!

**File:** `lambda_deployment.zip` (36 MB)
**Location:** `/Users/alishaik/lambda_deployment/lambda_deployment.zip`

## 🚀 Upload to AWS Lambda - Step by Step

### Method 1: AWS Console (Easiest)

#### Step 1: Go to Lambda Console
- Open: https://console.aws.amazon.com/lambda/
- Sign in to your AWS account

#### Step 2: Create or Select Function

**For New Function:**
1. Click: **"Create function"**
2. Choose: **"Author from scratch"**
3. Function name: `log-analyzer` (or your choice)
4. Runtime: **Python 3.11**
5. Architecture: **x86_64**
6. Click: **"Create function"**

**For Existing Function:**
1. Click on your function name in the list

#### Step 3: Upload ZIP

1. Scroll to **"Code source"** section
2. Click: **"Upload from"** dropdown
3. Select: **".zip file"**
4. Click: **"Upload"**
5. Browse to: `/Users/alishaik/lambda_deployment/lambda_deployment.zip`
6. Click: **"Save"**
7. Wait for upload (takes ~30 seconds)

#### Step 4: Configure Handler

1. Scroll to **"Runtime settings"**
2. Click: **"Edit"**
3. Handler: `lambda_function.lambda_handler`
4. Click: **"Save"**

#### Step 5: Configure Timeout & Memory

1. Go to **"Configuration"** tab
2. Click **"General configuration"** → **"Edit"**
3. Memory: **512 MB**
4. Timeout: **1 min 0 sec**
5. Click: **"Save"**

#### Step 6: Set Environment Variables

1. Still in **"Configuration"** tab
2. Click **"Environment variables"** → **"Edit"** → **"Add environment variable"**

Add these 4 variables:

| Key | Value |
|-----|-------|
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-5-sonnet-20241022-v2:0` |
| `AWS_REGION` | `us-east-1` |
| `MODEL_TEMPERATURE` | `0.3` |
| `MODEL_MAX_TOKENS` | `2048` |

3. Click: **"Save"**

#### Step 7: Configure IAM Role

1. Go to **"Configuration"** tab → **"Permissions"**
2. Click on the **Role name** (opens IAM console)
3. Click: **"Add permissions"** → **"Create inline policy"**
4. Switch to **JSON** tab
5. Paste:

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
    }
  ]
}
```

6. Click: **"Review policy"**
7. Name: `BedrockInvokePolicy`
8. Click: **"Create policy"**

#### Step 8: Enable Bedrock Models

1. Open new tab: https://console.aws.amazon.com/bedrock/
2. Left sidebar: **"Model access"**
3. Click: **"Manage model access"** or **"Enable specific models"**
4. Find **"Anthropic"** section
5. Check: ✅ **Claude 3.5 Sonnet**
6. Click: **"Request model access"**
7. Wait ~1 minute (usually instant)
8. Verify status: **"Access granted"**

#### Step 9: Test Your Function

1. Go back to Lambda console
2. Click **"Test"** tab
3. Create new test event:
   - Event name: `test-log`
   - Event JSON:

```json
{
  "log": "2026-02-08 10:45:23 ERROR [payment-service] Payment failed\njava.lang.NullPointerException: customerId is null"
}
```

4. Click: **"Save"**
5. Click: **"Test"**
6. Wait ~5-10 seconds
7. Check **Execution results** - should see success! ✅

### Method 2: AWS CLI (Advanced)

```bash
# Navigate to deployment directory
cd /Users/alishaik/lambda_deployment

# Create function (first time only)
aws lambda create-function \
  --function-name log-analyzer \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/YOUR_LAMBDA_ROLE \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://lambda_deployment.zip \
  --timeout 60 \
  --memory-size 512 \
  --environment "Variables={
    BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0,
    AWS_REGION=us-east-1,
    MODEL_TEMPERATURE=0.3,
    MODEL_MAX_TOKENS=2048
  }"

# Update existing function
aws lambda update-function-code \
  --function-name log-analyzer \
  --zip-file fileb://lambda_deployment.zip
```

## 🧪 Test Your Deployment

### Test 1: Simple Error
```json
{
  "log": "2026-02-08 ERROR [test] Test error message"
}
```

### Test 2: Java Exception
```json
{
  "log": "2026-02-08 10:45:23 ERROR [payment-service] Payment failed\njava.lang.NullPointerException: Cannot invoke String.length() because customerId is null\n    at PaymentService.process(PaymentService.java:145)"
}
```

### Test 3: Python Exception
```json
{
  "log": "2026-02-08 14:32:10 ERROR [api] Database error\nTraceback (most recent call last):\n  File 'db.py', line 89\nsqlite3.OperationalError: database is locked"
}
```

## ✅ Verify Success

**Good Response:**
- Execution result: **Succeeded** (green)
- Response contains: `"success": true`
- Analysis sections populated

**Check Logs:**
1. Click **"Monitor"** tab
2. Click **"View CloudWatch logs"**
3. Look for:
   - `Parsing log...`
   - `Calling Bedrock Claude...`
   - `Analysis complete`

## 🔧 Common Issues

### Issue: "Access Denied" from Bedrock
**Fix:** Enable Claude models in Bedrock Console (Step 8 above)

### Issue: "Module not found: langchain_aws"
**Fix:** Repackage - run `./package_for_lambda.sh` again

### Issue: "Task timed out"
**Fix:** Increase timeout to 90-120 seconds (Step 5 above)

### Issue: "No log string provided"
**Fix:** Test event must have `"log"` field with your log string

### Issue: ZIP too large (>50 MB)
**Fix:** Package is 36 MB, should be fine. If still issues, use Lambda Layer for dependencies.

## 📊 What Happens When You Invoke?

1. ⏱️ **0-1s:** Lambda cold start (first invocation only)
2. 📝 **0.001s:** Parse log with regex
3. 🤖 **3-5s:** Call Bedrock Claude API
4. 📤 **0.001s:** Format response
5. ✅ **Total: ~4-6s** for analysis

## 💰 Cost Per Invocation

- **Lambda:** $0.000042 (512 MB, 5s)
- **Bedrock (Sonnet):** $0.006
- **Total:** ~$0.0064 (less than 1 cent)

## 🎯 Next Steps After Upload

1. **Add API Gateway** - Create REST API endpoint
2. **Connect CloudWatch** - Auto-analyze production logs
3. **Set up Alarms** - Get notified on errors
4. **Create Dashboard** - Visualize insights

## 📞 Need Help?

- **AWS Lambda Docs:** https://docs.aws.amazon.com/lambda/
- **Bedrock Docs:** https://docs.aws.amazon.com/bedrock/
- **Test in Console:** Easy debugging with test events

---

**Ready to upload!** 🚀 The ZIP file is at:
`/Users/alishaik/lambda_deployment/lambda_deployment.zip`
