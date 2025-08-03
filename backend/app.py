from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
import os
import sqlite3
import hashlib
import json
from datetime import datetime
from werkzeug.utils import secure_filename
from database import init_database, get_db_connection, cleanup_old_clipboard_entries, create_uploads_directory, USE_POSTGRESQL
import openai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create app with static file configuration for serving frontend
app = Flask(__name__, static_folder='../frontend', static_url_path='')

# CORS configuration - updated for Heroku single-app deployment
cors_origins = [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'http://localhost:5500',
    'http://127.0.0.1:5500',
    'https://localhost:3000',
    # Heroku app will serve both frontend and backend from same domain
    # No CORS needed when serving from same origin
]

CORS(app, origins=cors_origins, supports_credentials=True)

# Configure OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')

# Upload configuration
UPLOAD_FOLDER = 'uploads/projects'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'py', 'js', 'html', 'css', 'json', 'md', 'epub'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_placeholder():
    """Return the correct parameter placeholder for the database type."""
    return '%s' if USE_POSTGRESQL else '?'

@app.route('/api/health')
def health_check():
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

@app.route('/api/clipboard', methods=['GET', 'POST'])
def clipboard():
    if request.method == 'POST':
        data = request.get_json()
        content = data.get('content', '')
        content_type = data.get('content_type', 'text')
        source_app = data.get('source_app', 'web')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        placeholder = get_placeholder()
        cursor.execute(
            f'INSERT INTO clipboard (content, timestamp, content_type, source_app) VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder})',
            (content, datetime.now().isoformat(), content_type, source_app)
        )
        conn.commit()
        conn.close()
        
        # Cleanup old entries
        cleanup_old_clipboard_entries()
        
        return jsonify({'status': 'success'})
    
    else:  # GET
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clipboard ORDER BY timestamp DESC LIMIT 50')
        entries = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(entries)

@app.route('/api/versions', methods=['GET', 'POST'])
def versions():
    if request.method == 'POST':
        data = request.get_json()
        project_name = data.get('project_name', '')
        filename = data.get('filename', '')
        content = data.get('content', '')
        comment = data.get('comment', '')
        group_name = data.get('group_name', '')
        
        # Generate file hash
        file_hash = hashlib.md5(content.encode()).hexdigest()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        placeholder = get_placeholder()
        cursor.execute(
            f'INSERT INTO versions (project_name, filename, content, comment, timestamp, file_hash, group_name) VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})',
            (project_name, filename, content, comment, datetime.now().isoformat(), file_hash, group_name)
        )
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'success'})
    
    else:  # GET
        project_name = request.args.get('project')
        group_name = request.args.get('group')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if project_name:
            placeholder = get_placeholder()
            if group_name:
                cursor.execute(f'SELECT * FROM versions WHERE project_name = {placeholder} AND group_name = {placeholder} ORDER BY timestamp DESC', (project_name, group_name))
            else:
                cursor.execute(f'SELECT * FROM versions WHERE project_name = {placeholder} ORDER BY timestamp DESC', (project_name,))
        else:
            cursor.execute('SELECT * FROM versions ORDER BY timestamp DESC LIMIT 100')
            
        versions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(versions)

@app.route('/api/projects')
def projects():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT project_name FROM versions ORDER BY project_name')
    projects = [row['project_name'] for row in cursor.fetchall()]
    conn.close()
    return jsonify(projects)

