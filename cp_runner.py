import subprocess
import sys
import os
import glob
import time

# Get the path of the C++ file passed from Sublime Text
if len(sys.argv) < 2:
    print("Error: CPP file path not provided.")
    sys.exit(1)

cpp_file = sys.argv[1]
file_path = os.path.dirname(cpp_file)
file_base_name = os.path.splitext(os.path.basename(cpp_file))[0]
executable_path = os.path.join(file_path, file_base_name)
tests_dir = os.path.join(file_path, "tests")

# --- 1. Compilation ---
def compile_cpp():
    print("--- Compilation ---")
    try:
        # Use g++ with C++17, O2 optimization, and warnings
        compile_command = [
            "g++", 
            "-std=c++17", 
            "-Wall", 
            "-Wextra", 
            "-O2", 
            cpp_file, 
            "-o", 
            executable_path
        ]
        
        # Run compilation
        process = subprocess.run(compile_command, capture_output=True, text=True, check=True)
        print("SUCCESS: Compilation successful.")
        
    except subprocess.CalledProcessError as e:
        print("FAILURE: Compilation failed.")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False
    except FileNotFoundError:
        print("FAILURE: g++ compiler not found. Make sure it's installed and in PATH.")
        return False
    return True

# --- 2. Test Execution and Comparison ---
def run_tests():
    if not os.path.exists(tests_dir):
        print(f"\nWARNING: Test directory '{tests_dir}' not found.")
        print("Using single file I/O (inputf.in/outputf.out) instead.")
        
        # Fallback to single test case run
        single_input_file = os.path.join(file_path, "inputf.in")
        single_output_file = os.path.join(file_path, "outputf.out")
        
        if os.path.exists(single_input_file):
            print("--- Single Test Run (inputf.in) ---")
            start_time = time.time()
            try:
                with open(single_input_file, 'r') as infile, open(single_output_file, 'w') as outfile:
                    subprocess.run(executable_path, stdin=infile, stdout=outfile, timeout=5, check=True)
                end_time = time.time()
                print(f"SUCCESS: Code executed. Output written to outputf.out. Time: {end_time - start_time:.4f}s")
            except subprocess.TimeoutExpired:
                print("FAILURE: Program timed out (5s limit).")
            except Exception as e:
                print(f"FAILURE: Runtime Error: {e}")
        else:
            print("INFO: No test files found. Use 'tests/' directory or 'inputf.in'.")
        return

    print(f"\n--- Running Tests from {tests_dir} ---")
    
    # Find all input files (e.g., 1.in, 2.in)
    input_files = sorted(glob.glob(os.path.join(tests_dir, "*.in")))
    
    if not input_files:
        print("INFO: No *.in files found in the 'tests/' directory.")
        return

    all_passed = True
    
    for input_path in input_files:
        test_name = os.path.basename(input_path).replace(".in", "")
        expected_path = os.path.join(tests_dir, f"{test_name}.ans")
        output_path = os.path.join(file_path, f"{test_name}.out") # Write actual output to the main folder

        print(f"\n[TEST CASE: {test_name}]")
        
        # Execute the code
        start_time = time.time()
        try:
            with open(input_path, 'r') as infile, open(output_path, 'w') as outfile:
                # Use a timeout of 2 seconds for safety
                subprocess.run(executable_path, stdin=infile, stdout=outfile, timeout=2, check=True)
            end_time = time.time()
            runtime = end_time - start_time
            print(f"Runtime: {runtime:.4f}s")

            # Compare Output
            if os.path.exists(expected_path):
                with open(expected_path, 'r') as f_exp, open(output_path, 'r') as f_out:
                    expected_output = f_exp.read().strip().replace('\r', '')
                    actual_output = f_out.read().strip().replace('\r', '')

                    if expected_output == actual_output:
                        print("Result: PASS")
                    else:
                        print("Result: FAIL (Output mismatch)")
                        all_passed = False
                        # Optional: Print diff or just mention the mismatch
            else:
                print(f"WARNING: Expected output file '{test_name}.ans' not found. Execution succeeded.")

        except subprocess.TimeoutExpired:
            print("Result: TIMEOUT (Program took too long to execute)")
            all_passed = False
        except subprocess.CalledProcessError as e:
            print(f"Result: RUNTIME ERROR (Exit code: {e.returncode})")
            all_passed = False
        except Exception as e:
            print(f"Result: UNEXPECTED ERROR: {e}")
            all_passed = False

    print("\n---------------------------------")
    print("ALL TESTS PASSED!" if all_passed else "SOME TESTS FAILED.")
    print("---------------------------------")


if compile_cpp():
    run_tests()

# Clean up executable
try:
    os.remove(executable_path)
except OSError as e:
    print(f"Error removing executable: {e}")
    sys.exit(1)
