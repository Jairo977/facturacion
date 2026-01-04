#!/bin/bash

# Production Deployment Script for Facturas Django App
# Run this script on your production server

set -e

echo "🚀 Starting production deployment..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found! Please copy .env.example to .env and configure your settings."
    exit 1
fi

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | xargs)
fi

# Install system dependencies (Ubuntu/Debian)
echo "📦 Installing system dependencies..."
sudo apt update
sudo apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx

# Create Python virtual environment
echo "🐍 Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

# Run database migrations
echo "🗄️ Running database migrations..."
python manage.py migrate

# Collect static files
echo "📁 Collecting static files..."
python manage.py collectstatic --noinput

# Create media directory
mkdir -p media

# Set proper permissions
echo "🔒 Setting proper permissions..."
sudo chown -R www-data:www-data .
sudo chmod -R 755 staticfiles media

# Create systemd service for Gunicorn
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/facturas.service > /dev/null <<EOF
[Unit]
Description=Facturas Django App
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=$(pwd)
Environment="PATH=$(pwd)/venv/bin"
EnvironmentFile=$(pwd)/.env
ExecStart=$(pwd)/venv/bin/gunicorn --workers 3 --bind unix:$(pwd)/facturas.sock facturas.wsgi:application
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and start service
sudo systemctl daemon-reload
sudo systemctl start facturas
sudo systemctl enable facturas

# Configure Nginx
echo "🌐 Configuring Nginx..."
sudo tee /etc/nginx/sites-available/facturas > /dev/null <<EOF
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    location = /favicon.ico { access_log off; log_not_found off; }

    location /static/ {
        alias $(pwd)/staticfiles/;
    }

    location /media/ {
        alias $(pwd)/media/;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:$(pwd)/facturas.sock;
    }
}
EOF

# Enable site and restart Nginx
sudo ln -sf /etc/nginx/sites-available/facturas /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx

# Configure firewall (optional)
echo "🔥 Configuring firewall..."
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

echo "✅ Deployment completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Update /etc/nginx/sites-available/facturas with your actual domain"
echo "2. Obtain SSL certificate: sudo certbot --nginx -d yourdomain.com"
echo "3. Test your application at http://yourdomain.com"
echo ""
echo "🔍 Useful commands:"
echo "sudo systemctl status facturas    # Check Django app status"
echo "sudo systemctl status nginx       # Check Nginx status"
echo "sudo journalctl -u facturas       # View Django app logs"