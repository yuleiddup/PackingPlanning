"""Run database migration to add workflow fields"""
import subprocess
import sys
import os

# Change to backend directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Run alembic upgrade
result = subprocess.run(
    [sys.executable, '-m', 'alembic', 'upgrade', 'head'],
    capture_output=True,
    text=True
)

# Write output to file for debugging
with open('migration_output.txt', 'w', encoding='utf-8') as f:
    f.write(f"STDOUT:\n{result.stdout}\n\n")
    f.write(f"STDERR:\n{result.stderr}\n\n")
    f.write(f"Return code: {result.returncode}\n")

print("STDOUT:", result.stdout)
print("STDERR:", result.stderr)
print("Return code:", result.returncode)
