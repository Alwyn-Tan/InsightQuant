#!/bin/bash
# Setup script for InsightQuant development environment

set -e

echo "🚀 Setting up InsightQuant..."

# Check prerequisites
echo "📋 Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"

# Copy environment variables
if [ ! -f .env ]; then
    echo "📄 Creating .env from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env with your settings"
else
    echo "✅ .env already exists"
fi

# Create data directories
echo "📁 Creating data directories..."
mkdir -p data/raw data/processed data/cache

# Build and start services
echo "🏗️  Building Docker images..."
docker-compose build

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your settings"
echo "  2. Run: docker-compose up -d"
echo "  3. Open http://localhost:5173"
echo ""
