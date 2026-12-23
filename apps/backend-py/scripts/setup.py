#!/usr/bin/env python3
"""
Cross-platform setup script for RAG-404.

Automates environment setup on Linux, Windows, and macOS:
  - Detects OS and architecture
  - Creates Python virtual environment
  - Installs dependencies
  - Sets up directory structure
  - Validates Ollama installation
  - Reports system readiness

Usage:
    python scripts/setup.py              # Full setup
    python scripts/setup.py --check      # Check-only (no changes)
    python scripts/setup.py --skip-venv  # Skip venv creation
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

# Python project and repository roots are different after the move.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parents[1]
VENV_DIR = BACKEND_ROOT / ".venv"
REQUIREMENTS = BACKEND_ROOT / "requirements.txt"

# Minimum versions
MIN_PYTHON = (3, 10)
MIN_PIP = (23, 0)


def colored(text: str, color: str) -> str:
    """
    Simple ANSI color wrapper. Falls back to plain text on Windows cmd.

    Args:
        text: The text to colorize.
        color: Color name (green, red, yellow, cyan, bold).

    Returns:
        The text wrapped with ANSI color codes, or plain text on unsupported terminals.
    """
    colors = {"green": "\033[92m", "red": "\033[91m", "yellow": "\033[93m", "cyan": "\033[96m", "bold": "\033[1m"}
    reset = "\033[0m"
    if os.name == "nt" and "WT_SESSION" not in os.environ and "TERM_PROGRAM" not in os.environ:
        return text
    return f"{colors.get(color, '')}{text}{reset}"


def ok(msg: str) -> str:
    return colored(f"  [OK] {msg}", "green")


def fail(msg: str) -> str:
    return colored(f"  [FAIL] {msg}", "red")


def warn(msg: str) -> str:
    return colored(f"  [WARN] {msg}", "yellow")


def info(msg: str) -> str:
    return colored(f"  [INFO] {msg}", "cyan")


def header(title: str):
    print(f"\n{'=' * 60}")
    print(colored(f"  {title}", "bold"))
    print(f"{'=' * 60}")


def section(title: str):
    print(colored(f"\n--- {title} ---", "bold"))


# ─── System Detection ───────────────────────────────────────────


def detect_system() -> dict:
    """
    Detect OS, architecture, and available tools.

    Returns:
        Dict containing system information including os, arch, python version, and WSL status.
    """
    system = {
        "os": platform.system(),
        "os_version": platform.version(),
        "arch": platform.machine(),
        "python_version": sys.version_info[:3],
        "python_path": sys.executable,
        "is_wsl": False,
    }

    # WSL detection
    if system["os"] == "Linux":
        try:
            with open("/proc/version") as f:
                if "microsoft" in f.read().lower():
                    system["is_wsl"] = True
        except FileNotFoundError:
            pass

    return system


def check_python(system: dict) -> bool:
    """
    Verify Python version meets minimum requirements.

    Args:
        system: Dict containing system information from detect_system().

    Returns:
        True if Python version meets minimum requirements, False otherwise.
    """
    version = system["python_version"]
    version_str = f"{version[0]}.{version[1]}.{version[2]}"

    if version >= MIN_PYTHON:
        print(ok(f"Python {version_str} ({system['python_path']})"))
        return True
    else:
        print(fail(f"Python {version_str} — need {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+"))
        return False


def check_pip() -> bool:
    """
    Verify pip is available and recent enough.

    Returns:
        True if pip is available and functional, False otherwise.
    """
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "--version"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode == 0:
            version_str = result.stdout.split()[1]
            major, minor = int(version_str.split(".")[0]), int(version_str.split(".")[1])
            if (major, minor) >= MIN_PIP:
                print(ok(f"pip {version_str}"))
            else:
                print(warn(f"pip {version_str} — consider upgrading (pip install --upgrade pip)"))
            return True
        else:
            print(fail("pip not functional"))
            return False
    except Exception as e:
        print(fail(f"pip check failed: {e}"))
        return False


def check_cpp_compiler(system: dict) -> bool:
    """
    Check for C++ compiler needed by llama-cpp-python.

    Args:
        system: Dict containing system information from detect_system().

    Returns:
        True if a C++ compiler is found, False otherwise.
    """
    compilers = []
    if system["os"] == "Windows":
        compilers = ["cl", "gcc", "g++"]
    elif system["os"] == "Darwin":
        compilers = ["clang++", "g++"]
    else:
        compilers = ["g++", "clang++"]

    for compiler in compilers:
        if shutil.which(compiler):
            print(ok(f"C++ compiler: {compiler}"))
            return True

    if system["os"] == "Windows":
        print(warn("No C++ compiler found — install Visual Studio Build Tools"))
        print(info("  https://visualstudio.microsoft.com/visual-cpp-build-tools/"))
    elif system["os"] == "Darwin":
        print(warn("No C++ compiler found — install Xcode CLI tools:"))
        print(info("  xcode-select --install"))
    else:
        print(warn("No C++ compiler found — install build-essential:"))
        print(info("  sudo apt-get install build-essential cmake"))

    return False


def check_cmake() -> bool:
    """
    Check for CMake (needed by llama-cpp-python).

    Returns:
        True if CMake is found, False otherwise.
    """
    if shutil.which("cmake"):
        try:
            result = subprocess.run(["cmake", "--version"], capture_output=True, text=True, timeout=10)
            version_line = result.stdout.split("\n")[0]
            print(ok(f"CMake: {version_line}"))
            return True
        except Exception:
            print(ok("CMake: found"))
            return True
    else:
        print(warn("CMake not found — needed for llama-cpp-python compilation"))
        return False


def check_git() -> bool:
    """
    Check for git.

    Returns:
        True if git is found, False otherwise.
    """
    if shutil.which("git"):
        print(ok("git: found"))
        return True
    else:
        print(warn("git not found — recommended for version control"))
        return False


def check_ollama() -> bool:
    """
    Check if Ollama is installed and running.

    Returns:
        True if Ollama is installed and responding, False otherwise.
    """
    if not shutil.which("ollama"):
        print(warn("Ollama not installed — download from https://ollama.ai"))
        return False

    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            model_count = max(0, len(lines) - 1)  # subtract header
            print(ok(f"Ollama: running, {model_count} models installed"))
            if model_count > 0:
                for line in lines[1:6]:  # show up to 5 models
                    name = line.split()[0] if line.split() else line
                    print(info(f"  {name}"))
            return True
        else:
            print(warn("Ollama installed but not running — start with: ollama serve"))
            return False
    except subprocess.TimeoutExpired:
        print(warn("Ollama installed but not responding"))
        return False
    except Exception as e:
        print(warn(f"Ollama check failed: {e}"))
        return False


def check_system_resources():
    """
    Report available system resources.
    """
    try:
        import psutil

        mem = psutil.virtual_memory()
        total_gb = mem.total / (1024**3)
        available_gb = mem.available / (1024**3)
        print(ok(f"RAM: {total_gb:.1f} GB total, {available_gb:.1f} GB available"))
        print(ok(f"CPU cores: {psutil.cpu_count(logical=True)}"))

        if total_gb < 8:
            print(warn("Less than 8 GB RAM — small models only (Q4 quantized)"))
        elif total_gb < 16:
            print(info("8-16 GB RAM — most 7B models will work well"))
        else:
            print(info("16+ GB RAM — can run larger models (13B+)"))
    except ImportError:
        print(warn("psutil not installed — skipping resource check"))


def check_mlflow() -> bool:
    """
    Check if the shared MLflow tracking server is reachable.

    Reads the tracking URI from .env or config, then attempts
    a lightweight API call to verify connectivity.

    Returns:
        True if MLflow server is reachable, False otherwise.
    """
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")

    # Also check .env file if not in environment
    if tracking_uri == "http://localhost:5000":
        env_file = PROJECT_ROOT / ".env"
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if line.startswith("MLFLOW_TRACKING_URI="):
                    tracking_uri = line.split("=", 1)[1].strip()
                    break

    try:
        import urllib.request

        url = f"{tracking_uri}/api/2.0/mlflow/experiments/search?max_results=1"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            if resp.status == 200:
                print(ok(f"MLflow: reachable at {tracking_uri}"))
                return True
            else:
                print(warn(f"MLflow: unexpected status {resp.status} from {tracking_uri}"))
                return False
    except ImportError:
        print(info("mlflow package not installed — skipping MLflow check"))
        return False
    except Exception:
        print(info(f"MLflow: not reachable at {tracking_uri} (optional — tracking disabled)"))
        return False


def check_evaluation() -> None:
    """
    Check availability of evaluation judge backend packages.

    Reports which judge SDKs are installed. The evaluation pipeline
    works with Ollama alone — cloud SDKs are optional.
    """
    backends = []

    try:
        import ollama  # noqa: F401

        backends.append("ollama (local)")
    except ImportError:
        pass

    try:
        import google.genai  # noqa: F401

        backends.append("gemini (cloud — google-genai)")
    except ImportError:
        pass

    try:
        import anthropic  # noqa: F401

        backends.append("anthropic (cloud)")
    except ImportError:
        pass

    if backends:
        print(ok(f"Evaluation judges: {', '.join(backends)}"))
    else:
        print(warn("No evaluation judge packages found"))


def check_security() -> None:
    """
    Check security hardening configuration status.

    Reports whether the 4-layer defense is enabled and whether
    the audit log directory exists.
    """
    config_path = BACKEND_ROOT / "config" / "model_config.yaml"
    if not config_path.exists():
        print(info("Security config: no model_config.yaml found — using defaults"))
        return

    try:
        import yaml

        with open(config_path) as f:
            config = yaml.safe_load(f)
        security = config.get("security", {})
        if security.get("enabled", True):
            layers = []
            if security.get("ingestion", {}).get("strip_html", True):
                layers.append("ingestion")
            if security.get("retrieval", {}).get("sanitize_context", True):
                layers.append("retrieval")
            if security.get("context_assembly", {}).get("delimiter_tags", True):
                layers.append("context")
            if security.get("output", {}).get("validate_response", True):
                layers.append("output")
            print(ok(f"Security: {len(layers)} layers active ({', '.join(layers)})"))
        else:
            print(warn("Security: disabled in config"))
    except Exception:
        print(info("Security config: could not read — using defaults"))


def check_gpu():
    """
    Check for GPU availability.
    """
    # NVIDIA
    if shutil.which("nvidia-smi"):
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0 and result.stdout.strip():
                print(ok(f"NVIDIA GPU: {result.stdout.strip()}"))
                return
        except Exception:
            pass

    # Apple Silicon
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        print(ok("Apple Silicon detected — Metal acceleration available"))
        return

    print(info("No GPU detected — CPU-only mode (still functional, slower inference)"))


# ─── Full Setup Actions ──────────────────────────────────────────


def install_ollama(system: dict) -> bool:
    """
    Install Ollama on Linux/WSL if not already present.

    Args:
        system: Dict containing system information from detect_system().

    Returns:
        True if Ollama is installed (or was already), False otherwise.
    """
    if shutil.which("ollama"):
        print(ok("Ollama already installed"))
        return True

    if system["os"] != "Linux":
        print(warn("Ollama auto-install only supported on Linux/WSL"))
        print(info("Download manually from https://ollama.ai"))
        return False

    print(info("Installing Ollama..."))
    # Ollama install script requires zstd on some systems
    subprocess.run(
        ["sudo", "apt-get", "install", "-y", "zstd"],
        capture_output=True,
        timeout=60,
    )

    try:
        result = subprocess.run(
            ["bash", "-c", "curl -fsSL https://ollama.com/install.sh | sh"],
            timeout=300,
        )
        if result.returncode == 0 and shutil.which("ollama"):
            print(ok("Ollama installed successfully"))
            return True
        else:
            print(fail("Ollama installation failed"))
            return False
    except subprocess.TimeoutExpired:
        print(fail("Ollama installation timed out (5 min limit)"))
        return False
    except Exception as e:
        print(fail(f"Ollama installation failed: {e}"))
        return False


def pull_ollama_models() -> bool:
    """
    Pull the default Ollama model specified in config/model_config.yaml.

    Reads ollama.default_model from config and pulls it if not already available.

    Returns:
        True if the model is available after this call, False otherwise.
    """
    if not shutil.which("ollama"):
        print(fail("Ollama not installed — skipping model pull"))
        return False

    # Read default model from config
    config_path = BACKEND_ROOT / "config" / "model_config.yaml"
    model_name = "qwen2.5:7b"  # fallback
    if config_path.exists():
        try:
            import yaml

            with open(config_path) as f:
                config = yaml.safe_load(f)
            model_name = config.get("ollama", {}).get("default_model", model_name)
        except Exception:
            print(warn(f"Could not read config — using default model: {model_name}"))

    # Check if already pulled
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0 and model_name in result.stdout:
            print(ok(f"Model already available: {model_name}"))
            return True
    except Exception:
        pass

    # Pull the model
    print(info(f"Pulling Ollama model: {model_name} (this may take several minutes)..."))
    try:
        result = subprocess.run(
            ["ollama", "pull", model_name],
            timeout=600,
        )
        if result.returncode == 0:
            print(ok(f"Model pulled: {model_name}"))
            return True
        else:
            print(fail(f"Failed to pull model: {model_name}"))
            return False
    except subprocess.TimeoutExpired:
        print(fail("Model pull timed out (10 min limit)"))
        return False
    except Exception as e:
        print(fail(f"Model pull failed: {e}"))
        return False


def setup_direnv(system: dict) -> bool:
    """
    Install and configure direnv for auto-activating .venv on cd.

    On Linux/WSL: installs via apt, adds bash hook if missing, and runs direnv allow.

    Args:
        system: Dict containing system information from detect_system().

    Returns:
        True if direnv is configured, False otherwise.
    """
    if system["os"] != "Linux":
        print(info("direnv auto-setup only supported on Linux/WSL — see https://direnv.net"))
        return False

    # Install if missing
    if not shutil.which("direnv"):
        print(info("Installing direnv..."))
        try:
            result = subprocess.run(
                ["sudo", "apt", "install", "-y", "direnv"],
                capture_output=True,
                timeout=60,
            )
            if result.returncode != 0:
                print(warn("Failed to install direnv — install manually: sudo apt install direnv"))
                return False
            print(ok("direnv installed"))
        except Exception as e:
            print(warn(f"direnv installation failed: {e}"))
            return False
    else:
        print(ok("direnv already installed"))

    # Add bash hook if missing
    bashrc = Path.home() / ".bashrc"
    hook_line = 'eval "$(direnv hook bash)"'
    if bashrc.exists():
        content = bashrc.read_text()
        if hook_line not in content:
            with open(bashrc, "a") as f:
                f.write(f"\n# direnv hook (added by rag-404 setup)\n{hook_line}\n")
            print(ok("direnv hook added to ~/.bashrc"))
        else:
            print(ok("direnv hook already in ~/.bashrc"))
    else:
        print(warn("~/.bashrc not found — add direnv hook manually"))

    # Allow direnv for this project
    envrc = PROJECT_ROOT / ".envrc"
    if envrc.exists():
        try:
            subprocess.run(
                ["direnv", "allow", str(PROJECT_ROOT)],
                capture_output=True,
                timeout=10,
            )
            print(ok("direnv allowed for project"))
        except Exception:
            print(warn("Could not run direnv allow — run manually: direnv allow"))

    return True


def configure_gpu(system: dict) -> bool:
    """
    Add OLLAMA_NUM_GPU=99 to .env for WSL/Linux systems with an NVIDIA GPU.

    This forces Ollama to load all model layers onto the GPU, which is critical
    for acceptable inference speed on WSL2.

    Args:
        system: Dict containing system information from detect_system().

    Returns:
        True if GPU config was applied, False if not applicable.
    """
    has_nvidia = shutil.which("nvidia-smi") is not None
    if not has_nvidia:
        print(info("No NVIDIA GPU detected — skipping GPU config"))
        return False

    env_file = PROJECT_ROOT / ".env"
    gpu_line = "OLLAMA_NUM_GPU=99"

    if env_file.exists():
        content = env_file.read_text()
        if "OLLAMA_NUM_GPU" in content:
            print(ok("OLLAMA_NUM_GPU already configured in .env"))
            return True
    else:
        content = ""

    with open(env_file, "a") as f:
        f.write(f"\n# Force all model layers onto GPU (critical for WSL2 performance)\n{gpu_line}\n")
    print(ok("OLLAMA_NUM_GPU=99 added to .env"))
    return True


# ─── Setup Actions ───────────────────────────────────────────────


def create_venv() -> bool:
    """
    Create Python virtual environment.

    Returns:
        True if the venv exists or was created successfully, False otherwise.
    """
    if VENV_DIR.exists():
        print(info(f"Virtual environment already exists at {VENV_DIR.relative_to(PROJECT_ROOT)}"))
        return True

    print(info(f"Creating virtual environment at {VENV_DIR.relative_to(PROJECT_ROOT)}..."))
    try:
        subprocess.run(
            [sys.executable, "-m", "venv", str(VENV_DIR)],
            check=True,
            timeout=60,
        )
        print(ok("Virtual environment created"))
        return True
    except subprocess.CalledProcessError as e:
        print(fail(f"Failed to create venv: {e}"))
        return False


def get_venv_python() -> str:
    """
    Get path to the venv Python executable.

    Returns:
        String path to the Python executable inside the virtual environment.
    """
    if platform.system() == "Windows":
        return str(VENV_DIR / "Scripts" / "python.exe")
    return str(VENV_DIR / "bin" / "python")


def upgrade_pip() -> bool:
    """
    Upgrade pip in the virtual environment.

    Returns:
        True if pip was upgraded successfully, False otherwise.
    """
    venv_python = get_venv_python()
    if not Path(venv_python).exists():
        print(warn("Venv Python not found — skipping pip upgrade"))
        return False

    try:
        subprocess.run(
            [venv_python, "-m", "pip", "install", "--upgrade", "pip"],
            capture_output=True,
            timeout=120,
        )
        print(ok("pip upgraded in venv"))
        return True
    except Exception as e:
        print(warn(f"pip upgrade failed: {e}"))
        return False


def install_dependencies() -> bool:
    """
    Install project dependencies into the virtual environment.

    Returns:
        True if all dependencies were installed successfully, False otherwise.
    """
    venv_python = get_venv_python()
    if not Path(venv_python).exists():
        print(fail("Venv Python not found — run without --skip-venv"))
        return False

    if not REQUIREMENTS.exists():
        print(fail(f"requirements.txt not found at {REQUIREMENTS}"))
        return False

    print(info("Installing dependencies (this may take several minutes)..."))
    try:
        result = subprocess.run(
            [venv_python, "-m", "pip", "install", "-r", str(REQUIREMENTS)],
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode == 0:
            print(ok("All dependencies installed"))
            return True
        else:
            print(fail("Dependency installation failed"))
            # Show last few lines of error
            error_lines = result.stderr.strip().split("\n")[-5:]
            for line in error_lines:
                print(f"    {line}")
            return False
    except subprocess.TimeoutExpired:
        print(fail("Installation timed out (10 min limit)"))
        return False


def create_directories():
    """
    Create required project directories.
    """
    dirs = [
        "models",
        "data/cache",
        "data/embeddings/chroma",
        "data/outputs",
        "data/prompts",
        "data/test_documents",
    ]

    for d in dirs:
        path = PROJECT_ROOT / d
        path.mkdir(parents=True, exist_ok=True)

    print(ok("Project directories created"))


def create_env_file():
    """
    Copy .env.example to .env if it doesn't exist.
    """
    env_file = PROJECT_ROOT / ".env"
    example = PROJECT_ROOT / ".env.example"

    if env_file.exists():
        print(info(".env already exists — skipping"))
        return

    if example.exists():
        shutil.copy(example, env_file)
        print(ok(".env created from .env.example"))
    else:
        print(info("No .env.example found — skipping .env creation"))


def print_activation_instructions(system: dict):
    """
    Print how to activate the virtual environment.

    Args:
        system: Dict containing system information from detect_system().
    """
    section("Next Steps")

    if system["os"] == "Windows":
        activate = "cd apps\\backend-py && .venv\\Scripts\\activate"
    else:
        activate = "cd apps/backend-py && source .venv/bin/activate"

    has_direnv = shutil.which("direnv")

    print("""
  1. Activate the virtual environment, from the repo root:""")

    if has_direnv:
        print(f"""
     {colored("direnv allow", "cyan")}  (recommended — auto-activates on cd)""")
    else:
        print(f"""
     {colored(activate, "cyan")}

     Or install direnv for auto-activation on cd:
     {colored("sudo apt install direnv", "cyan")}  (then add hook to ~/.bashrc)
     See: https://direnv.net/docs/installation.html""")

    print(f"""
  Run steps 2 to 4 inside apps/backend-py, and step 5 in the repo root.

  2. Verify with:
     {colored("python scripts/setup_environment.py", "cyan")}

  3. (Optional) Download test documents:
     {colored("python scripts/download_test_docs.py", "cyan")}

  4. (Optional) Download a model via Ollama:
     {colored("ollama pull llama3.2:1b", "cyan")}

  5. Launch the web app (Linux, macOS or WSL; needs Node 24 and pnpm to build the page):
     {colored("./run.sh", "cyan")}
""")


