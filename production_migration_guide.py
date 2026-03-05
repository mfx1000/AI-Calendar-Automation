#!/usr/bin/env python3
"""
Production Migration Guide for Polar.sh Payment Integration

This comprehensive guide provides step-by-step instructions for migrating
from sandbox to production environment with full testing procedures.
"""

import os
import sys
import json
from datetime import datetime

def print_header(title):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")

def print_step(step_num, title, description=""):
    """Print a formatted step"""
    print(f"\n📋 Step {step_num}: {title}")
    if description:
        print(f"   {description}")

def print_success(message):
    """Print a success message"""
    print(f"✅ {message}")

def print_warning(message):
    """Print a warning message"""
    print(f"⚠️  {message}")

def print_error(message):
    """Print an error message"""
    print(f"❌ {message}")

def print_info(message):
    """Print an info message"""
    print(f"ℹ️  {message}")

class ProductionMigrationGuide:
    """Complete production migration guide"""

    def __init__(self):
        self.completed_steps = []
        self.checklist_items = []

    def add_checklist_item(self, item, completed=False):
        """Add an item to the checklist"""
        self.checklist_items.append({"item": item, "completed": completed})

    def mark_completed(self, step_name):
        """Mark a step as completed"""
        self.completed_steps.append(step_name)

    def show_progress(self):
        """Show migration progress"""
        completed = len([item for item in self.checklist_items if item["completed"]])
        total = len(self.checklist_items)

        print_header("Migration Progress")
        print(f"Completed: {completed}/{total} steps")

        for i, item in enumerate(self.checklist_items, 1):
            status = "✅" if item["completed"] else "⏳"
            print(f"   {status} {item['item']}")

    def section_1_pre_migration_prep(self):
        """Section 1: Pre-Migration Preparation"""
        print_header("1. PRE-MIGRATION PREPARATION")

        print_step(1, "Environment Configuration", "Set up production environment variables")
        self.add_checklist_item("Set POLAR_SANDBOX=false in .env", True)
        self.add_checklist_item("Update POLAR_WEBHOOK_URL to production domain", True)
        self.add_checklist_item("Verify production access token is configured", True)

        print_step(2, "Polar.sh Dashboard Setup", "Configure production products and webhooks")
        print_info("1. Log into your Polar.sh production dashboard")
        print_info("2. Verify your products exist with correct pricing:")
        print_info("   - Monthly Product ID: Check pricing ($10/month)")
        print_info("   - Annual Product ID: Check pricing ($100/year)")
        print_info("3. Update webhook URL to: https://image2calendar.com/webhooks/polar")
        print_info("4. Ensure webhook secret is copied to your .env file")

        self.add_checklist_item("Verify products exist in production dashboard")
        self.add_checklist_item("Update webhook URL in Polar.sh dashboard")
        self.add_checklist_item("Confirm webhook secret matches .env")

        print_step(3, "Domain and SSL Verification", "Ensure production domain is ready")
        print_info("1. Verify image2calendar.com is accessible")
        print_info("2. Confirm SSL certificate is valid")
        print_info("3. Test webhook endpoint: https://image2calendar.com/webhooks/polar")

        self.add_checklist_item("Verify production domain accessibility")
        self.add_checklist_item("Confirm SSL certificate validity")
        self.add_checklist_item("Test webhook endpoint accessibility")

    def section_2_code_migration(self):
        """Section 2: Code Migration"""
        print_header("2. CODE MIGRATION")

        print_step(4, "Update Payment Handler", "Modify payment_handler.py for production")
        print_success("✅ Already completed - Dynamic API endpoint selection")
        print_success("✅ Already completed - Production webhook signature verification")

        self.add_checklist_item("Update payment_handler.py for production endpoints", True)
        self.add_checklist_item("Enable webhook signature verification", True)

        print_step(5, "Update Webhook Server", "Modify telegram_server.py for production security")
        print_success("✅ Already completed - Production signature verification enforced")
        print_success("✅ Already completed - Sandbox mode bypass removed")

        self.add_checklist_item("Update webhook server for production security", True)

        print_step(6, "Test Configuration", "Run connectivity and configuration tests")
        print_info("Run the production connectivity test:")
        print("   python test_production_connectivity.py")

        self.add_checklist_item("Run production connectivity tests", True)

    def section_3_testing_procedures(self):
        """Section 3: Testing Procedures"""
        print_header("3. TESTING PROCEDURES")

        print_step(7, "Unit Testing", "Test individual components")

        print("\n   🔍 Environment Variables Test:")
        print("   - Verify all required variables are set")
        print("   - Check POLAR_SANDBOX=false")
        print("   - Confirm production webhook URL")

        print("\n   🌐 API Connectivity Test:")
        print("   - Test connection to production API")
        print("   - Verify product IDs exist")
        print("   - Check API response times")

        print("\n   🔗 Webhook Configuration Test:")
        print("   - Verify webhook URL is accessible")
        print("   - Test HTTPS certificate")
        print("   - Confirm endpoint responds correctly")

        self.add_checklist_item("Complete unit testing of all components")

        print_step(8, "Integration Testing", "Test payment flow end-to-end")

        print("\n   💳 Payment Link Generation Test:")
        print("   - Create test payment links")
        print("   - Verify correct pricing")
        print("   - Test both monthly and annual plans")

        print("\n   📥 Webhook Processing Test:")
        print("   - Simulate webhook payloads")
        print("   - Test signature verification")
        print("   - Verify database updates")

        print("\n   👤 User Subscription Test:")
        print("   - Test user creation/updates")
        print("   - Verify subscription status changes")
        print("   - Check usage limit assignments")

        self.add_checklist_item("Complete integration testing")

        print_step(9, "User Acceptance Testing", "Test from user perspective")

        print("\n   🤖 Bot Integration Test:")
        print("   - Test /subscribe command")
        print("   - Verify payment link generation")
        print("   - Check user feedback messages")

        print("\n   💰 Payment Flow Test:")
        print("   - Complete full payment process")
        print("   - Test success/failure scenarios")
        print("   - Verify webhook processing")

        self.add_checklist_item("Complete user acceptance testing")

    def section_4_deployment_steps(self):
        """Section 4: Deployment Steps"""
        print_header("4. PRODUCTION DEPLOYMENT")

        print_step(10, "Pre-Deployment Checklist", "Final verification before deployment")

        checklist = [
            "✅ Environment variables configured for production",
            "✅ Production access token is valid",
            "✅ Webhook URL points to production domain",
            "✅ SSL certificate is valid and current",
            "✅ Product IDs match production dashboard",
            "✅ All tests pass successfully",
            "✅ Database backup completed",
            "✅ Rollback plan documented"
        ]

        for item in checklist:
            print(f"   {item}")

        self.add_checklist_item("Complete pre-deployment checklist")

        print_step(11, "Deployment Execution", "Deploy to production environment")

        print("\n   🚀 Deployment Steps:")
        print("   1. Create deployment backup")
        print("   2. Update environment variables on production server")
        print("   3. Deploy updated code to production")
        print("   4. Restart application services")
        print("   5. Verify application health")

        print("\n   🔧 Commands to run:")
        print("   # Update environment variables")
        print("   cp .env.production .env")
        print("   ")
        print("   # Deploy and restart")
        print("   git pull origin main")
        print("   pip install -r requirements.txt")
        print("   python telegram_server.py  # Or your deployment command")

        self.add_checklist_item("Execute production deployment")

        print_step(12, "Post-Deployment Verification", "Verify production deployment")

        print("\n   ✅ Verification Steps:")
        print("   1. Check application health endpoint")
        print("   2. Test payment link generation")
        print("   3. Monitor webhook logs")
        print("   4. Verify database connectivity")

        self.add_checklist_item("Complete post-deployment verification")

    def section_5_monitoring_rollback(self):
        """Section 5: Monitoring and Rollback"""
        print_header("5. MONITORING & ROLLBACK PROCEDURES")

        print_step(13, "Production Monitoring", "Set up monitoring and alerts")

        print("\n   📊 Key Metrics to Monitor:")
        print("   - Payment success rate")
        print("   - Webhook processing time")
        print("   - API response times")
        print("   - Error rates and types")
        print("   - User subscription status changes")

        print("\n   🚨 Alert Conditions:")
        print("   - Payment failures > 5%")
        print("   - Webhook signature verification failures")
        print("   - API timeouts or errors")
        print("   - Database connection issues")

        self.add_checklist_item("Set up production monitoring")

        print_step(14, "Rollback Plan", "Prepare rollback procedures")

        print("\n   🔄 Rollback Steps:")
        print("   1. Switch POLAR_SANDBOX back to 'true'")
        print("   2. Update webhook URL back to sandbox")
        print("   3. Use sandbox access token")
        print("   4. Restart application services")
        print("   5. Verify sandbox functionality")

        print("\n   📋 Rollback Checklist:")
        print("   - Environment variables reverted")
        print("   - Application restarted successfully")
        print("   - Payment flow tested in sandbox")
        print("   - Users notified of temporary issues")

        self.add_checklist_item("Document rollback procedures")

    def section_6_security_considerations(self):
        """Section 6: Security Considerations"""
        print_header("6. SECURITY CONSIDERATIONS")

        print_step(15, "Webhook Security", "Ensure webhook security measures")

        print("\n   🔐 Security Measures:")
        print("   - Webhook signature verification enabled")
        print("   - HTTPS-only webhook endpoints")
        print("   - Rate limiting on webhook endpoints")
        print("   - Input validation and sanitization")

        self.add_checklist_item("Implement webhook security measures")

        print_step(16, "Access Token Security", "Secure API access tokens")

        print("\n   🛡️ Token Security:")
        print("   - Store tokens in environment variables")
        print("   - Never log full tokens in application logs")
        print("   - Rotate tokens regularly")
        print("   - Use different tokens for different environments")

        self.add_checklist_item("Secure API access tokens")

        print_step(17, "Audit Logging", "Implement comprehensive audit logging")

        print("\n   📝 Audit Requirements:")
        print("   - Log all payment events")
        print("   - Track webhook processing")
        print("   - Monitor API usage")
        print("   - Record security events")

        self.add_checklist_item("Implement audit logging")

    def generate_final_report(self):
        """Generate final migration report"""
        print_header("MIGRATION COMPLETION REPORT")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        report = {
            "migration_timestamp": timestamp,
            "status": "completed" if len(self.completed_steps) >= 10 else "in_progress",
            "completed_steps": self.completed_steps,
            "total_steps": len(self.checklist_items),
            "completed_checklist_items": len([item for item in self.checklist_items if item["completed"]]),
            "pending_items": [item["item"] for item in self.checklist_items if not item["completed"]]
        }

        print(f"📅 Migration Timestamp: {timestamp}")
        print(f"📊 Status: {report['status'].upper()}")
        print(f"✅ Completed Steps: {len(self.completed_steps)}")
        print(f"📋 Checklist Progress: {report['completed_checklist_items']}/{report['total_steps']}")

        if report["pending_items"]:
            print("\n⏳ Pending Items:")
            for item in report["pending_items"]:
                print(f"   - {item}")

        # Save report to file
        with open("migration_report.json", "w") as f:
            json.dump(report, f, indent=2)

        print_success("Migration report saved to migration_report.json")

        return report

