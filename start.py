"""
TeleScout — One-command startup script.
Usage: python start.py
"""
import subprocess
import sys
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(ROOT, ".env")
ENV_EXAMPLE = os.path.join(ROOT, ".env.example")
VENV_DIR = os.path.join(ROOT, ".venv")
FRONTEND_DIR = os.path.join(ROOT, "frontend")
NODE_MODULES = os.path.join(FRONTEND_DIR, "node_modules")


def step(msg):
    print(f"\n{'='*50}")
    print(f"  {msg}")
    print(f"{'='*50}")


def check_python_deps():
    """Install Python dependencies if needed."""
    step("Checking Python dependencies...")
    req_file = os.path.join(ROOT, "requirements.txt")
    if not os.path.exists(req_file):
        print("  No requirements.txt found, skipping.")
        return

    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", req_file, "-q"],
            check=True
        )
        print("  ✅ Python dependencies ready.")
    except subprocess.CalledProcessError:
        print("  ⚠️ Some dependencies may have failed. Trying to continue...")


def check_frontend_deps():
    """Install frontend dependencies if needed."""
    if not os.path.exists(NODE_MODULES):
        step("Installing frontend dependencies (first run)...")
        subprocess.run(["npm", "install"], cwd=FRONTEND_DIR, shell=True)
    print("  ✅ Frontend dependencies ready.")


def check_env():
    """Check if .env exists. If not, create from example and prompt user."""
    if os.path.exists(ENV_FILE):
        # Validate it has actual values
        with open(ENV_FILE, 'r') as f:
            content = f.read()
        if 'TELEGRAM_API_ID=' in content:
            lines = content.strip().split('\n')
            for line in lines:
                if line.startswith('TELEGRAM_API_ID=') and len(line.split('=', 1)[1].strip().strip("'\"")) > 0:
                    print("  ✅ .env configured.")
                    return True
    
    step("First-time setup — Configure your credentials")
    print()
    print("  You need API credentials from https://my.telegram.org/apps")
    print()

    api_id = input("  Telegram API ID: ").strip()
    api_hash = input("  Telegram API Hash: ").strip()
    phone = input("  Phone Number (with +country code): ").strip()

    env_content = f"""# Telegram Configuration
TELEGRAM_API_ID='{api_id}'
TELEGRAM_API_HASH='{api_hash}'
PHONE_NUMBER='{phone}'
"""
    with open(ENV_FILE, 'w') as f:
        f.write(env_content)

    print("\n  ✅ .env created! Your credentials are saved locally and gitignored.")
    return True


def start_backend():
    """Start the FastAPI backend server."""
    step("Starting backend server on http://localhost:8000")
    return subprocess.Popen(
        [sys.executable, "-W", "ignore", "-m", "uvicorn", "backend.main:app",
         "--host", "0.0.0.0", "--port", "8000", "--reload"],
        cwd=ROOT
    )


def start_frontend():
    """Start the Vite dev server."""
    step("Starting frontend on http://localhost:5173")
    return subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=FRONTEND_DIR,
        shell=True
    )


def main():
    print(r"""
  ╔════════════════════════════════════════╗
  ║                TeleScout               ║
  ║           Smart Job Pipeline           ║
  ╚════════════════════════════════════════╝
    """)

    # Step 1: Check .env
    check_env()

    # Step 2: Install dependencies
    check_python_deps()
    check_frontend_deps()

    # Step 3: Start servers
    backend = start_backend()
    frontend = start_frontend()

    step("🚀 All systems running!")
    print("  Backend:  http://localhost:8000")
    print("  Frontend: http://localhost:5173")
    print()
    print("  Press Ctrl+C to stop all servers.")
    print()

    try:
        backend.wait()
    except KeyboardInterrupt:
        print("\n  Shutting down...")
        backend.terminate()
        frontend.terminate()
        print("  ✅ Stopped.")


if __name__ == "__main__":
    main()
