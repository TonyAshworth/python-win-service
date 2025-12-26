"""
Debug/Development runner for the Python Script Service
Run this directly without installing as a Windows service
"""
import os
import sys
import threading
import time
from pathlib import Path

# Add the service directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from script_manager import ScriptManager
from web_server import WebServer


def main():
    """Run the service in debug mode"""
    print("=" * 60)
    print("Python Script Service - Debug Mode")
    print("=" * 60)
    print()
    
    # Get service directory
    service_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Service directory: {service_dir}")
    print()
    
    try:
        # Initialize script manager
        print("Initializing script manager...")
        script_manager = ScriptManager(service_dir)
        print("✓ Script manager initialized")
        print(f"  Config file: {script_manager.config_file}")
        if script_manager.scripts:
            print(f"  Loaded {len(script_manager.scripts)} script(s) from config")
        print()
        
        # Initialize and start web server
        print("Starting web server on http://localhost:8080")
        web_server = WebServer(script_manager, host='0.0.0.0', port=8080)
        
        print("✓ Web server started")
        print()
        print("=" * 60)
        print("Service is running!")
        print("Open your browser to: http://localhost:8080")
        print("Press Ctrl+C to stop")
        print("=" * 60)
        print()
        
        # Run the web server (blocking)
        web_server.run()
        
    except KeyboardInterrupt:
        print("\n\nShutting down...")
        if 'script_manager' in locals():
            print("Stopping all scripts...")
            script_manager.stop_all()
            print("✓ All scripts stopped")
        if 'web_server' in locals():
            print("Stopping web server...")
            web_server.stop()
            print("✓ Web server stopped")
        print("✓ Service stopped")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
