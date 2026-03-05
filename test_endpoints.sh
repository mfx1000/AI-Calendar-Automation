#!/bin/bash

# Test Script for image2calendar.com Endpoints
# This script tests all the configured routes and endpoints

set -e

echo "🧪 Testing image2calendar.com endpoints"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[FAIL]${NC} $1"
}

# Function to test HTTP endpoint
test_endpoint() {
    local url="$1"
    local description="$2"
    local expected_status="${3:-200}"

    print_status "Testing $description: $url"

    # Make request and capture response
    response=$(curl -s -w "HTTPSTATUS:%{http_code};TIME:%{time_total}" "$url" 2>/dev/null)
    http_body=$(echo "$response" | sed 's/HTTPSTATUS.*$//')
    http_status=$(echo "$response" | grep -o "HTTPSTATUS:[0-9]*" | cut -d: -f2)
    response_time=$(echo "$response" | grep -o "TIME:[0-9.]*" | cut -d: -f2)

    if [ "$http_status" = "$expected_status" ]; then
        print_success "$description - Status: $http_status, Time: ${response_time}s"

        # Show response for health check
        if [[ "$url" == *"/health" ]]; then
            echo "   Response: $http_body"
        fi
    else
        print_error "$description - Expected: $expected_status, Got: $http_status"
        echo "   Response: $http_body"
        return 1
    fi
}

# Test HTTPS redirect
test_https_redirect() {
    print_status "Testing HTTPS redirect from HTTP"

    response=$(curl -s -I http://image2calendar.com/ 2>/dev/null | head -n 1)
    if echo "$response" | grep -q "301 Moved Permanently"; then
        print_success "HTTP to HTTPS redirect working"
    else
        print_warning "HTTP to HTTPS redirect not working"
        echo "   Response: $response"
    fi
}

# Test SSL certificate
test_ssl_certificate() {
    print_status "Testing SSL certificate"

    if curl -s --connect-timeout 5 https://image2calendar.com/ > /dev/null 2>&1; then
        print_success "SSL certificate is valid"
    else
        print_error "SSL certificate issue or connection failed"
        return 1
    fi
}

# Main test function
main() {
    echo "🌐 Starting endpoint tests for image2calendar.com"
    echo "=================================================="

    # Test basic connectivity
    echo ""
    echo "🔗 Testing basic connectivity:"
    test_https_redirect
    test_ssl_certificate

    # Test main website
    echo ""
    echo "🏠 Testing main website:"
    test_endpoint "https://image2calendar.com/" "Main website" "200"
    test_endpoint "https://www.image2calendar.com/" "WWW subdomain" "200"

    # Test API endpoints (proxied to Cloud Run)
    echo ""
    echo "🔌 Testing API endpoints (Cloud Run):"
    test_endpoint "https://image2calendar.com/health" "Health check" "200"
    test_endpoint "https://image2calendar.com/docs" "API documentation" "200"

    # Test webhook endpoints (these will return 405 or other codes from Cloud Run)
    echo ""
    echo "🪝 Testing webhook endpoints:"
    print_status "Note: Webhook endpoints may return 405/422 (expected for GET requests)"

    # Test Polar webhook (should return method not allowed or validation error)
    response=$(curl -s -w "HTTPSTATUS:%{http_code}" -X GET https://image2calendar.com/webhooks/polar 2>/dev/null)
    status=$(echo "$response" | grep -o "HTTPSTATUS:[0-9]*" | cut -d: -f2)
    if [ "$status" = "405" ] || [ "$status" = "422" ] || [ "$status" = "400" ]; then
        print_success "Polar webhook endpoint reachable - Status: $status"
    else
        print_warning "Polar webhook endpoint - Status: $status (may be normal)"
    fi

    # Test Telegram webhook
    response=$(curl -s -w "HTTPSTATUS:%{http_code}" -X GET https://image2calendar.com/webhook/telegram 2>/dev/null)
    status=$(echo "$response" | grep -o "HTTPSTATUS:[0-9]*" | cut -d: -f2)
    if [ "$status" = "405" ] || [ "$status" = "422" ] || [ "$status" = "400" ]; then
        print_success "Telegram webhook endpoint reachable - Status: $status"
    else
        print_warning "Telegram webhook endpoint - Status: $status (may be normal)"
    fi

    # Test OAuth callback endpoint
    print_status "Testing OAuth callback endpoint (should redirect or show error)"
    response=$(curl -s -w "HTTPSTATUS:%{http_code}" -X GET "https://image2calendar.com/auth/google/callback?code=test" 2>/dev/null)
    status=$(echo "$response" | grep -o "HTTPSTATUS:[0-9]*" | cut -d: -f2)
    if [ "$status" = "400" ] || [ "$status" = "422" ] || [ "$status" = "500" ]; then
        print_success "OAuth callback endpoint reachable - Status: $status"
    else
        print_warning "OAuth callback endpoint - Status: $status"
    fi

    # Test error pages
    echo ""
    echo "❌ Testing error handling:"
    test_endpoint "https://image2calendar.com/nonexistent" "404 page" "404"

    # Performance test
    echo ""
    echo "⚡ Testing performance:"
    print_status "Running performance test (10 requests)..."

    # Test response times
    total_time=0
    successful_requests=0

    for i in {1..10}; do
        start_time=$(date +%s.%N)
        if curl -s --connect-timeout 5 https://image2calendar.com/health > /dev/null 2>&1; then
            end_time=$(date +%s.%N)
            request_time=$(echo "$end_time - $start_time" | bc -l 2>/dev/null || echo "0")
            total_time=$(echo "$total_time + $request_time" | bc -l 2>/dev/null || echo "0")
            successful_requests=$((successful_requests + 1))
        fi
    done

    if [ "$successful_requests" -gt 0 ]; then
        avg_time=$(echo "scale=3; $total_time / $successful_requests" | bc -l 2>/dev/null || echo "0")
        print_success "Performance test: $successful_requests/10 successful, Avg: ${avg_time}s"
    else
        print_error "Performance test: 0/10 successful"
    fi

    # Summary
    echo ""
    echo "📊 Test Summary:"
    echo "=================="
    echo "✅ If you see mostly green [PASS] messages, your setup is working!"
    echo "⚠️  Some webhook endpoints may show warnings - this is normal for GET requests"
    echo "🔧 Make sure to update webhook URLs in Polar.sh and Telegram dashboards"
    echo ""
    echo "🔗 Required webhook URLs to configure:"
    echo "   • Polar.sh: https://image2calendar.com/webhooks/polar"
    echo "   • Telegram: https://image2calendar.com/webhook/telegram"
    echo "   • Google OAuth: https://image2calendar.com/auth/google/callback"
    echo ""
    echo "🎉 Testing completed!"

    # Check if we should run continuously
    if [ "$1" = "monitor" ]; then
        echo ""
        print_status "Running in monitor mode - press Ctrl+C to stop"
        while true; do
            sleep 60
            test_endpoint "https://image2calendar.com/health" "Health check (monitor)" "200"
        done
    fi
}

# Help function
show_help() {
    echo "Usage: $0 [monitor]"
    echo ""
    echo "This script tests all configured endpoints for image2calendar.com"
    echo ""
    echo "Arguments:"
    echo "  monitor    Run continuously every 60 seconds for monitoring"
    echo ""
    echo "Examples:"
    echo "  $0                    # Run all tests once"
    echo "  $0 monitor           # Run continuously for monitoring"
}

# Check arguments
if [ "$1" = "help" ] || [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    show_help
    exit 0
fi

# Run main function
main "$@"
