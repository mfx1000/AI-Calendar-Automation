#!/bin/bash

# SSL Certificate Setup Script for image2calendar.com
# This script sets up Let's Encrypt SSL certificates with Certbot

set -e

echo "🔐 Setting up SSL certificates for image2calendar.com"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   print_error "This script must be run as root"
   exit 1
fi

# Install Certbot if not installed
if ! command -v certbot &> /dev/null; then
    print_status "Installing Certbot..."

    # Update package list
    apt update

    # Install Certbot and Nginx plugin
    apt install -y certbot python3-certbot-nginx

    print_success "Certbot installed successfully"
else
    print_status "Certbot is already installed"
fi

# Create Nginx configuration directory if it doesn't exist
mkdir -p /etc/nginx/sites-available
mkdir -p /etc/nginx/sites-enabled

# Copy our Nginx configuration (you need to upload nginx.conf first)
if [ ! -f "/etc/nginx/sites-available/image2calendar.com" ]; then
    print_status "Setting up Nginx configuration..."

    # You need to upload the nginx.conf file to your server first
    # For now, we'll create a basic configuration
    cat > /etc/nginx/sites-available/image2calendar.com << 'EOF'
server {
    listen 80;
    server_name image2calendar.com www.image2calendar.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name image2calendar.com www.image2calendar.com;

    # SSL will be configured by Certbot
    # ssl_certificate /etc/letsencrypt/live/image2calendar.com/fullchain.pem;
    # ssl_certificate_key /etc/letsencrypt/live/image2calendar.com/privkey.pem;

    root /var/www/image2calendar.com/html;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}
EOF

    print_success "Basic Nginx configuration created"
else
    print_status "Nginx configuration already exists"
fi

# Create web root directory
mkdir -p /var/www/image2calendar.com/html

# Create a simple index.html for testing
cat > /var/www/image2calendar.com/html/index.html << 'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Image2Calendar - Coming Soon</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            text-align: center;
            padding: 50px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            min-height: 100vh;
            margin: 0;
        }
        .container {
            max-width: 600px;
            margin: 0 auto;
            background: rgba(255, 255, 255, 0.1);
            padding: 40px;
            border-radius: 10px;
            backdrop-filter: blur(10px);
        }
        h1 {
            font-size: 2.5em;
            margin-bottom: 20px;
        }
        p {
            font-size: 1.2em;
            line-height: 1.6;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Image2Calendar</h1>
        <p>Your AI-powered calendar assistant is coming soon!</p>
        <p>Convert calendar images to Google Calendar events automatically.</p>
    </div>
</body>
</html>
EOF

print_success "Created test website"

# Enable the site
if [ ! -L "/etc/nginx/sites-enabled/image2calendar.com" ]; then
    ln -s /etc/nginx/sites-available/image2calendar.com /etc/nginx/sites-enabled/
    print_success "Nginx site enabled"
fi

# Test Nginx configuration
print_status "Testing Nginx configuration..."
nginx -t

if [ $? -eq 0 ]; then
    print_success "Nginx configuration is valid"
else
    print_error "Nginx configuration has errors"
    exit 1
fi

# Reload Nginx
systemctl reload nginx
print_success "Nginx reloaded"

# Get SSL certificate
print_status "Obtaining SSL certificate from Let's Encrypt..."

# Note: This assumes your domain is already pointing to this server
# If not, this will fail and you need to update DNS first

certbot --nginx \
    --domain image2calendar.com \
    --domain www.image2calendar.com \
    --email your-email@example.com \
    --agree-tos \
    --non-interactive \
    --redirect

if [ $? -eq 0 ]; then
    print_success "SSL certificate obtained successfully!"
    print_success "HTTPS is now configured with automatic redirects"
else
    print_error "Failed to obtain SSL certificate"
    print_warning "Make sure your domain DNS is pointing to this server"
    print_warning "You can run this command manually later:"
    echo "sudo certbot --nginx --domain image2calendar.com --domain www.image2calendar.com"
    exit 1
fi

# Set up automatic renewal
print_status "Setting up automatic certificate renewal..."

# Create renewal cron job
cat > /etc/cron.d/certbot-renewal << 'EOF'
# Renew Let's Encrypt certificates every Monday at 3 AM
0 3 * * 1 root certbot renew --quiet --post-hook "systemctl reload nginx"
EOF

# Make sure cron service is running
systemctl enable cron
systemctl start cron

print_success "Automatic renewal configured"

# Final status
print_success "🎉 SSL setup completed successfully!"
echo ""
echo "📋 What was configured:"
echo "   ✅ Let's Encrypt SSL certificate for image2calendar.com"
echo "   ✅ Automatic HTTPS redirects"
echo "   ✅ Nginx configuration with SSL"
echo "   ✅ Automatic certificate renewal"
echo ""
echo "🌐 Your site is now available at:"
echo "   • http://image2calendar.com (redirects to HTTPS)"
echo "   • https://image2calendar.com (secure)"
echo "   • https://www.image2calendar.com (secure)"
echo ""
echo "🔧 Next steps:"
echo "   1. Upload your actual nginx.conf file with reverse proxy rules"
echo "   2. Replace the test index.html with your real website"
echo "   3. Update webhook URLs in Polar.sh and Telegram"
echo "   4. Test all endpoints with the provided test script"

# Display certificate info
echo ""
echo "📜 Certificate Information:"
certbot certificates
