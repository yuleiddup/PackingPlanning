"""Check database status and run migration"""
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

output = []

# Check alembic current version
output.append("=== Checking Alembic Current Version ===")
result = subprocess.run(
    [sys.executable, '-m', 'alembic', 'current'],
    capture_output=True,
    text=True
)
output.append(f"STDOUT: {result.stdout}")
output.append(f"STDERR: {result.stderr}")

# Check alembic heads
output.append("\n=== Checking Alembic Heads ===")
result = subprocess.run(
    [sys.executable, '-m', 'alembic', 'heads'],
    capture_output=True,
    text=True
)
output.append(f"STDOUT: {result.stdout}")
output.append(f"STDERR: {result.stderr}")

# Run upgrade
output.append("\n=== Running Alembic Upgrade ===")
result = subprocess.run(
    [sys.executable, '-m', 'alembic', 'upgrade', 'head'],
    capture_output=True,
    text=True
)
output.append(f"STDOUT: {result.stdout}")
output.append(f"STDERR: {result.stderr}")
output.append(f"Return code: {result.returncode}")

# Write to file
with open('check_db_output.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print("Output written to check_db_output.txt")
