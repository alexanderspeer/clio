# Deployment Guide for Clio on Heroku

This guide will help you deploy your Clio clipboard and version control app to Heroku as a single full-stack application.

## 🚀 Quick Deployment (Recommended)

### Prerequisites
- A Heroku account (free tier available)
- Heroku CLI installed
- Your OpenAI API key
- Git repository with your code

### Step 1: Install Heroku CLI

Download and install the Heroku CLI from: https://devcenter.heroku.com/articles/heroku-cli

Verify installation:
```bash
heroku --version
```

### Step 2: Prepare Your Repository

1. **Ensure all changes are committed**
   ```bash
   git add .
   git commit -m "Prepare for Heroku deployment"
   ```

2. **Run the deployment checker**
   ```bash
   # On Linux/Mac
   ./deploy-heroku.sh
   
   # On Windows
   deploy-heroku.bat
   ```

### Step 3: Deploy to Heroku

1. **Login to Heroku**
   ```bash
   heroku login
   ```

2. **Create a new Heroku app**
   ```bash
   heroku create your-app-name
   # Replace 'your-app-name' with your desired app name
   ```

3. **Add PostgreSQL database**
   ```bash
   heroku addons:create heroku-postgresql:essential-0
   ```
   *Note: This uses the free PostgreSQL plan (essential-0). The database URL will be automatically set as DATABASE_URL.*

4. **Set environment variables**
   ```bash
   heroku config:set OPENAI_API_KEY=your_openai_api_key_here
   heroku config:set FLASK_ENV=production
   ```

5. **Deploy your application**
   ```bash
   git push heroku main
   ```

6. **Initialize the database** (first time only)
   ```bash
   heroku run python backend/database.py
   ```

### Step 4: Test Your Deployment

Your app will be available at: `https://your-app-name.herokuapp.com`

Test all functionality:
- ✅ Homepage loads
- ✅ API health check: `https://your-app-name.herokuapp.com/api/health`
- ✅ Clipboard functionality
- ✅ Version control (upload/view versions)
- ✅ Folder manager (Chrome/Edge/Opera only)

## 📋 What Changed for Heroku

### ✅ Files Added/Modified for Heroku

1. **Procfile** - Tells Heroku how to run your app
2. **runtime.txt** - Specifies Python version
3. **backend/app.py** - Now serves both API and frontend files
4. **backend/requirements.txt** - Added psycopg2-binary for PostgreSQL
5. **backend/database.py** - Updated to support both SQLite (local) and PostgreSQL (Heroku)

### 🔄 Architecture Changes

**Before (Render):**
- Separate backend and frontend services
- Static site hosting for frontend
- CORS needed between services

**After (Heroku):**
- Single Flask app serves both API and frontend
- Flask serves static files directly
- No CORS needed (same origin)

### 📊 Database Changes

- **Local Development**: Uses SQLite (`clipboard.db`)
- **Heroku Production**: Uses PostgreSQL (automatically configured)
- **Migration**: Automatic database detection based on DATABASE_URL

## 🔧 Advanced Configuration

### Environment Variables

Set additional environment variables if needed:
```bash
heroku config:set VARIABLE_NAME=value
```

View current config:
```bash
heroku config
```

### Scaling

Scale your app if needed:
```bash
heroku ps:scale web=1
```

### Logs

View application logs:
```bash
heroku logs --tail
```

## 🖥️ Local Development

### Running Locally with Heroku

Test your app locally with Heroku-like environment:
```bash
heroku local web
```

### Traditional Local Development

1. **Set up environment**
   ```bash
   cd backend
   cp env.template .env
   # Edit .env with your OPENAI_API_KEY
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run locally**
   ```bash
   python app.py
   ```

## 🖱️ Desktop Components (Optional)

The desktop clipboard monitor can work with your Heroku deployment:

1. **Update configuration**
   ```json
   // desktop/config.json
   {
       "api_url": "https://your-app-name.herokuapp.com",
       "check_interval": 2
   }
   ```

2. **Run locally**
   ```bash
   cd desktop
   pip install -r requirements.txt
   python clipboard_monitor.py  # Terminal 1
   python key_mapper.py         # Terminal 2 (as admin on Windows)
   ```

## 🛠️ Troubleshooting

### Common Issues

1. **App Crashes on Startup**
   ```bash
   heroku logs --tail
   ```
   - Check for missing environment variables
   - Verify all dependencies are in requirements.txt

2. **Database Connection Issues**
   ```bash
   heroku config | grep DATABASE_URL
   ```
   - Ensure PostgreSQL addon is added
   - Database tables are created automatically

3. **Static Files Not Loading**
   - Verify file paths in Flask app
   - Check browser console for 404 errors

4. **OpenAI Features Not Working**
   ```bash
   heroku config:get OPENAI_API_KEY
   ```
   - Verify API key is set correctly
   - Check API key has sufficient credits

### Useful Commands

```bash
# View app status
heroku ps

# Restart app
heroku restart

# Open app in browser
heroku open

# Run one-off commands
heroku run python backend/database.py

# Access database directly
heroku pg:psql
```

## 💰 Cost Considerations

### Free Tier Limitations
- **Dyno Hours**: 550 hours/month (sleeps after 30 min inactivity)
- **Database**: 10,000 rows max, 20 connections
- **File Storage**: Ephemeral (files lost on restart)

### Recommended Upgrades for Production
1. **Basic Dyno ($7/month)**: No sleeping, faster performance
2. **Standard PostgreSQL ($9/month)**: 10M rows, better performance
3. **File Storage**: Use AWS S3 or similar for permanent file storage

## 🔒 Security Notes

- Environment variables are encrypted at rest
- Use strong, unique OPENAI_API_KEY
- Consider implementing user authentication for sensitive data
- Regular security updates via `git push heroku main`

## 📞 Support Resources

- **Heroku Documentation**: https://devcenter.heroku.com/
- **PostgreSQL on Heroku**: https://devcenter.heroku.com/articles/heroku-postgresql
- **Python Support**: https://devcenter.heroku.com/articles/python-support
- **Heroku CLI**: https://devcenter.heroku.com/articles/heroku-cli

---

## 🎯 Next Steps After Deployment

1. **Test all features thoroughly**
2. **Set up monitoring** (New Relic, etc.)
3. **Configure custom domain** (if needed)
4. **Set up CI/CD pipeline** (GitHub Actions, etc.)
5. **Plan for scaling** as usage grows

Your Clio app is now ready for the world! 🌍