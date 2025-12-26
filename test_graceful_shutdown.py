"""
Test script to verify graceful shutdown
This script will print cleanup messages when stopped
"""
import time
import sys
from datetime import datetime

def main():
    print("=== Test Script Started ===")
    print(f"PID: {os.getpid()}")
    print("This script demonstrates graceful shutdown.")
    print("When you click STOP, you should see cleanup messages.")
    print("-" * 50)
    sys.stdout.flush()
    
    try:
        counter = 0
        while True:
            counter += 1
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] Running... (iteration {counter})")
            sys.stdout.flush()
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\n" + "=" * 50)
        print("🛑 STOP signal received!")
        print("Running cleanup code...")
        print("Closing connections...")
        time.sleep(0.5)  # Simulate cleanup work
        print("Saving state...")
        time.sleep(0.5)  # Simulate cleanup work
        print("✅ Cleanup complete!")
        print("=" * 50)
        sys.stdout.flush()
    finally:
        print("📋 Finally block executed")
        print(f"Total iterations: {counter}")
        print("Goodbye!")
        sys.stdout.flush()

if __name__ == "__main__":
    import os
    main()