@app.route('/api/groups')
def groups():
    project_name = request.args.get('project')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if project_name:
        placeholder = get_placeholder()
        cursor.execute(f'SELECT DISTINCT group_name FROM versions WHERE project_name = {placeholder} AND group_name IS NOT NULL ORDER BY group_name', (project_name,))
    else:
        cursor.execute('SELECT DISTINCT group_name FROM versions WHERE group_name IS NOT NULL ORDER BY group_name')
    
    groups = [row['group_name'] for row in cursor.fetchall()]
    conn.close()
    return jsonify(groups)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    project_name = request.form.get('project_name', 'default')
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        project_dir = os.path.join(app.config['UPLOAD_FOLDER'], project_name)
        
        # Create project directory if it doesn't exist
        os.makedirs(project_dir, exist_ok=True)
        
        # Generate unique filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        name, ext = os.path.splitext(filename)
        unique_filename = f"{timestamp}_{name}{ext}"
        
        file_path = os.path.join(project_dir, unique_filename)
        file.save(file_path)
        
        return jsonify({
            'status': 'success',
            'filename': unique_filename,
            'project': project_name
        })
    
    return jsonify({'error': 'File type not allowed'}), 400

@app.route('/api/uploads/<project_name>/<filename>')
def uploaded_file(project_name, filename):
    return send_from_directory(os.path.join(app.config['UPLOAD_FOLDER'], project_name), filename)

@app.route('/api/folders', methods=['GET', 'POST'])
def folders():
    if request.method == 'POST':
        data = request.get_json()
        project_name = data.get('project_name', '')
        folder_name = data.get('folder_name', '')
        folder_structure = data.get('folder_structure', {})
        file_contents = data.get('file_contents', {})
        comment = data.get('comment', '')
        file_count = data.get('file_count', 0)
        
        # Create project if it doesn't exist
        conn = get_db_connection()
        cursor = conn.cursor()
        placeholder = get_placeholder()
        
        if USE_POSTGRESQL:
            cursor.execute(f'INSERT INTO folder_projects (name, created_at) VALUES ({placeholder}, {placeholder}) ON CONFLICT (name) DO NOTHING', 
                          (project_name, datetime.now().isoformat()))
        else:
            cursor.execute(f'INSERT OR IGNORE INTO folder_projects (name, created_at) VALUES ({placeholder}, {placeholder})', 
                          (project_name, datetime.now().isoformat()))
        
        # Save folder version
        cursor.execute(
            f'INSERT INTO folder_versions (project_name, folder_name, folder_structure, file_contents, comment, file_count, created_at) VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})',
            (project_name, folder_name, json.dumps(folder_structure), json.dumps(file_contents), comment, file_count, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'success'})
    
    else:  # GET
        project_name = request.args.get('project')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if project_name:
            placeholder = get_placeholder()
            cursor.execute(f'SELECT * FROM folder_versions WHERE project_name = {placeholder} ORDER BY created_at DESC', (project_name,))
        else:
            cursor.execute('SELECT * FROM folder_versions ORDER BY created_at DESC LIMIT 50')
            
        folders = []
        for row in cursor.fetchall():
            folder = dict(row)
            folder['folder_structure'] = json.loads(folder['folder_structure'])
            if folder['file_contents']:
                folder['file_contents'] = json.loads(folder['file_contents'])
            folders.append(folder)
            
        conn.close()
        return jsonify(folders)

@app.route('/api/folder-projects')
def folder_projects():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM folder_projects ORDER BY created_at DESC')
    projects = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(projects)

# Serve frontend files
@app.route('/')
def serve_index():
    return send_file('../frontend/index.html')

@app.route('/<path:path>')
def serve_static_files(path):
    # Handle specific frontend paths
    if path.startswith('clipboard/'):
        return send_from_directory('../frontend', path)
    elif path.startswith('version/'):
        return send_from_directory('../frontend', path)
    elif path.startswith('folders/'):
        return send_from_directory('../frontend', path)
    elif path.startswith('assets/'):
        return send_from_directory('../frontend', path)
    elif path.endswith(('.html', '.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg')):
        return send_from_directory('../frontend', path)
    else:
        # For any other path, serve index.html (SPA behavior)
        return send_file('../frontend/index.html')

if __name__ == '__main__':
    # Initialize database and directories
    init_database()
    create_uploads_directory()
    
    # Run the app
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=os.environ.get('FLASK_ENV') == 'development')