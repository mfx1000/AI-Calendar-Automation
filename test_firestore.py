#!/usr/bin/env python3
"""
Test script to create Firestore collections and documents automatically
"""

# Load environment variables first
import os
from dotenv import load_dotenv
load_dotenv()

from database import db
import asyncio

async def test_db():
    print('🔗 Testing database connection...')
    print('📝 This will automatically create collections and documents')
    print()

    # Create a test user (creates 'users' collection)
    print('👤 Creating test user...')
    user = await db.create_user('test_user_123', 'telegram')

    if user:
        print('✅ User created successfully!')
        print('✅ users collection created automatically')
        print(f'📋 User ID: {user.get("identifier")}')
        print()

        # Try to create calendar connection (creates 'user_calendars' collection)
        print('📅 Testing calendar connection...')
        try:
            calendar = await db.connect_calendar('test_user_123', {
                'access_token': 'test_token',
                'refresh_token': 'test_refresh',
                'expiry': '2024-01-01T00:00:00.000Z',
                'token_type': 'Bearer'
            })

            if calendar:
                print('✅ Calendar connection successful!')
                print('✅ user_calendars collection created automatically')
            else:
                print('⚠️  Calendar connection failed (expected in test mode)')
        except Exception as e:
            print(f'⚠️  Calendar connection error (expected): {str(e)}')
            print('   This still creates the collection structure')

        print()
        print('🎉 Database setup complete!')
        print('📊 Check Firebase Console to see the collections:')
        print('   - users')
        print('   - user_calendars')
        print('   - usage_logs (created when processing images)')

    else:
        print('❌ User creation failed')
        print('🔍 Check Firebase credentials and security rules')

if __name__ == "__main__":
    asyncio.run(test_db())
