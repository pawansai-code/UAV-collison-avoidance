#!/usr/bin/env bash
# ==============================================================================
# setup_karna_perception.sh
# ==============================================================================
# Purpose:
#   Sets up the runtime and development environment for the 'karna_perception'
#   ROS 2 package (YOLOv8/v11/v26 object detection and Re-ID tracking for drones).
#
# What this script does:
#   1. Validates the environment and locates configuration / requirement files.
#   2. Installs required system packages via APT (ROS 2 Jazzy, build tools, etc.).
#   3. Creates a Python virtual environment with '--system-site-packages'
#      (enabling PyPI packages to coexist with ROS 2 Jazzy's system rclpy).
#   4. Installs pinned Python dependencies (NumPy, Ultralytics, OpenCV, ONNX).
#   5. Configures 'YOLO_AUTOINSTALL=false' to maintain deterministic environments.
#   6. Runs sanity checks (import verifications & pip dependency check).
#
# Target Environment:
#   - OS: Ubuntu 24.04 LTS (Noble Numbat)
#   - ROS Distribution: ROS 2 Jazzy Jalisco
#   - Python: 3.12 (system default for Ubuntu 24.04)
#
# Usage:
#   ./scripts/setup_karna_perception.sh
#
# Configurable Environment Variables:
#   ROS_DISTRO   - ROS 2 distribution name (default: "jazzy")
#   WORKSPACE    - Path to the ROS 2 workspace (default: "$PROJECT_ROOT/ros2_ws")
#   VENV_PATH    - Path for the Python virtualenv (default: "$HOME/venvs/karna-perception")
#   REQ_FILE     - Explicit path to requirements file (default: auto-detected)
# ==============================================================================

# Enable strict error handling:
#   -E: ERR trap is inherited by shell functions and subshells.
#   -e: Exit immediately if a command exits with a non-zero status.
#   -u: Treat unset variables and parameters as an error when expanding.
#   -o pipefail: Pipeline return status is that of the last failing command.
set -Eeuo pipefail

# ------------------------------------------------------------------------------
# 1. Path Resolution & Base Configuration
# ------------------------------------------------------------------------------
# Resolve absolute paths based on the script's actual directory location.
# This makes the script portable regardless of where it is executed from.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"

# Overridable environment configuration defaults
ROS_DISTRO="${ROS_DISTRO:-jazzy}"
WORKSPACE="${WORKSPACE:-$PROJECT_ROOT/ros2_ws}"
VENV_PATH="${VENV_PATH:-$HOME/venvs/karna-perception}"

# ------------------------------------------------------------------------------
# 2. Logging Helpers
# ------------------------------------------------------------------------------
log() {
    printf '\n\033[1;34m[setup]\033[0m %s\n' "$*"
}

fail() {
    printf '\n\033[1;31m[setup] ERROR:\033[0m %s\n' "$*" >&2
    exit 1
}

# ------------------------------------------------------------------------------
# 3. Dynamic Requirements File Detection
# ------------------------------------------------------------------------------
# This function automatically searches for standard requirement files across
# typical repository locations (scripts/, project root, requirements/ dir,
# or the package directory itself). It supports:
#   - Explicit override via REQ_FILE environment variable
#   - requirements-karna-perception.txt
#   - requirements.txt
#   - requirement.txt
find_requirements_file() {
    # Check if REQ_FILE is explicitly provided and valid
    if [[ -n "${REQ_FILE:-}" ]]; then
        if [[ -f "$REQ_FILE" ]]; then
            printf '%s' "$REQ_FILE"
            return 0
        else
            fail "Explicitly specified REQ_FILE not found: $REQ_FILE"
        fi
    fi

    # Candidate file names to look for (in priority order)
    local candidate_names=(
        "requirements-karna-perception.txt"
        "requirements.txt"
        "requirement.txt"
    )

    # Candidate search directories (in priority order)
    local candidate_dirs=(
        "$SCRIPT_DIR/requirements"
        "$SCRIPT_DIR/config"
        "$SCRIPT_DIR"
        "$PROJECT_ROOT/requirements"
        "$PROJECT_ROOT/config"
        "$PROJECT_ROOT"
        "$WORKSPACE/src/karna_perception"
        "$WORKSPACE/src/karna_perception/config"
    )

    for dir in "${candidate_dirs[@]}"; do
        for name in "${candidate_names[@]}"; do
            local candidate="$dir/$name"
            if [[ -f "$candidate" ]]; then
                printf '%s' "$candidate"
                return 0
            fi
        done
    done

    return 1
}

