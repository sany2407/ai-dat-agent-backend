# AI Data Agent Backend - Setup and Run Script
# This script activates the virtual environment and starts the server

Write-Host "🚀 Starting AI Data Agent Backend..." -ForegroundColor Green

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "❌ Virtual environment not found. Creating one..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✅ Virtual environment created!" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
& venv\Scripts\Activate.ps1

# Install dependencies if needed
Write-Host "📦 Checking dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt
pip install pydantic-settings

# Create uploads directory if it doesn't exist
if (-not (Test-Path "uploads")) {
    New-Item -ItemType Directory -Path "uploads"
    Write-Host "✅ Created uploads directory" -ForegroundColor Green
}

# Check if .env file exists
if (-not (Test-Path ".env")) {
    Copy-Item -Path ".env.example" -Destination ".env"
    Write-Host "✅ Created .env file from .env.example" -ForegroundColor Green
    Write-Host "⚠️  Don't forget to update your OpenAI API key in .env!" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "🎉 Starting the server on http://localhost:8000" -ForegroundColor Green
Write-Host "📚 API Documentation: http://localhost:8000/docs" -ForegroundColor Blue
Write-Host "❤️  Health Check: http://localhost:8000/health" -ForegroundColor Blue
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Start the server
python main.py