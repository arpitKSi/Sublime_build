import json
import os
import sys
import shutil
import subprocess # New: For executing external programs like Sublime Text
import re # New: For regex-based problem letter extraction
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Dict, Any, List

# --- Configuration ---
PORT = 10000
# IMPORTANT: This is the root folder where the 'tests/' directory and the problem files will reside.
CP_ROOT_DIR = "/home/arpitksi/Desktop/CP" # Default: use the directory where the script is run

# Sublime Text Configuration
# IMPORTANT: Change this path to your Sublime Text executable.
# Examples:
# Windows: r"C:\Program Files\Sublime Text\subl.exe"
# macOS: "/Applications/Sublime Text.app/Contents/SharedSupport/bin/subl"
# Linux: "subl" (if in PATH) or full path
SUBLIME_TEXT_EXECUTABLE = "subl" 
PROBLEM_FILE_EXTENSION = ".cpp" # Change to ".py", ".java", etc., as needed

# --- Utility Functions ---

def get_problem_letter(problem_name: str) -> str:
    """
    Extracts the problem letter (e.g., 'A' from 'A. Problem Name') for filename generation.
    """
    match = re.match(r"^\s*([A-Za-z])\s*[.\-]?\s*", problem_name)
    if match:
        return match.group(1).upper()
    
    # Fallback to 'A' if a letter cannot be determined
    return "A"

def open_sublime_file(file_path: str):
    """
    Opens the specified file in Sublime Text using the configured executable.
    """
    if not SUBLIME_TEXT_EXECUTABLE:
        print("Warning: SUBLIME_TEXT_EXECUTABLE is not configured. Skipping file open.")
        return

    try:
        # Check if the file exists; if not, create it to ensure Sublime opens a file, not a new unsaved buffer
        if not os.path.exists(file_path):
            with open(file_path, 'w') as f:
                f.write(f"// Competitive Programming Problem: {os.path.basename(file_path)}\n\n")
        
        # Open the file in Sublime Text. '-n' can open a new window, but we usually want it in the current one.
        # Use subprocess.Popen for non-blocking execution (so the server continues running).
        subprocess.Popen([SUBLIME_TEXT_EXECUTABLE, file_path])
        print(f"Sublime Text opened: {os.path.basename(file_path)}")
    except FileNotFoundError:
        print(f"Error: Sublime Text executable not found at '{SUBLIME_TEXT_EXECUTABLE}'.")
        print("Please check the 'SUBLIME_TEXT_EXECUTABLE' configuration.")
    except Exception as e:
        print(f"Error opening Sublime file: {e}")

# --- Handler Class ---

class CompetitiveCompanionHandler(BaseHTTPRequestHandler):
    """
    Handles POST requests from the Competitive Companion browser extension.
    """
    def _send_response(self, code: int, message: str):
        """Helper to send the HTTP response."""
        self.send_response(code)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(bytes(message, "utf8"))

    def do_POST(self):
        """Processes the POST request."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            problem_data = json.loads(post_data.decode('utf-8'))
            
            # Core logic
            self.save_tests(problem_data)
            self.handle_sublime_integration(problem_data)
            
            self._send_response(200, "Tests and file successfully handled!")
            
        except json.JSONDecodeError:
            self._send_response(400, "Error: Invalid JSON payload.")
        except KeyError as e:
            self._send_response(400, f"Error: Missing expected header or field: {e}")
        except Exception as e:
            print(f"A critical error occurred: {e}")
            self._send_response(500, f"Critical Server Error: {e}")

    def save_tests(self, data: Dict[str, Any]):
        """
        Parses the JSON data and saves input/expected output files to the tests directory.
        """
        tests: List[Dict[str, str]] = data.get('tests', [])
        problem_name: str = data.get('name', 'Unknown Problem')
        
        tests_dir: str = os.path.join(CP_ROOT_DIR, 'tests')
        
        # 1. Prepare the tests directory
        if os.path.exists(tests_dir):
            try:
                shutil.rmtree(tests_dir) # Clear previous tests
            except OSError as e:
                print(f"Error: Could not clear tests directory {tests_dir}: {e}")
                raise # Re-raise to trigger 500 response

        try:
            os.makedirs(tests_dir, exist_ok=True)
        except OSError as e:
            print(f"Error: Could not create tests directory {tests_dir}: {e}")
            raise # Re-raise to trigger 500 response
            
        print(f"\n--- Parsed Problem: {problem_name} ---")
        print(f"Saving {len(tests)} test cases to: {tests_dir}")
        
        # 2. Save each test case
        for i, test in enumerate(tests):
            test_number = i + 1
            input_data = test.get('input', '').strip()
            output_data = test.get('output', '').strip()

            input_path = os.path.join(tests_dir, f"{test_number}.in")
            output_path = os.path.join(tests_dir, f"{test_number}.ans")
            
            # Save input
            try:
                with open(input_path, 'w', encoding='utf-8') as f:
                    # Always ensure a trailing newline for robust file handling
                    f.write(input_data + '\n') 
            except IOError as e:
                print(f"Error saving input file {input_path}: {e}")
                continue # Skip this test case but continue with others
                
            # Save expected output (.ans)
            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(output_data + '\n')
            except IOError as e:
                print(f"Error saving output file {output_path}: {e}")
                continue
                
            print(f"Saved Test {test_number}: {len(input_data.splitlines())} lines input, {len(output_data.splitlines())} lines output.")

        print("---------------------------------")

    def handle_sublime_integration(self, data: Dict[str, Any]):
        """
        Generates the problem filename and opens it in Sublime Text.
        """
        problem_name: str = data.get('name', 'Unknown Problem')
        
        # Determine filename (e.g., A.cpp)
        problem_letter = get_problem_letter(problem_name)
        problem_filename = f"{problem_letter}{PROBLEM_FILE_EXTENSION}"
        file_path = os.path.join(CP_ROOT_DIR, problem_filename)
        
        # Open the file
        open_sublime_file(file_path)

# --- Server Start ---

def run_server():
    """Starts the HTTP server."""
    server_address = ('', PORT)
    try:
        httpd = HTTPServer(server_address, CompetitiveCompanionHandler)
    except OSError as e:
        if e.errno == 98: # Address already in use
            print(f"Error: Port {PORT} is already in use. Is another instance running?")
            sys.exit(1)
        raise

    print(f"\n🚀 [Competitive Companion Server - Robust Version]")
    print(f"✅ Listening on port **{PORT}**.")
    print(f"📁 Test files will be saved in: **{os.path.join(CP_ROOT_DIR, 'tests')}**")
    print(f"🛠️  Problem files will be: **[A-Z]{PROBLEM_FILE_EXTENSION}**")
    print(f"Press **Ctrl+C** to stop the server.")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped gracefully.")

if __name__ == '__main__':
    # You can specify the root directory as a command line argument
    if len(sys.argv) > 1:
        CP_ROOT_DIR = sys.argv[1]
    
    # Resolve the final root directory path
    CP_ROOT_DIR = os.path.abspath(CP_ROOT_DIR)

    # Ensure the root directory exists
    if not os.path.isdir(CP_ROOT_DIR):
        print(f"Error: Target directory not found: {CP_ROOT_DIR}")
        print("Please ensure the directory exists or edit CP_ROOT_DIR in the script.")
        sys.exit(1)
        
    run_server()