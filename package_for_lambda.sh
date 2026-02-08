#!/bin/bash
# Package Lambda deployment for AWS upload
# Creates lambda_deployment.zip ready to upload to Lambda

set -e

echo "=========================================="
echo "Lambda Deployment Package Creator"
echo "=========================================="
echo ""

# Clean up previous build
echo "Step 1: Cleaning up previous build..."
rm -rf package
rm -f lambda_deployment.zip
echo "✓ Cleaned"

# Create package directory
echo ""
echo "Step 2: Creating package directory..."
mkdir -p package
echo "✓ Created package/"

# Install dependencies for Linux (Lambda runtime)
echo ""
echo "Step 3: Installing dependencies for Linux (Lambda compatible)..."
python3 -m pip install -r requirements.txt -t package/ \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.13 \
  --only-binary=:all: \
  --upgrade \
  --quiet
echo "✓ Dependencies installed for Lambda (Linux x86_64)"

# Remove packages already in Lambda runtime (saves ~30MB)
echo ""
echo "Step 3b: Removing packages already in Lambda runtime..."
rm -rf package/boto3 package/boto3-*.dist-info
rm -rf package/botocore package/botocore-*.dist-info
rm -rf package/s3transfer package/s3transfer-*.dist-info
rm -rf package/jmespath package/jmespath-*.dist-info
rm -rf package/urllib3 package/urllib3-*.dist-info
rm -rf package/six* package/six-*.dist-info
rm -rf package/python_dateutil package/python_dateutil-*.dist-info
rm -rf package/dateutil
echo "✓ Removed Lambda-provided packages"

# Remove unnecessary files to reduce size
echo ""
echo "Step 3c: Cleaning up unnecessary files..."
find package/ -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find package/ -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find package/ -type d -name "test" -exec rm -rf {} + 2>/dev/null || true
find package/ -name "*.pyc" -delete 2>/dev/null || true
find package/ -name "*.pyo" -delete 2>/dev/null || true
echo "✓ Cleaned unnecessary files"

# Copy source code
echo ""
echo "Step 4: Copying source code..."
cp -r src package/
cp lambda_function.py package/
echo "✓ Source code copied"

# Create ZIP file
echo ""
echo "Step 5: Creating ZIP file..."
cd package
zip -r ../lambda_deployment.zip . -q
cd ..
echo "✓ ZIP file created"

# Show results
echo ""
echo "=========================================="
echo "✅ Package Ready!"
echo "=========================================="
echo ""
echo "File: lambda_deployment.zip"
echo "Size: $(du -h lambda_deployment.zip | cut -f1)"
echo "Location: $(pwd)/lambda_deployment.zip"
echo ""
echo "Next steps:"
echo "1. Go to AWS Lambda Console"
echo "2. Create/update function (Python 3.11)"
echo "3. Upload lambda_deployment.zip"
echo "4. Set handler: lambda_function.lambda_handler"
echo "5. Set timeout: 60 seconds"
echo "6. Set memory: 512 MB"
echo ""
echo "Or use AWS CLI:"
echo "  aws lambda update-function-code \\"
echo "    --function-name YOUR_FUNCTION_NAME \\"
echo "    --zip-file fileb://lambda_deployment.zip"
echo ""
