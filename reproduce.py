"""Refresh the local Python and SQLite results from the bundled study inputs."""
from pathlib import Path
import shutil, subprocess, sys
root = Path(__file__).resolve().parent
analysis = root / "Python" / "EV_Analysis"
sql = root / "SQL" / "EV_SQL"
if __name__ == "__main__":
    subprocess.run([sys.executable, str(analysis / "run_analysis.py")], check=True)
    shutil.copyfile(analysis / "Results" / "market.sqlite", sql / "input" / "market.sqlite")
    subprocess.run([sys.executable, str(sql / "run_sql.py")], check=True)
