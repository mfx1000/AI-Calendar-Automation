#!/bin/bash

# Firewall Setup Script for image2calendar.com
# This script configures UFW (Uncomplicated Firewall) for secure server access

set -e

echo "🔥 Setting up firewall for image2calendar.com"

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

# Install UFW if not installed
if ! command -v ufw &> /dev/null; then
    print_status "Installing UFW firewall..."

    apt update
    apt install -y ufw

    print_success "UFW installed successfully"
else
    print_status "UFW is already installed"
fi

# Reset UFW to default state
print_status "Resetting UFW to default state..."
ufw --force reset

# Set default policies
print_status "Setting default firewall policies..."
ufw default deny incoming
ufw default allow outgoing

# Allow SSH (for server management)
print_status "Allowing SSH access..."
ufw allow ssh
ufw allow 22/tcp

# Allow HTTP and HTTPS
print_status "Allowing HTTP and HTTPS traffic..."
ufw allow 80/tcp
ufw allow 443/tcp

# Allow Nginx full if running
if systemctl is-active --quiet nginx; then
    print_status "Allowing Nginx full..."
    ufw allow 'Nginx Full'
fi

# Enable UFW
print_status "Enabling UFW firewall..."
echo "y" | ufw --force enable

# Show status
print_status "Current firewall status:"
ufw status verbose

print_success "Firewall configuration completed!"

# Security recommendations
echo ""
echo "🔒 Firewall Security Summary:"
echo "   ✅ Default: Deny all incoming, Allow all outgoing"
echo "   ✅ SSH: Port 22 allowed for server management"
echo "   ✅ Web: Ports 80 (HTTP) and 443 (HTTPS) allowed"
echo "   ✅ UFW: Enabled and active"
echo ""
echo "⚠️  Security Recommendations:"
echo "   • Regularly update your server: 'sudo apt update && sudo apt upgrade'"
echo "   • Monitor firewall logs: 'sudo ufw status'"
echo "   • Consider using SSH key authentication instead of passwords"
echo "   • Keep only necessary ports open"
echo "   • Use fail2ban for additional SSH protection"
echo ""
echo "🚫 If you get locked out:"
echo "   • Access your server console through your hosting provider"
echo "   • Or use recovery mode if available"
echo ""
echo "📊 Current firewall rules:"
ufw status numbered

print_success "🎉 Firewall setup completed successfully!"
