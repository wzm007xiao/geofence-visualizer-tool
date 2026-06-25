from pathlib import Path
import os
import subprocess
import sys
import venv


ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
SERVER = ROOT / "tools" / "geofence-visualizer-server.py"


def venv_python():
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def run(cmd):
    print(" ".join(str(part) for part in cmd))
    subprocess.check_call([str(part) for part in cmd], cwd=str(ROOT))


def has_shapely(python):
    try:
        subprocess.check_call(
            [str(python), "-c", "import shapely"],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except subprocess.CalledProcessError:
        return False


def main():
    if sys.version_info < (3, 9):
        print("Python 3.9 or later is required.")
        print("Download Python: https://www.python.org/downloads/")
        return 1

    if not SERVER.exists():
        print("Missing server file: tools/geofence-visualizer-server.py")
        return 1

    if not REQUIREMENTS.exists():
        print("Missing requirements.txt")
        return 1

    if not VENV.exists():
        print("First run: creating local Python environment...")
        venv.EnvBuilder(with_pip=True).create(VENV)

    python = venv_python()
    if not python.exists():
        print("Failed to create local Python environment. Delete .venv and try again.")
        return 1

    if not has_shapely(python):
        print("Installing geometry dependency: Shapely...")
        try:
            run([python, "-m", "pip", "install", "-r", REQUIREMENTS])
        except subprocess.CalledProcessError:
            print("")
            print("Dependency installation failed. Check the network, or run manually:")
            print(f"{python} -m pip install -r requirements.txt")
            return 1

    print("Starting Geofence Visualizer...")
    print("Keep this window open while using the tool. Closing it stops the service.")
    try:
        return subprocess.call([str(python), str(SERVER)], cwd=str(ROOT))
    except KeyboardInterrupt:
        print("")
        print("Stopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
