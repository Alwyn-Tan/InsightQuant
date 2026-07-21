#!/bin/bash
# Development script for InsightQuant

set -e

echo "🏃 Starting InsightQuant development environment..."

# Start services
echo "🐳 Starting Docker services..."
docker-compose up -d

echo ""
echo "✅ Services started!"
echo ""
echo "  📊 Frontend: http://localhost:5173"
echo "  🔧 Backend API: http://localhost:8000"
echo "  📚 API Docs: http://localhost:8000/api/docs"
echo "  🗄️  PostgreSQL: localhost:5433"
echo "  💾 Redis: localhost:6379"
echo ""
echo "Useful commands:"
echo "  docker-compose logs -f backend    # View backend logs"
echo "  docker-compose logs -f frontend   # View frontend logs"
echo "  docker-compose exec backend pytest  # Run backend tests"
echo "  docker-compose exec frontend npm test # Run frontend tests"
echo ""
