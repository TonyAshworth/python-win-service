"""
Example Python script for testing the service
This script prints messages every few seconds
"""
import time
import sys
from datetime import datetime

def main():
    print("Example script started!")
    print(f"Python version: {sys.version}")
    print(f"Arguments: {sys.argv[1:]}")
    print("-" * 50)
    
    counter = 0
    try:
        while True:
            counter += 1
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{counter}] Hello from example script at {timestamp}")
            
            # Flush output to ensure it appears immediately
            sys.stdout.flush()
            
            time.sleep(5)
    except KeyboardInterrupt:
        print("\nExample script stopped by user")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
