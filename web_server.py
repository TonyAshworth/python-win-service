from flask import Flask, render_template, jsonify, request, Response
from flask_socketio import SocketIO, emit
import threading
import time
import json
from pathlib import Path


class WebServer:
    """Web server for managing scripts and viewing output"""
    
    def __init__(self, script_manager, host='0.0.0.0', port=8080):
        self.script_manager = script_manager
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'python-script-service-secret'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.running = False
        
        # Setup routes
        self._setup_routes()
        self._setup_socketio()
        
        # Start background thread for output streaming
        self.output_thread = None
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            return render_template('index.html')
        
        @self.app.route('/api/scripts', methods=['GET'])
        def get_scripts():
            """Get all scripts"""
            scripts = self.script_manager.get_all_scripts()
            # Add auto_start setting to each script
            for script in scripts:
                script['auto_start'] = self.script_manager.get_script_auto_start(script['script_id'])
            return jsonify({'scripts': scripts})
        
        @self.app.route('/api/scripts', methods=['POST'])
        def add_script():
            """Add a new script"""
            data = request.json
            script_path = data.get('script_path')
            script_name = data.get('script_name')
            args = data.get('args', [])
            auto_start = data.get('auto_start', False)
            
            if not script_path:
                return jsonify({'error': 'script_path is required'}), 400
            
            try:
                script_id = self.script_manager.add_script(
                    script_path=script_path,
                    script_name=script_name,
                    args=args,
                    auto_start=auto_start
                )
                return jsonify({'script_id': script_id, 'message': 'Script added successfully'})
            except Exception as e:
                return jsonify({'error': str(e)}), 400
        
        @self.app.route('/api/scripts/<script_id>', methods=['DELETE'])
        def remove_script(script_id):
            """Remove a script"""
            if self.script_manager.remove_script(script_id):
                return jsonify({'message': 'Script removed successfully'})
            return jsonify({'error': 'Script not found'}), 404
        
        @self.app.route('/api/scripts/<script_id>/start', methods=['POST'])
        def start_script(script_id):
            """Start a script"""
            if self.script_manager.start_script(script_id):
                return jsonify({'message': 'Script started successfully'})
            return jsonify({'error': 'Failed to start script'}), 400
        
        @self.app.route('/api/scripts/<script_id>/stop', methods=['POST'])
        def stop_script(script_id):
            """Stop a script"""
            if self.script_manager.stop_script(script_id):
                return jsonify({'message': 'Script stopped successfully'})
            return jsonify({'error': 'Failed to stop script'}), 400
        
        @self.app.route('/api/scripts/<script_id>/output', methods=['GET'])
        def get_output(script_id):
            """Get script output"""
            max_lines = request.args.get('max_lines', 100, type=int)
            output = self.script_manager.get_script_output(script_id, max_lines)
            return jsonify({'output': output})
        
        @self.app.route('/api/scripts/<script_id>/status', methods=['GET'])
        def get_status(script_id):
            """Get script status"""
            status = self.script_manager.get_script_status(script_id)
            if status:
                # Add auto_start setting to status
                status['auto_start'] = self.script_manager.get_script_auto_start(script_id)
                return jsonify(status)
            return jsonify({'error': 'Script not found'}), 404
        
        @self.app.route('/api/scripts/<script_id>/auto-start', methods=['POST'])
        def update_auto_start(script_id):
            """Update auto-start setting for a script"""
            data = request.json
            auto_start = data.get('auto_start', False)
            
            if self.script_manager.update_auto_start(script_id, auto_start):
                return jsonify({'message': 'Auto-start setting updated', 'auto_start': auto_start})
            return jsonify({'error': 'Failed to update auto-start setting'}), 400
        
        @self.app.route('/api/browse', methods=['POST'])
        def browse_directory():
            """Browse directories for Python files"""
            import os
            from pathlib import Path
            
            data = request.json or {}
            current_path = data.get('path', os.path.expanduser('~'))
            
            try:
                current_path = Path(current_path)
                
                # If it's a file, get its parent directory
                if current_path.is_file():
                    current_path = current_path.parent
                
                # Make sure the path exists and is a directory
                if not current_path.exists() or not current_path.is_dir():
                    current_path = Path.home()
                
                items = []
                
                # Add parent directory link if not at root
                if current_path.parent != current_path:
                    items.append({
                        'name': '..',
                        'path': str(current_path.parent),
                        'type': 'directory',
                        'is_parent': True
                    })
                
                # List directories first, then files
                try:
                    entries = sorted(current_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
                    
                    for entry in entries:
                        # Skip hidden files/folders on Windows
                        if entry.name.startswith('.'):
                            continue
                        
                        try:
                            if entry.is_dir():
                                items.append({
                                    'name': entry.name,
                                    'path': str(entry),
                                    'type': 'directory'
                                })
                            elif entry.suffix.lower() == '.py':
                                items.append({
                                    'name': entry.name,
                                    'path': str(entry),
                                    'type': 'file',
                                    'size': entry.stat().st_size
                                })
                        except (PermissionError, OSError):
                            # Skip files/folders we can't access
                            continue
                            
                except PermissionError:
                    return jsonify({'error': 'Permission denied'}), 403
                
                return jsonify({
                    'current_path': str(current_path),
                    'items': items
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
    
    def _setup_socketio(self):
        """Setup SocketIO events for real-time updates"""
        
        @self.socketio.on('connect')
        def handle_connect():
            emit('connected', {'message': 'Connected to service'})
        
        @self.socketio.on('subscribe')
        def handle_subscribe(data):
            """Subscribe to script output"""
            script_id = data.get('script_id')
            if script_id:
                # Start streaming output for this script
                threading.Thread(
                    target=self._stream_output,
                    args=(script_id, request.sid),
                    daemon=True
                ).start()
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            pass
    
    def _stream_output(self, script_id, session_id):
        """Stream output to a specific client"""
        last_line_count = 0
        
        while self.running:
            try:
                output = self.script_manager.get_script_output(script_id, max_lines=1000)
                
                # Send only new lines
                if len(output) > last_line_count:
                    new_lines = output[last_line_count:]
                    self.socketio.emit('output', {
                        'script_id': script_id,
                        'lines': new_lines
                    }, room=session_id)
                    last_line_count = len(output)
                
                # Check if script is still in manager
                if not self.script_manager.get_script_status(script_id):
                    break
                
                time.sleep(0.5)
            except:
                break
    
    def run(self):
        """Run the web server"""
        self.running = True
        self.socketio.run(self.app, host=self.host, port=self.port, allow_unsafe_werkzeug=True)
    
    def stop(self):
        """Stop the web server"""
        self.running = False
        # SocketIO doesn't have a clean shutdown method, so we just set the flag
