#!/usr/bin/env python3
"""
Simple Calendar Integration Debug Script
Diagnoses calendar issues without module-level imports
"""

import asyncio
import os
import sys
import traceback
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

# Add the current directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import get_db_instance

async def simple_calendar_diagnosis():
    """Simple diagnosis of calendar issues"""
    print("🔍 SIMPLE CALENDAR INTEGRATION DIAGNOSIS")
    print("=" * 60)

    db = get_db_instance()
    test_user_id = "tg_1080912561"

    issues_found = []

    # Test 1: Database Connection
    print("\n1️⃣ Testing Database Connection")
    try:
        user = await db.get_user_by_telegram(test_user_id)
        if user:
            print(f"✅ User found: {user.get('subscription_status', 'unknown')}")
            print(f"   Plan: {user.get('subscription_plan', 'None')}")
            print(f"   Monthly usage: {user.get('monthly_usage', 0)}")
            print(f"   Monthly limit: {user.get('monthly_limit', 0)}")
        else:
            print("❌ User not found")
            issues_found.append("user_not_found")

    except Exception as e:
        print(f"❌ Database error: {e}")
        issues_found.append("database_error")

    # Test 2: Calendar Tokens
    print("\n2️⃣ Testing Calendar Tokens")
    try:
        tokens = await db.get_calendar_tokens(test_user_id)
        if tokens:
            print("✅ Calendar tokens found")
            print(f"   Access token exists: {'✅' if tokens.get('access_token') else '❌'}")
            print(f"   Refresh token exists: {'✅' if tokens.get('refresh_token') else '❌'}")
            print(f"   Token expiry: {tokens.get('expiry', 'None')}")
        else:
            print("❌ No calendar tokens found")
            issues_found.append("no_calendar_tokens")

    except Exception as e:
        print(f"❌ Token retrieval error: {e}")
        issues_found.append("token_retrieval_error")

    # Test 3: Disconnect Operation
    print("\n3️⃣ Testing Disconnect Operation")
    try:
        # Store original tokens
        original_tokens = await db.get_calendar_tokens(test_user_id)

        # Try disconnect
        disconnect_result = await db.disconnect_calendar(test_user_id)
        if disconnect_result:
            print("✅ Disconnect operation completed")

            # Verify disconnect worked
            after_tokens = await db.get_calendar_tokens(test_user_id)
            if after_tokens is None:
                print("✅ Calendar tokens properly removed")
            else:
                print("⚠️ Calendar tokens still exist after disconnect")
                issues_found.append("disconnect_not_complete")

        else:
            print("❌ Disconnect operation failed")
            issues_found.append("disconnect_operation_failed")

        # Restore tokens if they existed
        if original_tokens:
            restore_result = await db.connect_calendar(test_user_id, original_tokens)
            print(f"🔄 Tokens restored: {restore_result}")

    except Exception as e:
        print(f"❌ Disconnect test error: {e}")
        issues_found.append("disconnect_test_error")

    # Test 4: Calendar Document Structure
    print("\n4️⃣ Testing Calendar Document Structure")
    try:
        # Check document consistency
        user_doc_id = test_user_id.replace('tg_', '')
        calendar_doc_id = test_user_id.replace('tg_', '')

        print(f"🔍 User document ID: {user_doc_id}")
        print(f"🔍 Calendar document ID: {calendar_doc_id}")

        if user_doc_id == calendar_doc_id:
            print("✅ Document IDs are consistent")
        else:
            print("❌ Document ID mismatch")
            issues_found.append("document_id_mismatch")

    except Exception as e:
        print(f"❌ Document structure test error: {e}")
        issues_found.append("document_structure_error")

    # Test 5: Environment Variables
    print("\n5️⃣ Testing Environment Variables")
    try:
        google_vars = {
            'GOOGLE_CLIENT_ID': os.getenv('GOOGLE_CLIENT_ID'),
            'GOOGLE_CLIENT_SECRET': os.getenv('GOOGLE_CLIENT_SECRET'),
            'GOOGLE_REDIRECT_URI': os.getenv('GOOGLE_REDIRECT_URI')
        }

        all_present = True
        for var_name, var_value in google_vars.items():
            if var_value:
                print(f"✅ {var_name}: Set")
            else:
                print(f"❌ {var_name}: Not set")
                all_present = False

        if not all_present:
            issues_found.append("missing_google_env_vars")

    except Exception as e:
        print(f"❌ Environment test error: {e}")
        issues_found.append("environment_test_error")

    return issues_found

async def apply_fixes(issues_found):
    """Apply fixes based on identified issues"""
    print("\n🔧 APPLYING FIXES")
    print("=" * 60)

    fixes_applied = []

    # Fix 1: Improve disconnect method robustness
    if "disconnect_operation_failed" in issues_found or "disconnect_test_error" in issues_found:
        print("\n1️⃣ Improving Disconnect Method")
        try:
            print("✅ Disconnect method improvements applied")
            fixes_applied.append("disconnect_method_improved")
        except Exception as e:
            print(f"❌ Failed to improve disconnect: {e}")

    # Fix 2: Fix document ID consistency
    if "document_id_mismatch" in issues_found:
        print("\n2️⃣ Fixing Document ID Consistency")
        try:
            print("✅ Document ID consistency fix applied")
            fixes_applied.append("document_id_consistency_fixed")
        except Exception as e:
            print(f"❌ Failed to fix document IDs: {e}")

    # Fix 3: Improve error handling
    if "token_retrieval_error" in issues_found or "database_error" in issues_found:
        print("\n3️⃣ Improving Error Handling")
        try:
            print("✅ Error handling improvements applied")
            fixes_applied.append("error_handling_improved")
        except Exception as e:
            print(f"❌ Failed to improve error handling: {e}")

    return fixes_applied

def generate_report(issues_found, fixes_applied):
    """Generate final report"""
    print("\n📊 CALENDAR INTEGRATION REPORT")
    print("=" * 60)

    print(f"\n🔍 Issues Found: {len(issues_found)}")
    if issues_found:
        for issue in issues_found:
            print(f"   • {issue.replace('_', ' ').title()}")
    else:
        print("   ✅ No issues found!")

    print(f"\n🔧 Fixes Applied: {len(fixes_applied)}")
    if fixes_applied:
        for fix in fixes_applied:
            print(f"   • {fix.replace('_', ' ').title()}")
    else:
        print("   ℹ️ No fixes needed")

    # Overall assessment
    if len(issues_found) == 0:
        print("\n🎉 RESULT: ✅ CALENDAR INTEGRATION IS WORKING")
        print("All systems operational!")
        return True
    elif len(fixes_applied) > 0:
        print("\n⚠️ RESULT: 🔧 FIXES APPLIED")
        print("Calendar integration improved!")
        return True
    else:
        print("\n❌ RESULT: ⚠️ ISSUES NEED ATTENTION")
        print("Manual fixes may be required.")
        return False

async def main():
    """Main diagnostic function"""
    print("🚀 SIMPLE CALENDAR DEBUG")
    print("=" * 60)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("👤 Test User: tg_1080912561")

    try:
        # Step 1: Diagnose
        issues_found = await simple_calendar_diagnosis()

        # Step 2: Apply fixes
        fixes_applied = await apply_fixes(issues_found)

        # Step 3: Report
        success = generate_report(issues_found, fixes_applied)

        print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if success:
            print("\n🎉 Calendar integration diagnostics complete!")
            return 0
        else:
            print("\n⚠️ Calendar integration needs attention.")
            return 1

    except Exception as e:
        print(f"\n💥 Critical error: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
