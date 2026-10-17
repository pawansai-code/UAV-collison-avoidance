#!/usr/bin/env bash
# ==============================================================================
# build_karna_perception.sh
# ==============================================================================
# Purpose:
#   Builds the 'karna_perception' ROS 2 package and its workspace dependencies
#   using the ROS 2 build tool (colcon).
#
# Prerequisites:
#   - ROS 2 Jazzy installed (/opt/ros/jazzy).
#   - Python virtual environment created and populated via:
#     ./scripts/setup_karna_perception.sh
#
# What this script does:
#   1. Validates prerequisites (ROS 2 installation, virtualenv, source code).
#   2. Sources the underlying ROS 2 installation.
#   3. Activates the perception virtual environment (for Python toolchains & libs).
#   4. Ensures runtime safety by exporting YOLO_AUTOINSTALL=false.
#   5. Runs 'rosdep' to install any missing ROS system/package dependencies.
#   6. Builds only karna_perception and upstream workspace dependencies
#      using 'colcon build' with '--symlink-install'.
#   7. Sources the built workspace overlay and prints execution instructions.
#
# Usage:
#   ./scripts/build_karna_perception.sh
#
# Configurable Environment Variables:
#   ROS_DISTRO   - ROS 2 distribution (default: "jazzy")
#   WORKSPACE    - Path to the ROS 2 workspace (default: "$PROJECT_ROOT/ros2_ws")
#   VENV_PATH    - Path to the Python virtual environment (default: "$HOME/venvs/karna-perception")
# ==============================================================================

# Enable strict shell error handling:
#   -E: ERR trap inherited by functions and subshells.
#   -e: Exit immediately if any command exits with a non-zero status.
#   -u: Treat unset variables and parameters as errors.
#   -o pipefail: Fail pipelines if any component fails.
set -Eeuo pipefail

# ------------------------------------------------------------------------------
# 1. Path Resolution & Base Configuration
# ------------------------------------------------------------------------------
# Derive paths dynamically from this script's location so that it works
# across any workstation or clone directory.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"

# Overridable environment configuration
ROS_DISTRO="${ROS_DISTRO:-jazzy}"
WORKSPACE="${WORKSPACE:-$PROJECT_ROOT/ros2_ws}"
VENV_PATH="${VENV_PATH:-$HOME/venvs/karna-perception}"

# ------------------------------------------------------------------------------
# 2. Logging Helpers
# ------------------------------------------------------------------------------
log() {
    printf '\n\033[1;32m[build]\033[0m %s\n' "$*"
}

fail() {
    printf '\n\033[1;31m[build] ERROR:\033[0m %s\n' "$*" >&2
    exit 1
}

# ------------------------------------------------------------------------------
# 3. Environment & Prerequisite Validation
# ------------------------------------------------------------------------------
# A. Validate ROS 2 distribution setup script
[[ -f "/opt/ros/$ROS_DISTRO/setup.bash" ]] || \
    fail "ROS 2 setup script not found at '/opt/ros/$ROS_DISTRO/setup.bash'. Please install ROS 2 $ROS_DISTRO first."

# B. Validate Python virtual environment
[[ -x "$VENV_PATH/bin/python" ]] || \
    fail "Python virtual environment not found at '$VENV_PATH'. Please run ./scripts/setup_karna_perception.sh first."

# C. Validate source package presence in workspace
[[ -d "$WORKSPACE/src/karna_perception" ]] || \
    fail "karna_perception package not found in '$WORKSPACE/src'."

# ------------------------------------------------------------------------------
# 4. Environment Activation
# ------------------------------------------------------------------------------
# Source base ROS 2 environment so colcon, ament, and core ROS messages are on PATH/PYTHONPATH.
# Note: set +u is needed because ROS 2 ament setup scripts check unbound variables.
log "Sourcing base ROS 2 environment (/opt/ros/$ROS_DISTRO)..."
set +u
# shellcheck disable=SC1090
source "/opt/ros/$ROS_DISTRO/setup.bash"

# Activate the dedicated Python virtual environment created by setup_karna_perception.sh.
log "Activating virtual environment ($VENV_PATH)..."
# shellcheck disable=SC1090
source "$VENV_PATH/bin/activate"
set -u

# Prevent Ultralytics YOLO from auto-installing or updating packages during build or run.
export YOLO_AUTOINSTALL=false

# ------------------------------------------------------------------------------
# 5. Dependency Resolution with rosdep
# ------------------------------------------------------------------------------
cd "$WORKSPACE"

log "Checking and installing ROS package dependencies via rosdep..."
if command -v rosdep >/dev/null 2>&1; then
    # --from-paths src: scan all package.xml files in the workspace src directory
    # --ignore-src: ignore dependencies that are satisfied within the workspace itself
    # --rosdistro: target ROS release (jazzy)
    # -r: continue resolving even in the presence of minor errors
    # -y: automatically confirm and accept APT installation prompts
    rosdep install \
        --from-paths src \
        --ignore-src \
        --rosdistro "$ROS_DISTRO" \
        -r -y || log "rosdep completed with non-critical warnings."
else
    log "Notice: rosdep is not installed or not in PATH; skipping automated rosdep resolution."
fi

# ------------------------------------------------------------------------------
# 6. Building with Colcon
# ------------------------------------------------------------------------------
# We deliberately use:
#   --packages-up-to karna_perception:
#       Only builds 'karna_perception' and packages it depends on (e.g. karna_interfaces),
#       avoiding slow or unwanted rebuilds of other packages in ros2_ws.
#   --symlink-install:
#       Symlinks Python files and resource directories to install/ instead of copying them.
#       This allows immediate reflection of changes to Python scripts and configs without
#       requiring a rebuild after every edit.
# We invoke colcon via 'python -m colcon build' (using the activated virtualenv Python)
# so setuptools stamps the virtualenv Python interpreter into the shebang of generated
# executables (e.g. install/.../lib/karna_perception/yolo_detection), ensuring 'ros2 run'
# has access to PyTorch and all virtualenv packages.
python -m colcon build \
    --packages-up-to karna_perception \
    --symlink-install

# ------------------------------------------------------------------------------
# 7. Sourcing the Built Workspace Overlay
# ------------------------------------------------------------------------------
log "Sourcing the workspace overlay ($WORKSPACE/install/setup.bash)..."
set +u
# shellcheck disable=SC1090
source "$WORKSPACE/install/setup.bash"
set -u

log "Build completed successfully!"

# ------------------------------------------------------------------------------
# 8. Execution Instructions & Next Steps
# ------------------------------------------------------------------------------
cat <<EOF

================================================================================
Run the YOLO Perception Node
================================================================================

To run the node in your current terminal:

  source /opt/ros/$ROS_DISTRO/setup.bash
  source "$VENV_PATH/bin/activate"
  source "$WORKSPACE/install/setup.bash"
  export YOLO_AUTOINSTALL=false

  # Default (standalone / root namespace)
  ros2 run karna_perception yolo_detection

  # Multi-drone / Namespaced instance (e.g. drone 1)
  ros2 run karna_perception yolo_detection --ros-args -r __ns:=/karna_01

================================================================================
EOF
