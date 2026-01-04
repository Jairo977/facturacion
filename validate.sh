#!/bin/bash

# Pre-deployment validation script
# Run this before deploying to production

echo "🔍 Validating production configuration..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found! Please copy .env.example to .env and configure your settings."
    exit 1
fi

# Load environment variables (skip comments and handle special characters)
if [ -f .env ]; then
    while IFS='=' read -r key value; do
        # Skip comments and empty lines
        [[ $key =~ ^[[:space:]]*# ]] && continue
        [[ -z $key ]] && continue
        # Remove quotes from value if present
        value=$(echo "$value" | sed 's/^"\(.*\)"$/\1/' | sed "s/^'\(.*\)'$/\1/")
        export "$key=$value"
    done < .env
fi

# Check required environment variables
REQUIRED_VARS=("SECRET_KEY" "ALLOWED_HOSTS" "DATABASE_URL" "EMAIL_HOST_PASSWORD")
MISSING_VARS=()

for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        MISSING_VARS+=("$var")
    fi
done

if [ ${#MISSING_VARS[@]} -ne 0 ]; then
    echo "❌ Missing required environment variables:"
    printf '  - %s\n' "${MISSING_VARS[@]}"
    exit 1
fi

# Check if Python virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Python virtual environment not found. Run: python -m venv venv"
    exit 1
fi

# Activate virtual environment (cross-platform)
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    # Windows
    source venv/Scripts/activate
else
    # Linux/Mac
    source venv/bin/activate
fi

# Check if dependencies are installed
echo "📦 Checking Python dependencies..."
pip list | grep -q "Django" || { echo "❌ Django not installed"; exit 1; }
pip list | grep -q "gunicorn" || { echo "❌ Gunicorn not installed"; exit 1; }
pip list | grep -q "whitenoise" || { echo "❌ WhiteNoise not installed"; exit 1; }

# Check if static files are built
if [ ! -d "static/dist" ]; then
    echo "❌ Static files not built. Run: npm run build"
    exit 1
fi

# Test Django settings
echo "⚙️ Testing Django configuration..."
python manage.py check --settings=facturas.settings_production || { echo "❌ Django configuration error"; exit 1; }

# Test database connection
echo "🗄️ Testing database connection..."
python manage.py dbshell --settings=facturas.settings_production --command="SELECT 1;" > /dev/null 2>&1 || { echo "❌ Database connection failed"; exit 1; }

echo "✅ All checks passed! Ready for deployment."