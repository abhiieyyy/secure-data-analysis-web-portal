from flask import Flask, request, jsonify, send_file, session
from flask_cors import CORS
from flask_session import Session
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import os
import secrets
from datetime import datetime
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['CHART_FOLDER'] = 'charts'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size

# Enable CORS with credentials support for Google OAuth
CORS(app, 
     origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5000", "http://127.0.0.1:5000", "http://localhost:5001", "http://127.0.0.1:5001", "http://localhost:8000", "http://127.0.0.1:8000", "file://"],
     supports_credentials=True,
     allow_headers=["Content-Type", "Authorization"])

Session(app)

UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
CHART_FOLDER = app.config['CHART_FOLDER']

# Create directories, handling case where files with same name exist
def ensure_directory(path):
    """Ensure a directory exists, removing file if it exists with same name"""
    if os.path.exists(path):
        if os.path.isfile(path):
            # If it's a file, remove it first
            os.remove(path)
            os.makedirs(path, exist_ok=True)
        elif os.path.isdir(path):
            # Already a directory, nothing to do
            pass
    else:
        os.makedirs(path, exist_ok=True)

ensure_directory(UPLOAD_FOLDER)
ensure_directory(CHART_FOLDER)

# Store user files in session (in production, use database)
user_files = {}

@app.route('/api/auth/google', methods=['POST'])
def google_auth():
    """Handle Google OAuth token verification"""
    try:
        data = request.get_json()
        token = data.get('token')
        
        if not token:
            return jsonify({'error': 'No token provided'}), 400
        
        # In production, verify the token with Google's API
        # For now, we'll accept the token and create a session
        # You should verify: https://www.googleapis.com/oauth2/v3/tokeninfo?id_token={token}
        
        # Store user info in session
        user_info = {
            'email': data.get('email', 'user@example.com'),
            'name': data.get('name', 'User'),
            'picture': data.get('picture', ''),
            'authenticated': True
        }
        
        session['user'] = user_info
        session['user_id'] = user_info['email']
        
        return jsonify({
            'success': True,
            'user': user_info,
            'message': 'Authentication successful'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/status', methods=['GET'])
def auth_status():
    """Check authentication status"""
    user = session.get('user')
    if user and user.get('authenticated'):
        return jsonify({
            'authenticated': True,
            'user': user
        })
    return jsonify({'authenticated': False}), 401

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """Logout user"""
    user_id = session.get('user_id')
    if user_id and user_id in user_files:
        del user_files[user_id]
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload and process data file (CSV, XLSX, XLS)"""
    try:
        # Check authentication (optional for development)
        user = session.get('user')
        if not user or not user.get('authenticated'):
            # Create a guest session for development
            session['user'] = {
                'email': 'guest@example.com',
                'name': 'Guest User',
                'picture': '',
                'authenticated': True
            }
            session['user_id'] = 'guest'
            user = session['user']
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Check file extension
        filename = file.filename
        file_ext = os.path.splitext(filename)[1].lower()
        allowed_extensions = ['.csv', '.xlsx', '.xls']
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'error': f'Invalid file type. Allowed: {", ".join(allowed_extensions)}'
            }), 400
        
        # Check file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > app.config['MAX_CONTENT_LENGTH']:
            return jsonify({
                'error': f'File size exceeds {app.config["MAX_CONTENT_LENGTH"] / (1024*1024)}MB limit'
            }), 400
        
        # Save file
        user_id = session.get('user_id', 'default')
        timestamp = datetime.now().timestamp()
        safe_filename = f"{timestamp}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, safe_filename)
        file.save(filepath)
        
        # Store file reference for user
        if user_id not in user_files:
            user_files[user_id] = []
        user_files[user_id].append({
            'filename': filename,
            'filepath': filepath,
            'upload_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'size': file_size
        })
        
        # Set as latest file for this user
        session['latest_file'] = filepath
        
        return jsonify({
            'message': 'File uploaded successfully',
            'filename': filename,
            'upload_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'size': file_size
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analysis', methods=['GET'])
def analyze_data():
    """Analyze uploaded data file"""
    try:
        # Check authentication (optional for development)
        user = session.get('user')
        if not user or not user.get('authenticated'):
            # Create a guest session for development
            session['user'] = {
                'email': 'guest@example.com',
                'name': 'Guest User',
                'picture': '',
                'authenticated': True
            }
            session['user_id'] = 'guest'
            user = session['user']
        
        latest_file = session.get('latest_file')
        if not latest_file or not os.path.exists(latest_file):
            return jsonify({'error': 'No file uploaded'}), 400
        
        # Read file based on extension
        file_ext = os.path.splitext(latest_file)[1].lower()
        
        try:
            if file_ext == '.csv':
                df = pd.read_csv(latest_file)
            elif file_ext in ['.xlsx', '.xls']:
                df = pd.read_excel(latest_file)
            else:
                return jsonify({'error': 'Unsupported file format'}), 400
        except Exception as e:
            return jsonify({'error': f'Error reading file: {str(e)}'}), 400
        
        # Calculate statistics
        numeric_cols = df.select_dtypes(include='number').columns.tolist()
        
        stats = {}
        if numeric_cols:
            for col in numeric_cols:
                stats[col] = {
                    'min': float(df[col].min()) if not df[col].isna().all() else None,
                    'max': float(df[col].max()) if not df[col].isna().all() else None,
                    'mean': float(df[col].mean()) if not df[col].isna().all() else None,
                    'std': float(df[col].std()) if not df[col].isna().all() else None
                }
        
        # Get data preview (first 5 rows)
        preview = df.head(5).to_dict('records')
        
        response = {
            'rows': df.shape[0],
            'columns': df.shape[1],
            'column_names': list(df.columns),
            'column_types': {col: str(dtype) for col, dtype in df.dtypes.items()},
            'numeric_columns': numeric_cols,
            'statistics': stats,
            'preview': preview,
            'missing_values': {col: int(df[col].isna().sum()) for col in df.columns}
        }
        
        return jsonify(response)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chart', methods=['GET'])
def generate_chart():
    """Generate chart from uploaded data"""
    try:
        # Check authentication (optional for development)
        user = session.get('user')
        if not user or not user.get('authenticated'):
            # Create a guest session for development
            session['user'] = {
                'email': 'guest@example.com',
                'name': 'Guest User',
                'picture': '',
                'authenticated': True
            }
            session['user_id'] = 'guest'
            user = session['user']
        
        latest_file = session.get('latest_file')
        if not latest_file or not os.path.exists(latest_file):
            return jsonify({'error': 'No file uploaded'}), 400
        
        # Get chart parameters
        chart_type = request.args.get('type', 'bar')
        column = request.args.get('column', None)
        
        # Read file
        file_ext = os.path.splitext(latest_file)[1].lower()
        
        try:
            if file_ext == '.csv':
                df = pd.read_csv(latest_file)
            elif file_ext in ['.xlsx', '.xls']:
                df = pd.read_excel(latest_file)
            else:
                return jsonify({'error': 'Unsupported file format'}), 400
        except Exception as e:
            return jsonify({'error': f'Error reading file: {str(e)}'}), 400
        
        # Get numeric columns
        numeric_cols = df.select_dtypes(include='number').columns
        
        if len(numeric_cols) == 0:
            return jsonify({'error': 'No numeric data found in file'}), 400
        
        # Use specified column or first numeric column
        col = column if column and column in numeric_cols else numeric_cols[0]
        
        # Generate chart
        plt.figure(figsize=(10, 6))
        
        if chart_type == 'bar':
            df[col].head(20).plot(kind='bar', color='#667eea')
        elif chart_type == 'line':
            df[col].head(20).plot(kind='line', color='#667eea', marker='o')
        elif chart_type == 'pie':
            value_counts = df[col].head(10).value_counts()
            value_counts.plot(kind='pie', autopct='%1.1f%%')
        else:
            df[col].head(20).plot(kind='bar', color='#667eea')
        
        plt.title(f'{col} - {chart_type.capitalize()} Chart', fontsize=14, fontweight='bold')
        plt.xlabel('Index', fontsize=12)
        plt.ylabel(col, fontsize=12)
        plt.tight_layout()
        
        # Save chart
        chart_path = os.path.join(CHART_FOLDER, f'chart_{datetime.now().timestamp()}.png')
        plt.savefig(chart_path, dpi=100, bbox_inches='tight')
        plt.close()
        
        return send_file(chart_path, mimetype='image/png')
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files', methods=['GET'])
def get_user_files():
    """Get list of user's uploaded files"""
    try:
        user = session.get('user')
        if not user or not user.get('authenticated'):
            return jsonify({'error': 'Authentication required'}), 401
        
        user_id = session.get('user_id', 'default')
        files = user_files.get(user_id, [])
        
        return jsonify({
            'files': files,
            'count': len(files)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/', methods=['GET'])
def index():
    """Root endpoint with API information"""
    return jsonify({
        'message': 'Secure Data Analysis Web Portal API',
        'version': '1.0.0',
        'status': 'running',
        'endpoints': {
            'health': '/health',
            'auth': {
                'google': '/api/auth/google (POST)',
                'status': '/api/auth/status (GET)',
                'logout': '/api/auth/logout (POST)'
            },
            'files': {
                'upload': '/api/upload (POST)',
                'analysis': '/api/analysis (GET)',
                'chart': '/api/chart?type=bar|line|pie (GET)',
                'list': '/api/files (GET)'
            }
        }
    })

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'Backend is running'
    })

if __name__ == '__main__':
    import sys
    # Use port 5001 by default (5000 is often used by AirPlay on macOS)
    port = int(os.environ.get('PORT', 5001))
    app.run(debug=True, host='0.0.0.0', port=port)
