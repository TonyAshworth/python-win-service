# Python Windows Service Manager

A Windows service that allows you to run multiple Python scripts simultaneously with web-based management and real-time output viewing.

## Features

- ✅ Run multiple Python scripts as a Windows service
- ✅ Web-based management interface
- ✅ Real-time output streaming using WebSockets
- ✅ Start/Stop/Remove scripts on the fly
- ✅ Each script runs in a separate thread
- ✅ Service runs independently and can be configured through web interface
- ✅ Persistent configuration (scripts are saved between restarts)

## Installation

1. Install required packages:
```powershell
pip install -r requirements.txt
```

2. Install the Windows service:
```powershell
python service.py install
```

3. Start the service:
```powershell
python service.py start
```

4. Access the web interface:
   - Open your browser and navigate to: `http://localhost:8080`

## Usage

### Web Interface

The web interface allows you to:
- **Add scripts**: Specify the path to a Python script, optional name, and command-line arguments
- **Start/Stop scripts**: Control script execution
- **View output**: See real-time output from each script
- **Remove scripts**: Delete scripts from the service

### Service Management

**Install the service:**
```powershell
python service.py install
```

**Start the service:**
```powershell
python service.py start
```

**Stop the service:**
```powershell
python service.py stop
```

**Remove the service:**
```powershell
python service.py remove
```

**Run in debug mode (not as a service):**
```powershell
python service.py debug
```

### Adding Scripts via Web Interface

1. Navigate to `http://localhost:8080`
2. Enter the full path to your Python script (e.g., `D:\path\to\script.py`)
3. Optionally provide a friendly name
4. Optionally add command-line arguments (comma-separated)
5. Check "Start automatically" if you want the script to start immediately
6. Click "Add Script"

### Script Output

Each script's output is captured and displayed in real-time in the web interface. The output includes:
- Timestamps for each line
- Both stdout and stderr
- Scrollable output container with last 1000 lines kept in memory

## Architecture

### Components

1. **service.py**: Main Windows service wrapper
   - Manages service lifecycle
   - Initializes ScriptManager and WebServer
   - Handles service start/stop

2. **script_manager.py**: Manages multiple Python scripts
   - `ScriptRunner`: Manages individual script execution in separate threads
   - `ScriptManager`: Coordinates multiple ScriptRunner instances
   - Handles configuration persistence

3. **web_server.py**: Flask-based web server
   - REST API for script management
   - WebSocket support for real-time output streaming
   - Serves web interface

4. **templates/index.html**: Web interface
   - Modern, dark-themed UI
   - Real-time output updates
   - Script management controls

### Threading Model

- Main service thread: Handles Windows service events
- Web server thread: Runs Flask/SocketIO server
- Script threads: One thread per running Python script
- Output streaming threads: One thread per client viewing a script's output

### Configuration

Scripts are automatically saved in `scripts_config.json` in the service directory (`D:\Development\python-win-service\scripts_config.json`). 

This configuration file:
- ✅ **Automatically persists** all added scripts
- ✅ **Shared between debug and service modes** - add scripts in debug mode, they'll appear when you start the service
- ✅ **Survives restarts** - scripts are automatically loaded when the service starts
- ✅ Stores: script paths, names, arguments, and auto-start settings

See [CONFIG.md](CONFIG.md) for detailed information about the configuration file.

## Example Script

An example script (`example_script.py`) is included that prints messages every 5 seconds. You can use this to test the service.

## Requirements

- Windows OS
- Python 3.7+
- Administrator privileges (for service installation)

## Security Notes

- The web interface listens on all interfaces (0.0.0.0) by default
- Consider using a reverse proxy with authentication for production use
- Scripts run with the same permissions as the service

## Troubleshooting

### Service won't start
- Check Windows Event Viewer for error messages
- Try running in debug mode: `python service.py debug`
- Ensure all dependencies are installed

### Can't access web interface
- Check if port 8080 is available
- Check Windows Firewall settings
- Try accessing via `http://127.0.0.1:8080`

### Script output not appearing
- Ensure your script flushes output: `sys.stdout.flush()`
- Check that the script path is correct
- Look for errors in the output panel

### Service won't install
- Run PowerShell as Administrator
- Check Python and pywin32 installation

## Development

To run in development mode (not as a service):

```powershell
python service.py debug
```

This will run the service in the foreground with console output, making it easier to debug.

## License

MIT License - feel free to use and modify as needed.
