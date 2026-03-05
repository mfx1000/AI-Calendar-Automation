# Troubleshooting Payment Link 404 Issues

## 1. Check Your Sandbox Products
curl -X GET "https://sandbox-api.polar.sh/v1/products" \
  -H "Authorization: Bearer " \
  -H "Content-Type: application/json" | jq '.'

## 2. Verify Product Details
curl -X GET "https://sandbox-api.polar.sh/v1/products/YOUR_PRODUCT_ID" \
  -H "Authorization: Bearer " \
  -H "Content-Type: application/json" | jq '.'

## 3. Test Checkout Creation Directly
curl -X POST "https://sandbox-api.polar.sh/v1/checkouts" \
  -H "Authorization: Bearer " \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": "YOUR_PRODUCT_ID",
    "success_url": "https://example.com/success"
  }' | jq '.'

## 4. Check Your .env Configuration
echo "=== Environment Check ==="
echo "POLAR_ACCESS_TOKEN: ..."
echo "POLAR_MONTHLY_PRODUCT_ID: "
echo "POLAR_ANNUAL_PRODUCT_ID: "
echo "API_BASE_URL: https://sandbox-api.polar.sh/v1"

