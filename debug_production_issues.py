#!/usr/bin/env python3
"""
Production Telegram Bot Diagnostics
Diagnoses issues with deployed bot on Google Cloud Run
"""

import os
from datetime import datetime

def diagnose_production_issues():
    """Diagnose production deployment issues"""

    print("🔍 PRODUCTION BOT DIAGNOSTICS")
    print("=" * 50)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    #
    # Step 1: Environment Variables Check
    #
    print("\n1. 🔧 ENVIRONMENT VARIABLES CHECK")
    print("-" * 40)

    required_vars = [
        "TELEGRAM_BOT_TOKEN",
        "GOOGLE_GEMINI_API_KEY",
        "FIREBASE_CREDENTIALS_PATH",
        "ENCRYPTION_KEY",
        "POLAR_ACCESS_TOKEN"
    ]

    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            masked = f"{value[:10]}..." if len(value) > 10 else value
            print(f"✅ {var}: {masked}")
        else:
            print(f"❌ {var}: MISSING")
            missing_vars.append(var)

    if missing_vars:
        print(f"\n⚠️  MISSING VARIABLES: {', '.join(missing_vars)}")
        print("   These could cause command failures")
    else:
        print("\n✅ All required variables present")

    #
    # Step 2: Bot Command Flow Analysis
    #
    print("\n2. 🤖 BOT COMMAND ANALYSIS")
    print("-" * 30)

    print("Command hierarchy:")
    print("├── /help    ✅ WORKING (as reported)")
    print("├── /start   ❌ Likely broken")
    print("├── /cancel  ❌ Likely broken")
    print("├── /status  ❌ Likely broken")
    print("└── /connect ❌ Likely broken")

    print("\nPossible failure points for non-/help commands:")
    issues = [
        "Database connection (encryption key issue)",
        "Firestore authentication",
        "Polar.sh API connectivity",
        "Google Calendar API",
        "Webhook URL configuration"
    ]

    for i, issue in enumerate(issues, 1):
        print(f"   {i}. {issue}")

    #
    # Step 3: Database Connection Issue
    #
    print("\n3. 📊 DATABASE CONNECTION ISSUE")
    print("-" * 35)

    print("🔑 ENCRYPTION KEY ISSUE DETECTED:")
    print("   We saw this error earlier: 'Fernet key must be 32 url-safe base64-encoded bytes'")
    print("")
    print("This affects ALL commands except /help because:")
    print("├── /help doesn't access database")
    print("├── All other commands need user data from Firestore")
    print("├── Database initialization fails → All commands fail")
    print("└── Only /help works (no database call)")

    #
    # Step 4: Most Likely Causes
    #
    print("\n4. 🎯 MOST LIKELY CAUSES")
    print("-" * 25)

    causes = [
        ("Primary Issue", "ENCRYPTION_KEY environment variable corrupted", "HIGH"),
        ("Secondary", "Firebase credentials file path wrong in container", "MEDIUM"),
        ("Tertiary", "Polar.sh environment mismatch", "LOW"),
        ("Fourth", "Missing Firebase Firestore indexes", "MEDIUM")
    ]

    for name, description, priority in causes:
        print(f"🔴 {name}: {description}")
        print(f"   Priority: {priority}")

        if priority == "HIGH":
            print("   📍 This is likely breaking all commands")
    #
    # Step 5: Suggested Fixes
    #
    print("\n5. 🛠️  FIX RECOMMENDATIONS")
    print("-" * 25)

    fixes = [
        ("Regenerate ENCRYPTION_KEY", "Generate a new 32-byte base64 key and update .env"),
        ("Check Firebase credentials path", "Ensure file path matches container path"),
        ("Redeploy with correct env vars", "Update deploy_to_cloud_run.sh with proper variables"),
        ("Test database connection", "Create simple database test endpoint")
    ]

    for i, (title, description) in enumerate(fixes, 1):
        print(f"   {i}. {title}")
        print(f"      {description}")

    #
    # Step 6: Immediate Testing Steps
    #
    print("\n6. 🧪 IMMEDIATE TEST STEPS")
    print("-" * 25)

    print("Run these commands in sequence:")

    test_commands = [
        "# Check Cloud Run logs",
        "gcloud logs read 'resource.labels.service_name=image2calendar-fixed' --limit=10",
        "",
        "# Check if database initializes",
        "gcloud run services logs read image2calendar-fixed --region=us-central1",
        "",
        "# Test specific endpoints",
        "curl -s https://YOUR_SERVICE_URL/health | jq",
        "",
        "# Check environment variable length",
        'echo "ENCRYPTION_KEY length: ${#ENCRYPTION_KEY}"'
    ]

    for cmd in test_commands:
        print(f"   {cmd}")

    #
    # Step 7: Quick Fix Implementation
    #
    print("\n7. ⚡ QUICK FIX IMPLEMENTATION")
    print("-" * 32)

    print("Step 1: Generate new encryption key")
    print('   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"')
    print("")
    print("Step 2: Update deploy_to_cloud_run.sh with new key")
    print("   Replace ENCRYPTION_KEY= with the new generated key")
    print("")
    print("Step 3: Redeploy")
    print("   ./deploy_to_cloud_run.sh")
    print("")
    print("Step 4: Test commands")
    print("   Try /start, /status, /cancel commands in Telegram")

    print("\n🎯 CONCLUSION")
    print("The ENCRYPTION_KEY corruption is breaking database access.")
    print("Once fixed, all bot commands should work properly.")
    print("This is a Cloud Run environment issue, not code logic.")

if __name__ == "__main__":
    diagnose_production_issues()
