@echo off
echo 🚀 Preparing Clio for Heroku deployment...

REM Check if git is initialized
if not exist ".git" (
    echo ❌ Git repository not found. Please initialize git first:
    echo    git init
    echo    git add .
    echo    git commit -m "Initial commit"
    pause
    exit /b 1
)

REM Check if Heroku CLI is installed
heroku --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Heroku CLI not found. Please install it first:
    echo    Visit: https://devcenter.heroku.com/articles/heroku-cli
    pause
    exit /b 1
)

REM Check if .env file exists
if not exist "backend\.env" (
    echo ⚠️  Warning: .env file not found in backend directory
    echo    Please create backend\.env with your OPENAI_API_KEY
    echo    Example:
    echo    OPENAI_API_KEY=your_api_key_here
)

REM Check if all required files exist
echo 📋 Checking required files...

set "required_files=backend\app.py backend\database.py backend\requirements.txt frontend\index.html frontend\app.js frontend\style.css frontend\clipboard\clipboard.html frontend\clipboard\clipboard.js frontend\version\version.html frontend\version\version.js frontend\version\diff.js Procfile runtime.txt"

for %%f in (%required_files%) do (
    if exist "%%f" (
        echo ✅ %%f
    ) else (
        echo ❌ %%f - Missing!
        pause
        exit /b 1
    )
)

echo.
echo 🎯 Heroku Deployment Checklist:
echo 1. ✅ All required files present
echo 2. ⚠️  Ensure .env file exists with OPENAI_API_KEY (for local testing)
echo 3. 📝 Commit all changes to Git
echo 4. 📱 Login to Heroku: heroku login
echo 5. 🆕 Create Heroku app: heroku create your-app-name
echo 6. 🗄️  Add PostgreSQL: heroku addons:create heroku-postgresql:essential-0
echo 7. 🔑 Set environment variables:
echo    heroku config:set OPENAI_API_KEY=your_openai_api_key
echo    heroku config:set FLASK_ENV=production
echo 8. 🚀 Deploy: git push heroku main
echo 9. 🧪 Test your deployment
echo.
echo 📖 See DEPLOYMENT-HEROKU.md for detailed instructions
echo.
echo 🔗 After deployment, your app will be available at:
echo    https://your-app-name.herokuapp.com
echo.
echo 💻 Desktop Applications (Local Only):
echo    These are NOT deployed - run locally for enhanced functionality
echo    - Update desktop\config.json to point to your Heroku app
echo    - clipboard_monitor.py: Monitor system clipboard
echo    - key_mapper.py: Keyboard shortcuts (F6-F9)
pause