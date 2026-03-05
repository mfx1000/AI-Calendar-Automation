#!/usr/bin/env python3
"""
Payment Integration Diagnostic Script

This script diagnoses common Polar.sh payment integration issues
and provides automated fixes where possible.
"""

import os
import json
import requests
from dotenv import load_dotenv
import sys

# Load environment variables
load_dotenv()

class PaymentDiagnostic:
    def __init__(self):
        self.api_base = "https://sandbox-api.polar.sh/v1"
        self.checkout_base = "https://sandbox.polar.sh"
        self.token = os.getenv("POLAR_ACCESS_TOKEN")
        self.monthly_product_id = os.getenv("POLAR_MONTHLY_PRODUCT_ID")
        self.annual_product_id = os.getenv("POLAR_ANNUAL_PRODUCT_ID")

        print("🔍 Payment Integration Diagnostic")
        print("=" * 50)

    def check_environment(self):
        """Check environment configuration"""
        print("\n📋 1. Environment Check")

        issues = []

        if not self.token:
            issues.append("❌ POLAR_ACCESS_TOKEN not set")
        else:
            print(f"✅ POLAR_ACCESS_TOKEN: {self.token[:20]}...")

        if not self.monthly_product_id or self.monthly_product_id == "prod_monthly_placeholder":
            issues.append("❌ POLAR_MONTHLY_PRODUCT_ID not set or placeholder")
        else:
            print(f"✅ POLAR_MONTHLY_PRODUCT_ID: {self.monthly_product_id}")

        if not self.annual_product_id or self.annual_product_id == "prod_annual_placeholder":
            issues.append("❌ POLAR_ANNUAL_PRODUCT_ID not set or placeholder")
        else:
            print(f"✅ POLAR_ANNUAL_PRODUCT_ID: {self.annual_product_id}")

        print(f"✅ API Base URL: {self.api_base}")

        return issues

    def test_api_connection(self):
        """Test API connection"""
        print("\n🌐 2. API Connection Test")

        try:
            headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }

            response = requests.get(f"{self.api_base}/products", headers=headers)

            if response.status_code == 200:
                print("✅ API connection successful")
                return True
            elif response.status_code == 401:
                print("❌ Authentication failed - check your access token")
                return False
            else:
                print(f"❌ API error: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False

    def check_products(self):
        """Check product configuration"""
        print("\n📦 3. Product Configuration Check")

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        issues = []

        # Check monthly product
        if self.monthly_product_id and self.monthly_product_id != "prod_monthly_placeholder":
            try:
                response = requests.get(f"{self.api_base}/products/{self.monthly_product_id}", headers=headers)
                if response.status_code == 200:
                    product = response.json()
                    print(f"✅ Monthly Product: {product.get('name', 'Unknown')}")
                    print(f"   Status: {'Active' if product.get('is_active', False) else 'Inactive'}")
                    if not product.get('is_active', False):
                        issues.append(f"Monthly product {self.monthly_product_id} is not active")
                else:
                    issues.append(f"Monthly product {self.monthly_product_id} not found ({response.status_code})")
            except Exception as e:
                issues.append(f"Error checking monthly product: {e}")

        # Check annual product
        if self.annual_product_id and self.annual_product_id != "prod_annual_placeholder":
            try:
                response = requests.get(f"{self.api_base}/products/{self.annual_product_id}", headers=headers)
                if response.status_code == 200:
                    product = response.json()
                    print(f"✅ Annual Product: {product.get('name', 'Unknown')}")
                    print(f"   Status: {'Active' if product.get('is_active', False) else 'Inactive'}")
                    if not product.get('is_active', False):
                        issues.append(f"Annual product {self.annual_product_id} is not active")
                else:
                    issues.append(f"Annual product {self.annual_product_id} not found ({response.status_code})")
            except Exception as e:
                issues.append(f"Error checking annual product: {e}")

        return issues

    def list_all_products(self):
        """List all products in sandbox"""
        print("\n📋 4. All Sandbox Products")

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.get(f"{self.api_base}/products", headers=headers)
            if response.status_code == 200:
                data = response.json()
                products = data.get('items', [])

                if not products:
                    print("❌ No products found in sandbox")
                    return []

                print(f"Found {len(products)} products:")
                for product in products:
                    status = "✅ Active" if product.get('is_active', False) else "❌ Inactive"
                    print(f"  {status} {product['id']}: {product['name']}")

                return products
            else:
                print(f"❌ Failed to list products: {response.status_code}")
                return []

        except Exception as e:
            print(f"❌ Error listing products: {e}")
            return []

    def test_checkout_creation(self):
        """Test checkout creation"""
        print("\n🛒 5. Checkout Creation Test")

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        issues = []

        # Test monthly checkout
        if self.monthly_product_id and self.monthly_product_id != "prod_monthly_placeholder":
            try:
                payload = {
                    "product_id": self.monthly_product_id,
                    "success_url": "https://example.com/success"
                }

                response = requests.post(f"{self.api_base}/checkouts", headers=headers, json=payload)

                if response.status_code == 201:
                    checkout = response.json()
                    print(f"✅ Monthly checkout created: {checkout.get('url', 'No URL')}")
                else:
                    print(f"❌ Monthly checkout failed: {response.status_code} - {response.text}")
                    issues.append(f"Monthly checkout creation failed: {response.text}")

            except Exception as e:
                issues.append(f"Monthly checkout error: {e}")

        # Test annual checkout
        if self.annual_product_id and self.annual_product_id != "prod_annual_placeholder":
            try:
                payload = {
                    "product_id": self.annual_product_id,
                    "success_url": "https://example.com/success"
                }

                response = requests.post(f"{self.api_base}/checkouts", headers=headers, json=payload)

                if response.status_code == 201:
                    checkout = response.json()
                    print(f"✅ Annual checkout created: {checkout.get('url', 'No URL')}")
                else:
                    print(f"❌ Annual checkout failed: {response.status_code} - {response.text}")
                    issues.append(f"Annual checkout creation failed: {response.text}")

            except Exception as e:
                issues.append(f"Annual checkout error: {e}")

        return issues

    def generate_fixes(self, env_issues, product_issues, checkout_issues):
        """Generate fixes based on issues found"""
        print("\n🔧 6. Recommended Fixes")

        fixes = []

        # Environment fixes
        if env_issues:
            print("\n📝 Environment Fixes:")
            for issue in env_issues:
                print(f"  • {issue}")
                if "POLAR_ACCESS_TOKEN" in issue:
                    fixes.append("Set POLAR_ACCESS_TOKEN in your .env file")
                elif "PRODUCT_ID" in issue:
                    fixes.append("Set correct POLAR_MONTHLY_PRODUCT_ID and POLAR_ANNUAL_PRODUCT_ID")

        # Product fixes
        if product_issues:
            print("\n📦 Product Fixes:")
            for issue in product_issues:
                print(f"  • {issue}")
                if "not active" in issue:
                    fixes.append("Publish/activate products in Polar.sh sandbox dashboard")
                elif "not found" in issue:
                    fixes.append("Create products in sandbox or update product IDs in .env")

        # Checkout fixes
        if checkout_issues:
            print("\n🛒 Checkout Fixes:")
            for issue in checkout_issues:
                print(f"  • {issue}")
                if "authentication" in issue.lower():
                    fixes.append("Verify POLAR_ACCESS_TOKEN is correct for sandbox")
                elif "product" in issue.lower():
                    fixes.append("Check product IDs and ensure products are active")

        return fixes

    def run_diagnostic(self):
        """Run complete diagnostic"""
        print("Starting comprehensive payment diagnostic...\n")

        # Run all checks
        env_issues = self.check_environment()
        api_ok = self.test_api_connection()

        if not api_ok:
            print("\n❌ Cannot continue without API access")
            return

        product_issues = self.check_products()
        all_products = self.list_all_products()
        checkout_issues = self.test_checkout_creation()

        # Generate summary
        all_issues = env_issues + product_issues + checkout_issues
        fixes = self.generate_fixes(env_issues, product_issues, checkout_issues)

        print("\n" + "=" * 50)
        print("📊 DIAGNOSTIC SUMMARY")
        print("=" * 50)

        if not all_issues:
            print("🎉 No issues found! Your payment integration should work.")
            print("\nNext steps:")
            print("1. Test payment links: python test_payment_flow.py")
            print("2. Start your bot: python start_bot.py")
            print("3. Send calendar image to test subscription flow")
        else:
            print(f"❌ Found {len(all_issues)} issues:")
            for i, issue in enumerate(all_issues, 1):
                print(f"  {i}. {issue}")

            print(f"\n🔧 Recommended fixes ({len(fixes)}):")
            for i, fix in enumerate(fixes, 1):
                print(f"  {i}. {fix}")

        # Show current configuration
        print(f"\n📋 Current Configuration:")
        print(f"  API Base: {self.api_base}")
        print(f"  Checkout Base: {self.checkout_base}")
        print(f"  Monthly Product: {self.monthly_product_id or 'Not set'}")
        print(f"  Annual Product: {self.annual_product_id or 'Not set'}")

        if all_products:
            print(f"  Total Products: {len(all_products)}")
            active_products = [p for p in all_products if p.get('is_active', False)]
            print(f"  Active Products: {len(active_products)}")

def main():
    """Main entry point"""
    diagnostic = PaymentDiagnostic()
    diagnostic.run_diagnostic()

if __name__ == "__main__":
    main()
