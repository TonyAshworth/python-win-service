# Configuration File

## Overview

The Python Script Service automatically saves and loads script configurations from a JSON file.

## Location

The configuration file is stored at:
```
D:\Development\python-win-service\scripts_config.json
```

This file is **automatically shared** between:
- ✅ Debug mode (`run_debug.py`)
- ✅ Service mode (Windows Service)

## What Gets Saved

When you add, remove, or modify scripts through the web interface, the following information is automatically saved:

- Script ID (unique identifier)
- Script name
- Script path (full path to the .py file)
- Command-line arguments
- Auto-start setting (currently always `false`)

## Example Config File

```json
{
  "scripts": [
    {
      "script_id": "abc123-def456-ghi789",
      "script_name": "Example Script",
      "script_path": "D:\\Development\\python-win-service\\example_script.py",
      "args": ["--debug", "true"],
      "auto_start": false
    },
    {
      "script_id": "xyz987-uvw654-rst321",
      "script_name": "Data Processor",
      "script_path": "D:\\Projects\\data_processor.py",
      "args": [],
      "auto_start": false
    }
  ]
}
```

## How It Works

### Adding Scripts
1. Add a script via the web interface
2. Configuration is immediately saved to `scripts_config.json`
3. Script appears in both debug and service modes

### Removing Scripts
1. Remove a script via the web interface
2. Configuration is immediately updated
3. Removal is reflected in both debug and service modes

### Switching Between Debug and Service
1. Add scripts in debug mode → Saved to config
2. Stop debug mode, start service → Scripts automatically loaded
3. Modify scripts in service mode → Changes saved to config
4. Stop service, start debug mode → Updated scripts automatically loaded

## Manual Editing

You can manually edit `scripts_config.json` if needed:

1. Stop the service/debug mode
2. Edit the file with your favorite text editor
3. Restart the service/debug mode
4. Scripts will be loaded from the updated config

**Note:** If a script path no longer exists, it will be skipped with a warning message.

## Persistence

- ✅ Scripts persist across restarts (debug or service)
- ✅ Same configuration shared between debug and service modes
- ✅ Configuration survives system reboots (when running as service)
- ✅ Scripts are preserved when switching between debug and service modes

## Auto-Start Feature

The `auto_start` field controls whether a script automatically starts when the service starts.

### Using the Web Interface

You can toggle auto-start for any script directly in the web interface:
1. Navigate to the Manage Scripts tab
2. Find your script in the list
3. Check or uncheck the "Auto-start on service start" checkbox
4. The setting is immediately saved to the config file

### Manual Configuration

You can also manually edit the config file:
- Set `"auto_start": true` - Script will automatically start when service starts
- Set `"auto_start": false` - Script must be manually started via web interface

### How It Works

- When `auto_start` is `true`, the script will automatically run when you start the service
- When `auto_start` is `false`, the script is loaded but not started (you control when to start it)
- Settings are preserved when you restart the service