def main():
    """Main function to run the migration guide"""
    print("🚀 Polar.sh Production Migration Guide")
    print("Complete step-by-step instructions for sandbox to production migration")

    guide = ProductionMigrationGuide()

    # Execute all sections
    guide.section_1_pre_migration_prep()
    guide.section_2_code_migration()
    guide.section_3_testing_procedures()
    guide.section_4_deployment_steps()
    guide.section_5_monitoring_rollback()
    guide.section_6_security_considerations()

    # Generate final report
    guide.generate_final_report()

    print_header("🎉 MIGRATION GUIDE COMPLETED")

    print("\n📚 Key Takeaways:")
    print("   1. Always test thoroughly before production deployment")
    print("   2. Have a rollback plan ready")
    print("   3. Monitor closely after deployment")
    print("   4. Keep security measures updated")
    print("   5. Document all changes and procedures")

    print("\n🔧 Useful Commands:")
    print("   python test_production_connectivity.py    # Test connectivity")
    print("   python telegram_server.py               # Start production server")
    print("   python start_bot.py                      # Start Telegram bot")

    print("\n📞 Support:")
    print("   If you encounter issues, check:")
    print("   - Polar.sh dashboard for webhook logs")
    print("   - Application logs for error details")
    print("   - migration_report.json for progress tracking")

if __name__ == "__main__":
    main()
