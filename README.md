# Backend API - Secure Data Analysis Web Portal

## Setup Instructions

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Google OAuth (Optional for Development)

For Google Sign-In to work, you need to:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable Google+ API
4. Create OAuth 2.0 credentials
5. Add authorized JavaScript origins: `http://localhost:5000`, `http://127.0.0.1:5000`
6. Copy your Client ID
7. Update `frontend/login.html` and replace `YOUR_GOOGLE_CLIENT_ID` with your actual Client ID

**Note:** For development/testing, you can skip Google OAuth setup and the app will work without authentication (with a warning).

### 3. Run the Backend Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

### 4. Test the Backend

Visit `http://localhost:5000/health` in your browser to verify the server is running.

## API Endpoints

### Authentication
- `POST /api/auth/google` - Authenticate with Google OAuth token
- `GET /api/auth/status` - Check authentication status
- `POST /api/auth/logout` - Logout user

### File Operations
- `POST /api/upload` - Upload CSV, XLSX, or XLS file (max 50MB)
- `GET /api/analysis` - Get analysis of uploaded file
- `GET /api/chart?type=bar|line|pie` - Generate chart from uploaded data
- `GET /api/files` - Get list of user's uploaded files

### Health Check
- `GET /health` - Health check endpoint

## Features

- ✅ Google OAuth authentication
- ✅ Support for CSV, XLSX, and XLS files
- ✅ Session-based file management
- ✅ Data analysis with statistics
- ✅ Chart generation (bar, line, pie)
- ✅ CORS enabled for frontend integration
- ✅ Error handling and validation

## File Structure

```
backend/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── uploads/           # Uploaded files (auto-created)
├── charts/            # Generated charts (auto-created)
└── README.md          # This file
```

## Troubleshooting

### Port Already in Use
If port 5000 is already in use, change it in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Change port number
```

### Missing Dependencies
If you get import errors, make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### CORS Issues
If you encounter CORS errors, make sure:
1. The frontend URL is in the CORS origins list in `app.py`
2. The backend is running on the correct port
3. You're using `credentials: 'include'` in frontend fetch requests

## Development Notes

- The app uses Flask sessions for user management
- Files are stored in the `uploads/` directory
- Charts are generated using matplotlib and saved in `charts/` directory
- For production, consider using a database instead of in-memory storage