# ─── Main ────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="RAG-404 environment setup")
    parser.add_argument("--check", action="store_true", help="Check-only mode (no changes)")
    parser.add_argument("--skip-venv", action="store_true", help="Skip virtual environment creation")
    parser.add_argument("--skip-install", action="store_true", help="Skip dependency installation")
    parser.add_argument(
        "--full", action="store_true", help="Full setup: install Ollama, pull models, configure direnv and GPU"
    )
    args = parser.parse_args()

    header("RAG-404 Setup")
    system = detect_system()

    os_label = system["os"]
    if system["is_wsl"]:
        os_label += " (WSL)"
    print(info(f"Platform: {os_label} {system['arch']}"))

    # ── Checks ──
    section("System Checks")
    py_ok = check_python(system)
    if not py_ok:
        print(fail(f"\nPython {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required. Aborting."))
        sys.exit(1)

    check_pip()
    check_git()
    cpp_ok = check_cpp_compiler(system)
    cmake_ok = check_cmake()
    check_gpu()

    section("System Resources")
    check_system_resources()

    section("Ollama")
    check_ollama()

    section("MLflow Tracking")
    check_mlflow()

    section("Evaluation Judges")
    check_evaluation()

    section("Security Hardening")
    check_security()

    if args.check:
        header("Check Complete")
        return

    # ── Setup ──
    section("Environment Setup")

    if not args.skip_venv:
        create_venv()
        upgrade_pip()

    create_directories()
    create_env_file()

    if not args.skip_install:
        if not cpp_ok or not cmake_ok:
            print(warn("Missing C++ compiler or CMake — llama-cpp-python may fail to install"))
            print(info("Other dependencies will still be installed"))
        install_dependencies()

    # ── Full Setup (optional) ──
    if args.full:
        section("Ollama Installation")
        install_ollama(system)

        section("Ollama Models")
        pull_ollama_models()

        section("direnv Configuration")
        setup_direnv(system)

        section("GPU Configuration")
        configure_gpu(system)

    # ── Summary ──
    header("Setup Complete")
    print_activation_instructions(system)


if __name__ == "__main__":
    main()
