"""
Local test harness for the Lambda function.

Usage:
    python3 test_local.py                  # run all tests
    python3 test_local.py basic            # log-only test
    python3 test_local.py github           # log + public GitHub repo
    python3 test_local.py no_trace         # log with no stack trace + repo
"""

import json
import sys
from lambda_function import lambda_handler


class FakeContext:
    """Mimics the Lambda context object."""
    function_name = "log-analyzer-local"
    memory_limit_in_mb = 512
    invoked_function_arn = "arn:aws:lambda:us-east-1:123456789:function:local"
    aws_request_id = "local-test-request-id"
    log_group_name = "/aws/lambda/local"
    log_stream_name = "local-stream"

    def get_remaining_time_in_millis(self):
        return 300000


# ── Test events ──────────────────────────────────────────────

EVENTS = {
    # Test 1: Basic log-only analysis (no GitHub)
    "basic": {
        "log_string": (
            "2026-02-08 15:51:13 ERROR [payment-service] "
            "Failed to fetch customer data "
            "java.lang.NullPointerException: Cannot invoke String.substring(int) "
            "because email is null "
            "at com.example.payment.PaymentService.getAllCustomers(PaymentService.java:38)"
        ),
    },

    # Test 2: Log + public GitHub repo (fetches source code)
    "github": {
        "log_string": (
            "2026-02-08 15:51:13 ERROR [payment-service] "
            "Failed to fetch customer data "
            "java.lang.NullPointerException: Cannot invoke String.substring(int) "
            "because email is null "
            "at com.example.payment.PaymentService.getAllCustomers(PaymentService.java:38)"
        ),
        "github_repo_url": "https://github.com/alishaik6/payment-service",
    },

    # Test 3: Log with no stack trace + repo URL (should still work, just no code context)
    "no_trace": {
        "log_string": "2026-02-08 10:00:00 ERROR [auth-service] Database connection refused",
        "github_repo_url": "https://github.com/alishaik6/payment-service",
    },

    # Test 4: API Gateway format
    "api_gateway": {
        "body": json.dumps({
            "log_string": (
                "2026-02-08 15:51:13 ERROR [payment-service] "
                "Failed to fetch customer data "
                "java.lang.NullPointerException: Cannot invoke String.substring(int) "
                "because email is null "
                "at com.example.payment.PaymentService.getAllCustomers(PaymentService.java:38)"
            ),
            "github_repo_url": "https://github.com/alishaik6/payment-service",
        }),
    },
}


def run_test(name, event):
    print(f"\n{'=' * 60}")
    print(f"  TEST: {name}")
    print(f"{'=' * 60}\n")

    response = lambda_handler(event, FakeContext())

    print(f"\n{'─' * 60}")
    print(f"  STATUS: {response['statusCode']}")
    print(f"{'─' * 60}\n")

    body = json.loads(response["body"])
    print(json.dumps(body, indent=2))
    return response["statusCode"]


if __name__ == "__main__":
    args = sys.argv[1:]

    if args:
        # Run specific test(s)
        for name in args:
            if name not in EVENTS:
                print(f"Unknown test: {name}")
                print(f"Available: {', '.join(EVENTS.keys())}")
                sys.exit(1)
            run_test(name, EVENTS[name])
    else:
        # Run all tests
        results = {}
        for name, event in EVENTS.items():
            status = run_test(name, event)
            results[name] = status

        print(f"\n{'=' * 60}")
        print("  SUMMARY")
        print(f"{'=' * 60}")
        for name, status in results.items():
            icon = "PASS" if status == 200 else "FAIL"
            print(f"  [{icon}] {name} -> {status}")
