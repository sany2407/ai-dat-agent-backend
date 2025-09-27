@echo off
echo 🚀 Starting AI Data Agent Backend...

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo ❌ Virtual environment not found. Creating one...
    python -m venv venv
    echo ✅ Virtual environment created!
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📦 Installing dependencies...
pip install -r requirements.txt
pip install pydantic-settings

REM Create uploads directory if it doesn't exist
if not exist "uploads" (
    mkdir uploads
    echo ✅ Created uploads directory
)

REM Check if .env file exists
if not exist ".env" (
    copy ".env.example" ".env"
    echo ✅ Created .env file from .env.example
    echo ⚠️  Don't forget to update your OpenAI API key in .env!
)

echo.
echo 🎉 Starting the server on http://localhost:8000
echo 📚 API Documentation: http://localhost:8000/docs
echo ❤️  Health Check: http://localhost:8000/health
echo.
echo Press Ctrl+C to stop the server
echo.

REM Start the server
python main.py

pause