log "Detecting Python requirements file..."
if REQ_FILE="$(find_requirements_file)"; then
    log "Detected requirements file: $REQ_FILE"
else
    fail "Could not find any requirement file (checked 'requirements-karna-perception.txt', 'requirements.txt', 'requirement.txt'). Please provide REQ_FILE=/path/to/requirements.txt"
fi

# ------------------------------------------------------------------------------
# 4. Workspace & Package Validation
# ------------------------------------------------------------------------------
# Ensure the karna_perception ROS package source exists in the workspace.
[[ -d "$WORKSPACE/src/karna_perception" ]] || \
    fail "karna_perception package directory not found in $WORKSPACE/src"

# ------------------------------------------------------------------------------
# 5. System Package Installation (APT)
# ------------------------------------------------------------------------------
# Ensure ROS 2 base and essential developer tools are installed on Ubuntu.
if [[ ! -f "/opt/ros/$ROS_DISTRO/setup.bash" ]]; then
    log "ROS 2 $ROS_DISTRO not detected. Installing base packages and prerequisites..."

    sudo apt-get update
    sudo apt-get install -y \
        "ros-$ROS_DISTRO-ros-base" \
        "ros-$ROS_DISTRO-sensor-msgs" \
        python3-venv \
        python3-pip \
        python3-colcon-common-extensions \
        python3-rosdep \
        build-essential
else
    log "ROS 2 $ROS_DISTRO installation verified at /opt/ros/$ROS_DISTRO."
fi

# Double check that ROS setup file exists after installation
[[ -f "/opt/ros/$ROS_DISTRO/setup.bash" ]] || \
    fail "ROS setup file is missing at /opt/ros/$ROS_DISTRO/setup.bash."

# Install required build and runtime system packages
log "Ensuring system packages and build tools are up to date..."
sudo apt-get update
sudo apt-get install -y \
    "ros-$ROS_DISTRO-sensor-msgs" \
    python3-venv \
    python3-pip \
    python3-colcon-common-extensions \
    python3-rosdep \
    build-essential

# ------------------------------------------------------------------------------
# 6. Python Virtual Environment Setup (--system-site-packages)
# ------------------------------------------------------------------------------
# NOTE: Why '--system-site-packages' is required:
# ROS 2 Jazzy installs 'rclpy' and C-extension message bindings into system
# site-packages (/opt/ros/jazzy/lib/python3.12/site-packages). By using
# '--system-site-packages', our dedicated virtualenv can import system ROS 2
# modules while still letting pip manage user-level libraries (e.g. Ultralytics).
if [[ ! -x "$VENV_PATH/bin/python" ]]; then
    log "Creating virtual environment with --system-site-packages: $VENV_PATH"
    mkdir -p "$(dirname "$VENV_PATH")"

    /usr/bin/python3 -m venv \
        --system-site-packages \
        "$VENV_PATH"
else
    log "Found existing virtual environment: $VENV_PATH"
fi

# By default, Python's venv module creates activate scripts with non-executable
# permissions (0644, -rw-r--r--), causing 'bash: .../activate: Permission denied'
# if a user attempts to execute it directly.
# 1. Grant execute permissions (+x) across the virtual environment's activation scripts.
chmod +x "$VENV_PATH"/bin/activate* 2>/dev/null || true

# 2. Add direct-execution handling: Python's activate script is designed to be sourced.
# If invoked directly (e.g. ~/venvs/.../bin/activate), standard bash creates a subshell,
# sets variables in that subshell, and exits without activating the caller's session.
# We inject a guard at the top so that direct execution informs the user and cleanly
# launches an activated subshell (when run interactively) rather than silently doing nothing.
if [[ -f "$VENV_PATH/bin/activate" ]] && ! grep -q 'BASH_SOURCE' "$VENV_PATH/bin/activate"; then
    cat << 'INJECT_ACTIVATE' | cat - "$VENV_PATH/bin/activate" > "$VENV_PATH/bin/activate.tmp" && mv "$VENV_PATH/bin/activate.tmp" "$VENV_PATH/bin/activate"
