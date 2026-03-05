#!/usr/bin/env python3
"""
Simple development server for Image2Calendar landing page.
Serves static files from the static/ directory and handles the root route.
"""

import http.server
import socketserver
import os
import sys
from urllib.parse import urlparse, parse_qs
from pathlib import Path

class Image2CalendarHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        """Handle GET requests"""
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        # Route handling
        if path == "/" or path == "/index.html":
            self.serve_file("static/index.html", "text/html")
        elif path == "/privacy-policy":
            self.serve_file("privacy-policy.html", "text/html")
        elif path == "/terms-conditions":
            self.serve_file("terms-conditions.html", "text/html")
        elif path.startswith("/static/"):
            # Handle static files
            file_path = path[1:]  # Remove leading slash
            if os.path.exists(file_path):
                self.serve_static_file(file_path)
            else:
                self.send_error(404, "File not found")
        else:
            # Check if it's a static file in the root directory
            if os.path.exists(path[1:]):
                self.serve_static_file(path[1:])
            else:
                # Default to index.html for SPA-like behavior
                self.serve_file("static/index.html", "text/html")

    def serve_file(self, filepath, content_type):
        """Serve a file with the specified content type"""
        try:
            with open(filepath, 'rb') as f:
                self.send_response(200)
                self.send_header('Content-type', content_type)
                self.end_headers()
                self.wfile.write(f.read())
        except FileNotFoundError:
            self.send_error(404, "File not found")
        except Exception as e:
            self.send_error(500, f"Server error: {str(e)}")

    def serve_static_file(self, filepath):
        """Serve static files with appropriate content types"""
        try:
            # Determine content type based on file extension
            content_types = {
                '.html': 'text/html',
                '.css': 'text/css',
                '.js': 'application/javascript',
                '.json': 'application/json',
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.gif': 'image/gif',
                '.svg': 'image/svg+xml',
                '.ico': 'image/x-icon',
                '.woff': 'font/woff',
                '.woff2': 'font/woff2',
                '.ttf': 'font/ttf',
                '.eot': 'application/vnd.ms-fontobject'
            }

            _, ext = os.path.splitext(filepath.lower())
            content_type = content_types.get(ext, 'application/octet-stream')

            with open(filepath, 'rb') as f:
                self.send_response(200)
                self.send_header('Content-type', content_type)
                # Add cache control for static assets
                if ext in ['.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico']:
                    self.send_header('Cache-Control', 'max-age=31536000')  # 1 year
                self.end_headers()
                self.wfile.write(f.read())
        except FileNotFoundError:
            self.send_error(404, "File not found")
        except Exception as e:
            self.send_error(500, f"Server error: {str(e)}")

    def log_message(self, format, *args):
        """Override logging to show cleaner output"""
        sys.stderr.write("[%s] %s\n" %
                         (self.log_date_time_string(),
                          format % args))

def run_server(port=8000, bind_address='localhost'):
    """Run the development server"""
    print("🚀 Starting Image2Calendar Development Server")
    print(f"📁 Serving from: {os.getcwd()}")
    print(f"🌐 Server URL: http://{bind_address}:{port}")
    print("📄 Available routes:")
    print(f"   http://{bind_address}:{port}/ - Main landing page")
    print(f"   http://{bind_address}:{port}/privacy-policy - Privacy Policy")
    print(f"   http://{bind_address}:{port}/terms-conditions - Terms & Conditions")
    print("\nPress Ctrl+C to stop the server\n")

    # Change to the project directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    try:
        with socketserver.TCPServer((bind_address, port), Image2CalendarHandler) as httpd:
            print("✅ Server started successfully!")
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"❌ Port {port} is already in use. Try a different port:")
            print(f"   python dev_server.py --port {port + 1}")
        else:
            print(f"❌ Server error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

def main():
    """Main function to parse arguments and run server"""
    import argparse

    parser = argparse.ArgumentParser(description='Image2Calendar Development Server')
    parser.add_argument('--port', type=int, default=8000,
                       help='Port to run the server on (default: 8000)')
    parser.add_argument('--bind', default='localhost',
                       help='Address to bind to (default: localhost)')
    parser.add_argument('--public', action='store_true',
                       help='Bind to 0.0.0.0 to make server accessible from other devices')

    args = parser.parse_args()

    if args.public:
        args.bind = '0.0.0.0'

    run_server(args.port, args.bind)

if __name__ == "__main__":
    main()
