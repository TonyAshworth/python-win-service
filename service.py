import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys
import os
import threading
import time
from pathlib import Path

# Add the service directory to path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from script_manager import ScriptManager
from web_server import WebServer


class PythonScriptService(win32serviceutil.ServiceFramework):
    _svc_name_ = "PythonScriptService"
    _svc_display_name_ = "Python Script Runner Service"
    _svc_description_ = "Runs multiple Python scripts and provides web interface for management"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.script_manager = None
        self.web_server = None
        socket.setdefaulttimeout(60)

    def SvcStop(self):
        """Stop the service"""
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STOPPED,
            (self._svc_name_, 'Stopping service...')
        )
        
        # Stop all scripts and web server
        if self.script_manager:
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STOPPED,
                (self._svc_name_, 'Stopping all scripts...')
            )
            self.script_manager.stop_all()
            # Give scripts a moment to stop
            time.sleep(1)
            
        if self.web_server:
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STOPPED,
                (self._svc_name_, 'Stopping web server...')
            )
            self.web_server.stop()
        
        win32event.SetEvent(self.stop_event)
        
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STOPPED,
            (self._svc_name_, 'Service stopped')
        )

    def SvcDoRun(self):
        """Main service loop"""
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )
        self.main()

    def main(self):
        """Main service logic"""
        try:
            # Get service directory
            if getattr(sys, 'frozen', False):
                service_dir = os.path.dirname(sys.executable)
            else:
                service_dir = os.path.dirname(os.path.abspath(__file__))
            
            # Initialize script manager
            self.script_manager = ScriptManager(service_dir)
            
            # Initialize and start web server
            self.web_server = WebServer(self.script_manager, host='0.0.0.0', port=8080)
            web_thread = threading.Thread(target=self.web_server.run, daemon=True)
            web_thread.start()
            
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STARTED,
                (self._svc_name_, 'Web interface started on port 8080')
            )
            
            # Wait for stop signal
            win32event.WaitForSingleObject(self.stop_event, win32event.INFINITE)
            
        except Exception as e:
            servicemanager.LogErrorMsg(f"Service error: {str(e)}")
            raise


if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(PythonScriptService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(PythonScriptService)