#!/usr/bin/env bash
if [ -n "${BASH_SOURCE[0]:-}" ] && [ "${BASH_SOURCE[0]}" = "$0" ]; then
    echo "[karna-perception] Notice: Virtualenv was executed directly instead of sourced."
    echo "  To activate in your current terminal session: source \"$0\""
    if [ -t 0 ]; then
        echo "  Launching a subshell with this virtual environment active (type 'exit' to return)..."
        exec "${SHELL:-bash}" --init-file <(printf 'source "%s"\n' "$0")
    else
        exit 0
    fi
fi
INJECT_ACTIVATE
    chmod +x "$VENV_PATH"/bin/activate* 2>/dev/null || true
fi

# ------------------------------------------------------------------------------
# 7. Environment Activation & Python Dependency Installation
# ------------------------------------------------------------------------------
log "Activating environments..."
# Temporarily disable 'set -u' (nounset) while sourcing ROS 2 and venv scripts.
# ROS 2 ament setup scripts (and Python venv scripts) check variables that may
# be unset (such as AMENT_TRACE_SETUP_FILES) which causes bash to abort under 'set -u'.
set +u
# shellcheck disable=SC1090
source "/opt/ros/$ROS_DISTRO/setup.bash"
# shellcheck disable=SC1090
source "$VENV_PATH/bin/activate"
set -u

log "Upgrading pip..."
python -m pip install --upgrade pip

log "Installing Python dependencies from: $REQ_FILE"
python -m pip install -r "$REQ_FILE"

# Pin setuptools==79.0.1 to avoid breaking colcon-core / ament_python.
# (Setuptools 80+ removed or modified deprecated distutils behaviors).
log "Enforcing colcon-compatible setuptools (v79.0.1)..."
python -m pip install "setuptools==79.0.1"

# ------------------------------------------------------------------------------
# 7.1. Hardware-Aware Automated PyTorch Installation
# ------------------------------------------------------------------------------
# 'karna_perception' requires PyTorch ('torch' and 'torchvision').
# Because PyTorch wheels differ significantly between CPU-only and GPU targets,
# this routine automatically inspects the system hardware and driver versions
# to select the matching PyTorch index (CPU vs CUDA 11.8/12.1/12.4).
#
# Configurable overrides:
#   AUTO_INSTALL_TORCH=false  - Skip automatic installation
#   TORCH_INDEX_URL=...       - Custom pip index URL
if [[ "${AUTO_INSTALL_TORCH:-true}" == "true" ]]; then
    if python -c "import torch" >/dev/null 2>&1; then
        log "PyTorch is already installed ($(python -c 'import torch; print(torch.__version__)'))."
    else
        log "PyTorch not found. Auto-detecting system hardware..."

        detect_torch_index_url() {
            # If user explicitly supplied custom index URL, use it directly
            if [[ -n "${TORCH_INDEX_URL:-}" ]]; then
                printf '%s' "$TORCH_INDEX_URL"
                return 0
            fi

            local arch
            arch="$(uname -m)"

            # Check for NVIDIA GPU and working nvidia-smi
            if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
                local gpu_name
                gpu_name="$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -n 1 || echo "NVIDIA GPU")"
                local cuda_version
                cuda_version="$(nvidia-smi | grep -o 'CUDA Version: [0-9]*\.[0-9]*' | awk '{print $3}' || true)"
                local cuda_major="${cuda_version%%.*}"
                local cuda_minor="${cuda_version#*.}"

                log "Detected NVIDIA GPU: $gpu_name (Driver CUDA $cuda_version, $arch)"

                # Map CUDA driver version to compatible PyTorch wheel index
                if [[ -n "$cuda_major" ]] && { [[ "$cuda_major" -ge 13 ]] || { [[ "$cuda_major" -ge 12 ]] && [[ "$cuda_minor" -ge 4 ]]; }; }; then
                    printf '%s' "https://download.pytorch.org/whl/cu124"
                elif [[ -n "$cuda_major" ]] && [[ "$cuda_major" -ge 12 ]] && [[ "$cuda_minor" -ge 1 ]]; then
                    printf '%s' "https://download.pytorch.org/whl/cu121"
                elif [[ -n "$cuda_major" ]] && [[ "$cuda_major" -eq 11 ]] && [[ "$cuda_minor" -ge 8 ]]; then
                    printf '%s' "https://download.pytorch.org/whl/cu118"
                else
                    printf '%s' "https://download.pytorch.org/whl/cu121"
                fi
            else
                log "No NVIDIA GPU detected on this system. Selecting optimized CPU wheels ($arch)."
                printf '%s' "https://download.pytorch.org/whl/cpu"
            fi
        }

        CHOSEN_TORCH_INDEX="$(detect_torch_index_url)"
        log "Installing torch & torchvision via index: $CHOSEN_TORCH_INDEX"
        python -m pip install torch torchvision --index-url "$CHOSEN_TORCH_INDEX"
    fi
