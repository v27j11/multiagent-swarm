# main.py - Entry point for Agent-Swarm

import subprocess
import sys
import os

def main():
    """Launch the Streamlit web UI"""
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Run Streamlit app
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", os.path.join(script_dir, "app.py")],
        cwd=script_dir
    )

if __name__ == "__main__":
    main()