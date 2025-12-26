import threading
import subprocess
import queue
import json
import os
import uuid
import signal
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
import sys
import psutil
class ScriptRunner:
    """Manages a single Python script execution"""
    
    def __init__(self, script_id: str, script_path: str, script_name: str, args: list = None):
        self.script_id = script_id
        self.script_path = script_path
        self.script_name = script_name
        self.args = args or []
        self.process = None
        self.thread = None
        self.output_queue = queue.Queue(maxsize=1000)
        self.is_running = False
        self.start_time = None
        self.stop_time = None
        
    def start(self):
        """Start the script in a separate thread"""
        if self.is_running:
            return False
        
        self.thread = threading.Thread(target=self._run_script, daemon=True)
        self.thread.start()
        return True
    
    def _run_script(self):
        """Run the script and capture output"""
        self.is_running = True
        self.start_time = datetime.now()
        
        try:
            # Get the correct Python executable
            # When running as a service, sys.executable is pythonservice.exe
            # We need to find the actual python.exe
            python_exe = sys.executable
            if 'pythonservice.exe' in python_exe.lower():
                # Running as a service - find python.exe in the same directory
                python_dir = os.path.dirname(python_exe)
                python_exe = os.path.join(python_dir, 'python.exe')
                if not os.path.exists(python_exe):
                    # Try pythonw.exe
                    python_exe = os.path.join(python_dir, 'pythonw.exe')
                print(f"Detected service mode, using: {python_exe}")
            
            # Build command
            cmd = [python_exe, self.script_path] + self.args
            
            # On Windows, create new process group so we can send signals
            import sys as sys_module
            creationflags = 0
            if sys_module.platform == 'win32':
                # CREATE_NEW_PROCESS_GROUP allows us to send CTRL_C_EVENT
                creationflags = subprocess.CREATE_NEW_PROCESS_GROUP
            
            # Start process
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                creationflags=creationflags
            )
            
            # Read output line by line
            for line in iter(self.process.stdout.readline, ''):
                if line:
                    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    output_line = {
                        'timestamp': timestamp,
                        'text': line.rstrip('\n')
                    }
                    
                    # Add to queue, remove oldest if full
                    try:
                        self.output_queue.put_nowait(output_line)
                    except queue.Full:
                        try:
                            self.output_queue.get_nowait()
                            self.output_queue.put_nowait(output_line)
                        except:
                            pass
            
            self.process.wait()
            
        except Exception as e:
            error_line = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'text': f"ERROR: {str(e)}"
            }
            try:
                self.output_queue.put_nowait(error_line)
            except:
                pass
        finally:
            self.is_running = False
            self.stop_time = datetime.now()
    
    def stop(self):
        """Stop the running script gracefully, allowing cleanup code to run"""
        if self.process and self.is_running:
            try:
                parent = psutil.Process(self.process.pid)
                children = parent.children(recursive=True)
                
                # Step 1: Try graceful shutdown
                print(f"Sending interrupt signal to {self.script_name}...")
                try:
                    if sys.platform == 'win32':
                        # On Windows, send CTRL_BREAK_EVENT using subprocess method
                        # CTRL_BREAK_EVENT = signal.CTRL_BREAK_EVENT
                        import signal as sig_module
                        self.process.send_signal(sig_module.CTRL_BREAK_EVENT)
                        print(f"Sent CTRL_BREAK_EVENT to {self.script_name}")
                    else:
                        # On Unix, send SIGTERM
                        self.process.terminate()
                    
                    # Also send to children
                    for child in children:
                        try:
                            child.terminate()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                            
                except Exception as e:
                    print(f"Could not send graceful signal: {e}, using terminate")
                    import traceback
                    traceback.print_exc()
                    # If signal fails, use terminate directly
                    try:
                        parent.terminate()
                    except:
                        pass
                    for child in children:
                        try:
                            child.terminate()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                
                # Step 2: Give the script a moment to start cleanup
                time.sleep(0.5)
                
                # Step 3: Wait up to 10 seconds for graceful shutdown
                # Some scripts (like the Twitch miner) need time to cleanup
                print(f"Waiting for {self.script_name} to shutdown gracefully...")
                try:
                    gone, alive = psutil.wait_procs([parent] + children, timeout=10)
                    if gone:
                        print(f"{self.script_name} stopped gracefully")
                        # Give output capture thread extra time to read all final output
                        time.sleep(1.0)
                except psutil.TimeoutExpired:
                    print(f"{self.script_name} did not stop gracefully after 10 seconds, forcing termination...")
                    alive = [parent] + children
                
                # Step 3: Force terminate any remaining processes
                if alive:
                    for p in alive:
                        try:
                            if p.is_running():
                                p.terminate()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                    
                    # Step 4: Wait another 2 seconds
                    try:
                        gone, alive = psutil.wait_procs(alive, timeout=2)
                    except psutil.TimeoutExpired:
                        pass
                    
                    # Step 5: Force kill any still-alive processes
                    if alive:
                        print(f"Force killing remaining processes for {self.script_name}...")
                        for p in alive:
                            try:
                                if p.is_running():
                                    p.kill()
                            except (psutil.NoSuchProcess, psutil.AccessDenied):
                                pass
                
            except psutil.NoSuchProcess:
                # Process already dead
                print(f"{self.script_name} process already terminated")
                pass
            except Exception as e:
                print(f"Error stopping script {self.script_name}: {e}")
                import traceback
                traceback.print_exc()
                # Fallback to basic terminate/kill
                try:
                    self.process.terminate()
                    self.process.wait(timeout=2)
                except:
                    try:
                        self.process.kill()
                    except:
                        pass
            finally:
                self.is_running = False
                self.stop_time = datetime.now()
                print(f"{self.script_name} stopped at {self.stop_time}")
    
    def get_output(self, max_lines: int = 100):
        """Get recent output lines"""
        lines = []
        temp_queue = queue.Queue()
        
        # Get all items from queue
        while not self.output_queue.empty():
            try:
                line = self.output_queue.get_nowait()
                lines.append(line)
                temp_queue.put(line)
            except:
                break
        
        # Put items back
        while not temp_queue.empty():
            try:
                self.output_queue.put_nowait(temp_queue.get_nowait())
            except:
                break
        
        # Return last max_lines
        return lines[-max_lines:] if len(lines) > max_lines else lines
    
    def get_status(self):
        """Get script status"""
        return {
            'script_id': self.script_id,
            'script_name': self.script_name,
            'script_path': self.script_path,
            'is_running': self.is_running,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'stop_time': self.stop_time.isoformat() if self.stop_time else None,
            'args': self.args
        }