else
    log "AUTO_INSTALL_TORCH=false: skipping automatic PyTorch installation."
fi

# ------------------------------------------------------------------------------
# 8. Prevent Ultralytics Runtime Side-Effects
# ------------------------------------------------------------------------------
# Ultralytics checks for certain optional packages (e.g. OpenCV, Lap) and
# attempts an automatic pip install at runtime if YOLO_AUTOINSTALL is true.
# In a robotics or containerized environment, this can cause race conditions,
# permission errors, or unexpected downloads during flight operations.
if ! grep -q 'YOLO_AUTOINSTALL' "$VENV_PATH/bin/activate"; then
    log "Configuring YOLO_AUTOINSTALL=false in virtual environment activation script..."
    printf '\n# Disable Ultralytics automatic package installation at runtime\nexport YOLO_AUTOINSTALL=false\n' \
        >> "$VENV_PATH/bin/activate"
fi
export YOLO_AUTOINSTALL=false

# ------------------------------------------------------------------------------
# 9. Health & Smoke Test (Imports & Consistency)
# ------------------------------------------------------------------------------
log "Testing Python and ROS package imports..."

python - <<'PY'
import sys
print("  Python executable :", sys.executable)

# 1. ROS 2 Core
try:
    import rclpy
    from sensor_msgs.msg import Image
    print("  ROS 2 (rclpy)     : OK")
except ImportError as e:
    print(f"  ROS 2 (rclpy)     : FAILED ({e})")
    sys.exit(1)

# 2. Vision & ML Stack
import numpy
import cv2
import yaml
import onnx
import onnxruntime
import ultralytics

print(f"  NumPy             : {numpy.__version__}")
print(f"  OpenCV            : {cv2.__version__}")
print(f"  PyYAML            : {yaml.__version__}")
print(f"  ONNX              : {onnx.__version__}")
print(f"  ONNX Runtime      : {onnxruntime.__version__}")
print(f"  Ultralytics       : {ultralytics.__version__}")

# 3. PyTorch & Hardware Acceleration Check
try:
    import torch
    import torchvision
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        cuda_status = f"CUDA Active ({gpu_name})"
    else:
        cuda_status = "CPU only (No NVIDIA CUDA GPU active)"
    print(f"  PyTorch           : {torch.__version__} [{cuda_status}]")
    print(f"  Torchvision       : {torchvision.__version__}")
except ImportError as e:
    print(f"  PyTorch           : FAILED ({e})")
    sys.exit(1)
PY

log "Running pip check for dependency conflicts..."
python -m pip check || \
    fail "Dependency conflicts detected in $VENV_PATH. Please resolve before proceeding."

log "Environment setup completed successfully!"

# ------------------------------------------------------------------------------
# 10. Summary and Next Steps
# ------------------------------------------------------------------------------
cat <<EOF

================================================================================
Setup Summary:
  - Workspace     : $WORKSPACE
  - Virtual Env   : $VENV_PATH
  - Requirements  : $REQ_FILE
  - ROS Distro    : $ROS_DISTRO
  - PyTorch       : Configured automatically for this machine
================================================================================

Next Steps:
  Build the ROS 2 package:

    WORKSPACE="$WORKSPACE" VENV_PATH="$VENV_PATH" \\
      "$SCRIPT_DIR/build_karna_perception.sh"

EOF
