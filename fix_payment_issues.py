#!/usr/bin/env python3
"""
Automated Payment Issue Fixer

This script automatically fixes common Polar.sh payment integration issues
based on diagnostic results.
"""

import os
import json
import requests
from dotenv import load_dotenv
import sys

# Load environment variables
load_dotenv()

class PaymentFixer:
    def __init__(self):
        self.api_base = "https://sandbox-api.polar.sh/v1"
        self.token = os.getenv("POLAR_ACCESS_TOKEN")

        print("🔧 Automated Payment Issue Fixer")
        print("=" * 50)

    def backup_env_file(self):
        """Create backup of .env file"""
        if os.path.exists('.env'):
            import shutil
            backup_file = '.env.backup'
            shutil.copy('.env', backup_file)
            print(f"✅ Created backup: {backup_file}")
            return True
        return False

    def update_env_variable(self, key, value):
        """Update environment variable in .env file"""
        env_file = '.env'

        # Read current content
        if os.path.exists(env_file):
            with open(env_file, 'r') as f:
                lines = f.readlines()
        else:
            lines = []

        # Update or add the variable
        updated = False
        for i, line in enumerate(lines):
            if line.startswith(f'{key}='):
                lines[i] = f'{key}={value}\n'
                updated = True
                break

        if not updated:
            lines.append(f'{key}={value}\n')

        # Write back to file
        with open(env_file, 'w') as f:
            f.writelines(lines)

        print(f"✅ Updated {key} in .env file")

    def get_sandbox_products(self):
        """Get all products from sandbox"""
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.get(f"{self.api_base}/products", headers=headers)
            if response.status_code == 200:
                data = response.json()
                return data.get('items', [])
            else:
                print(f"❌ Failed to get products: {response.status_code}")
                return []
        except Exception as e:
            print(f"❌ Error getting products: {e}")
            return []

    def find_correct_products(self):
        """Find the correct monthly and annual products"""
        products = self.get_sandbox_products()

        if not products:
            print("❌ No products found in sandbox")
            return None, None

        monthly_product = None
        annual_product = None

        for product in products:
            name = product.get('name', '').lower()
            if 'monthly' in name and not monthly_product:
                monthly_product = product
            elif 'annual' in name and not annual_product:
                annual_product = product

        return monthly_product, annual_product

    def activate_product(self, product_id):
        """Activate a product if it's inactive"""
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        try:
            # Get current product
            response = requests.get(f"{self.api_base}/products/{product_id}", headers=headers)
            if response.status_code != 200:
                print(f"❌ Cannot get product {product_id}")
                return False

            product = response.json()

            # If product is not active, we need to update it
            if not product.get('is_active', False):
                update_data = product.copy()
                update_data['is_active'] = True

                # Remove read-only fields
                update_data.pop('id', None)
                update_data.pop('created_at', None)
                update_data.pop('modified_at', None)

                response = requests.patch(f"{self.api_base}/products/{product_id}", headers=headers, json=update_data)

                if response.status_code == 200:
                    print(f"✅ Activated product {product_id}")
                    return True
                else:
                    print(f"❌ Failed to activate product: {response.status_code} - {response.text}")
                    return False
            else:
                print(f"✅ Product {product_id} is already active")
                return True

        except Exception as e:
            print(f"❌ Error activating product: {e}")
            return False

    def fix_product_ids(self):
        """Automatically fix product IDs in .env"""
        print("\n🔧 Fixing Product IDs")

        monthly_product, annual_product = self.find_correct_products()

        if monthly_product:
            self.update_env_variable('POLAR_MONTHLY_PRODUCT_ID', monthly_product['id'])
            print(f"✅ Set monthly product: {monthly_product['name']} ({monthly_product['id']})")

            # Activate if needed
            if not monthly_product.get('is_active', False):
                self.activate_product(monthly_product['id'])

        if annual_product:
            self.update_env_variable('POLAR_ANNUAL_PRODUCT_ID', annual_product['id'])
            print(f"✅ Set annual product: {annual_product['name']} ({annual_product['id']})")

            # Activate if needed
            if not annual_product.get('is_active', False):
                self.activate_product(annual_product['id'])

        if not monthly_product and not annual_product:
            print("❌ No suitable products found")
            print("   Please create products in Polar.sh sandbox dashboard:")
            print("   - 'Calendar Bot Monthly Plan $20/mo' (monthly recurring)")
            print("   - 'Calendar Bot Annual Plan $200/yr' (yearly recurring)")
            return False

        return True

    def test_payment_links(self):
        """Test if payment links work after fixes"""
        print("\n🧪 Testing Payment Links")

        monthly_id = os.getenv("POLAR_MONTHLY_PRODUCT_ID")
        annual_id = os.getenv("POLAR_ANNUAL_PRODUCT_ID")

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        success_count = 0

        # Test monthly
        if monthly_id and monthly_id != "prod_monthly_placeholder":
            try:
                payload = {
                    "product_id": monthly_id,
                    "success_url": "https://example.com/success"
                }
                response = requests.post(f"{self.api_base}/checkouts", headers=headers, json=payload)

                if response.status_code == 201:
                    checkout = response.json()
                    print(f"✅ Monthly link works: {checkout.get('url', 'No URL')}")
                    success_count += 1
                else:
                    print(f"❌ Monthly link failed: {response.status_code}")
            except Exception as e:
                print(f"❌ Monthly test error: {e}")

        # Test annual
        if annual_id and annual_id != "prod_annual_placeholder":
            try:
                payload = {
                    "product_id": annual_id,
                    "success_url": "https://example.com/success"
                }
                response = requests.post(f"{self.api_base}/checkouts", headers=headers, json=payload)

                if response.status_code == 201:
                    checkout = response.json()
                    print(f"✅ Annual link works: {checkout.get('url', 'No URL')}")
                    success_count += 1
                else:
                    print(f"❌ Annual link failed: {response.status_code}")
            except Exception as e:
                print(f"❌ Annual test error: {e}")

        return success_count

    def run_fixes(self):
        """Run all automated fixes"""
        print("Starting automated payment fixes...\n")

        # Backup .env file
        self.backup_env_file()

        # Check API access
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.get(f"{self.api_base}/products", headers=headers)
            if response.status_code != 200:
                print(f"❌ Cannot access Polar.sh API: {response.status_code}")
                print("   Please check your POLAR_ACCESS_TOKEN")
                return False
        except Exception as e:
            print(f"❌ API connection error: {e}")
            return False

        # Fix product IDs
        product_fix_success = self.fix_product_ids()

        if not product_fix_success:
            return False

        # Test payment links
        working_links = self.test_payment_links()

        print("\n" + "=" * 50)
        print("🔧 FIX RESULTS")
        print("=" * 50)

        if working_links > 0:
            print(f"✅ {working_links}/2 payment links working")
            print("\n🚀 Next steps:")
            print("1. Run: python test_payment_flow.py")
            print("2. Start bot: python start_bot.py")
            print("3. Send calendar image to test full flow")
            return True
        else:
            print("❌ No payment links working")
            print("\n🔍 Manual fixes needed:")
            print("1. Check Polar.sh sandbox dashboard")
            print("2. Ensure products are published/active")
            print("3. Verify product IDs are correct")
            return False

def main():
    """Main entry point"""
    fixer = PaymentFixer()
    success = fixer.run_fixes()

    if success:
        print("\n🎉 Payment integration fixed successfully!")
        print("   Your payment links should now work without 404 errors.")
    else:
        print("\n❌ Some fixes couldn't be applied automatically.")
        print("   Please check the error messages above for manual fixes.")

if __name__ == "__main__":
    main()