class ScriptManager:
    """Manages multiple script runners"""
    
    def __init__(self, service_dir: str):
        self.service_dir = Path(service_dir)
        self.config_file = self.service_dir / 'scripts_config.json'
        self.scripts: Dict[str, ScriptRunner] = {}
        self.lock = threading.Lock()
        
        # Load configuration
        self.load_config()
    
    def load_config(self):
        """Load script configurations from file"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    
                for script_config in config.get('scripts', []):
                    script_id = script_config.get('script_id')
                    if script_id:
                        # Load the script (without auto-starting during load)
                        # Scripts will be added but not started
                        try:
                            self.add_script(
                                script_path=script_config['script_path'],
                                script_name=script_config['script_name'],
                                args=script_config.get('args', []),
                                auto_start=script_config.get('auto_start', False),
                                script_id=script_id,
                                skip_save=True  # Don't save during initial load
                            )
                        except FileNotFoundError:
                            print(f"Warning: Script not found, skipping: {script_config['script_path']}")
                        except Exception as e:
                            print(f"Warning: Could not load script {script_config.get('script_name', 'unknown')}: {e}")
            except Exception as e:
                print(f"Error loading config: {e}")
    
    def save_config(self):
        """Save script configurations to file, preserving auto-start settings"""
        config = {
            'scripts': []
        }
        
        with self.lock:
            for script_id, runner in self.scripts.items():
                # Preserve existing auto_start setting from config
                auto_start = self.get_script_auto_start(script_id)
                
                config['scripts'].append({
                    'script_id': script_id,
                    'script_name': runner.script_name,
                    'script_path': runner.script_path,
                    'args': runner.args,
                    'auto_start': auto_start
                })
        
        try:
            # Ensure directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to a temp file first, then rename (atomic operation)
            temp_file = self.config_file.with_suffix('.tmp')
            with open(temp_file, 'w') as f:
                json.dump(config, f, indent=2)
                f.flush()
                os.fsync(f.fileno())  # Force write to disk
            
            # Atomic rename
            temp_file.replace(self.config_file)
            
            print(f"Configuration saved: {len(config['scripts'])} script(s) -> {self.config_file}")
            return True
        except Exception as e:
            print(f"Error saving config to {self.config_file}: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def add_script(self, script_path: str, script_name: str = None, args: list = None, 
                   auto_start: bool = False, script_id: str = None, skip_save: bool = False) -> str:
        """Add a new script to manage"""
        # Remove surrounding quotes if present
        script_path = script_path.strip('"').strip("'")
        
        if not os.path.exists(script_path):
            raise FileNotFoundError(f"Script not found: {script_path}")
        
        script_id = script_id or str(uuid.uuid4())
        script_name = script_name or Path(script_path).name
        
        with self.lock:
            runner = ScriptRunner(script_id, script_path, script_name, args)
            self.scripts[script_id] = runner
            
            if auto_start:
                runner.start()
        
        if not skip_save:
            self.save_config()
        return script_id
    
    def remove_script(self, script_id: str) -> bool:
        """Remove a script"""
        print(f"Attempting to remove script: {script_id}")
        script_name = None
        
        with self.lock:
            if script_id in self.scripts:
                runner = self.scripts[script_id]
                script_name = runner.script_name
                print(f"Stopping script: {script_name}")
                runner.stop()
                print(f"Deleting script from manager: {script_name}")
                del self.scripts[script_id]
            else:
                print(f"Script {script_id} not found in manager")
                return False
        
        # Save config OUTSIDE the lock to avoid deadlock
        if script_name:
            print(f"Saving configuration...")
            success = self.save_config()
            if success:
                print(f"Script {script_name} removed successfully")
            else:
                print(f"Warning: Script removed from memory but config save failed")
            return True
        
        return False
    
    def start_script(self, script_id: str) -> bool:
        """Start a script"""
        with self.lock:
            if script_id in self.scripts:
                return self.scripts[script_id].start()
        return False
    
    def stop_script(self, script_id: str) -> bool:
        """Stop a script"""
        with self.lock:
            if script_id in self.scripts:
                self.scripts[script_id].stop()
                return True
        return False
    
    def get_script_output(self, script_id: str, max_lines: int = 100):
        """Get output from a script"""
        with self.lock:
            if script_id in self.scripts:
                return self.scripts[script_id].get_output(max_lines)
        return []
    
    def get_script_status(self, script_id: str):
        """Get status of a specific script"""
        with self.lock:
            if script_id in self.scripts:
                return self.scripts[script_id].get_status()
        return None
    
    def get_all_scripts(self):
        """Get status of all scripts"""
        with self.lock:
            return [runner.get_status() for runner in self.scripts.values()]
    
    def update_auto_start(self, script_id: str, auto_start: bool) -> bool:
        """Update the auto-start setting for a script"""
        print(f"Updating auto-start for {script_id} to {auto_start}")
        with self.lock:
            if script_id not in self.scripts:
                print(f"Script {script_id} not found")
                return False
        
        # Save config with updated setting (outside lock)
        success = self.save_config_with_auto_start(script_id, auto_start)
        if success:
            print(f"Auto-start updated successfully")
        else:
            print(f"Failed to update auto-start setting")
        return success
    
    def save_config_with_auto_start(self, update_script_id: str = None, auto_start_value: bool = False):
        """Save config with ability to update auto-start for a specific script"""
        config = {
            'scripts': []
        }
        
        with self.lock:
            for script_id, runner in self.scripts.items():
                # Use the updated auto_start value for the specified script
                auto_start = auto_start_value if script_id == update_script_id else False
                
                config['scripts'].append({
                    'script_id': script_id,
                    'script_name': runner.script_name,
                    'script_path': runner.script_path,
                    'args': runner.args,
                    'auto_start': auto_start
                })
        
        try:
            # Ensure directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to a temp file first, then rename (atomic operation)
            temp_file = self.config_file.with_suffix('.tmp')
            with open(temp_file, 'w') as f:
                json.dump(config, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            
            # Atomic rename
            temp_file.replace(self.config_file)
            
            print(f"Configuration saved: {len(config['scripts'])} script(s) -> {self.config_file}")
            return True
        except Exception as e:
            print(f"Error saving config to {self.config_file}: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_script_auto_start(self, script_id: str) -> bool:
        """Get the auto-start setting for a script from config"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                for script in config.get('scripts', []):
                    if script.get('script_id') == script_id:
                        return script.get('auto_start', False)
            except:
                pass
        return False
    
    def stop_all(self):
        """Stop all running scripts"""
        with self.lock:
            for runner in self.scripts.values():
                runner.stop()
