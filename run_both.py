#!/usr/bin/env python3
"""
Production runner script for Image2Calendar
Runs both FastAPI server and Telegram bot in production
"""

import asyncio
import os
import subprocess
import sys
import threading
import time
import signal
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ProductionRunner:
    """Production runner for both services"""

    def __init__(self):
        self.server_process = None
        self.bot_process = None
        self.running = True

    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        print(f"🛑 Received signal {signum}, shutting down...")
        self.running = False
        self.cleanup()

    def cleanup(self):
        """Clean up running processes"""
        if self.server_process and self.server_process.poll() is None:
            print("Stopping FastAPI server...")
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.server_process.kill()

        if self.bot_process and self.bot_process.poll() is None:
            print("Stopping Telegram bot...")
            self.bot_process.terminate()
            try:
                self.bot_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.bot_process.kill()

    def run_fastapi_server(self):
        """Run the FastAPI server using uvicorn"""
        print("🚀 Starting FastAPI server...")

        cmd = [
            sys.executable, "-m", "uvicorn",
            "telegram_server:app",
            "--host", "0.0.0.0",
            "--port", "8000",
            "--workers", "1",
            "--log-level", "info"
        ]

        self.server_process = subprocess.Popen(cmd)
        return self.server_process.wait()

    def run_telegram_bot(self):
        """Run the Telegram bot"""
        print("🤖 Starting Telegram bot...")

        cmd = [sys.executable, "telegram_main.py"]
        self.bot_process = subprocess.Popen(cmd)
        return self.bot_process.wait()

    def run_server_thread(self):
        """Run FastAPI server in a separate thread"""
        try:
            self.run_fastapi_server()
        except Exception as e:
            print(f"❌ FastAPI server error: {e}")
            self.running = False

    def run_bot_thread(self):
        """Run Telegram bot in main thread"""
        try:
            self.run_telegram_bot()
        except Exception as e:
            print(f"❌ Telegram bot error: {e}")
            self.running = False

    def run(self):
        """Main run method"""
        print("🎯 Starting Image2Calendar Production Services...")
        print(f"   Environment: {os.getenv('ENVIRONMENT', 'development')}")
        print(f"   Port: {os.getenv('PORT', '8000')}")

        # Setup signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        try:
            # Start FastAPI server in background thread
            server_thread = threading.Thread(target=self.run_server_thread, daemon=True)
            server_thread.start()

            # Give server time to start
            time.sleep(5)

            # Check if server started successfully
            if self.server_process and self.server_process.poll() is None:
                print("✅ FastAPI server started successfully")
            else:
                print("❌ FastAPI server failed to start")
                return

            # Run Telegram bot in main thread
            self.run_bot_thread()

        except KeyboardInterrupt:
            print("👋 Received keyboard interrupt")
        except Exception as e:
            print(f"❌ Fatal error: {e}")
        finally:
            self.cleanup()
            print("👋 Production services stopped")

def main():
    """Entry point"""
    runner = ProductionRunner()
    runner.run()

if __name__ == "__main__":
    main()
