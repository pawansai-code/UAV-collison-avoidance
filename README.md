# Drone Rescue Swarm System

## ROS Bridge Setup
```
sudo apt update
sudo apt install ros-jazzy-rosbridge-suite
```

## MAVROS Setup
```
sudo apt update

sudo apt install -y \
    ros-jazzy-mavros \
    ros-jazzy-mavros-extras
```
```
sudo ros2 run mavros install_geographiclib_datasets.sh

(or)

sudo /opt/ros/jazzy/lib/mavros/install_geographiclib_datasets.sh
```

## NVM and Node.js Setup
```
sudo apt update
sudo apt install -y curl

curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.7/install.sh | bash
```
```
source ~/.bashrc
nvm --version
```
```
nvm install 24 --lts
nvm use 24
nvm alias default 24
```
```
node -v
npm -v
which node
```

## Install Python Packages
```
pip install shapely pyproj
```
(or)
```
sudo apt install python3-shapely python3-pyproj
```

## SITL Setup

### PX4
```
cd ~
git clone https://github.com/PX4/PX4-Autopilot.git --recursive
```
```
cd ~/PX4-Autopilot
bash ./Tools/setup/ubuntu.sh --no-sim-tools
```
```
cd ~/PX4-Autopilot
make px4_sitl_sih sihsim_quadx
```

### ArduPilot
```
cd ~
git clone https://github.com/ArduPilot/ardupilot.git --recursive
```

```
cd ~/ardupilot
Tools/environment_install/install-prereqs-ubuntu.sh -y
```

```
. ~/.profile
```

## Perception & YOLO Setup (karna_perception)

### 1. Environment & Dependencies Setup
Set up the Python virtual environment (`~/venvs/karna-perception`) with `--system-site-packages` so ROS 2 Jazzy bindings (`rclpy`, `sensor_msgs`) work seamlessly alongside perception packages. The script automatically installs dependencies from `scripts/requirements/requirements-karna-perception.txt` and auto-detects your hardware to install the appropriate PyTorch build (lightweight CPU build or NVIDIA RTX GPU accelerated build with CUDA):

```bash
cd ~/codespace/drone-system
./scripts/setup_karna_perception.sh
```

### 2. Build the Package
Build `karna_perception` and its workspace dependencies:

```bash
cd ~/codespace/drone-system
./scripts/build_karna_perception.sh
```

*(Alternatively, build directly using the virtualenv Python)*:
```bash
cd ~/codespace/drone-system/ros2_ws
source /opt/ros/jazzy/setup.bash
source ~/venvs/karna-perception/bin/activate
python -m colcon build --packages-up-to karna_perception --symlink-install
```

### 3. Run the Perception Node
Source the environment and launch the YOLO detection node:

```bash
source /opt/ros/jazzy/setup.bash
source ~/venvs/karna-perception/bin/activate
source ~/codespace/drone-system/ros2_ws/install/setup.bash
export YOLO_AUTOINSTALL=false

# Standalone instance (default namespace)
ros2 run karna_perception yolo_detection

# Namespaced instance for multi-drone swarm (e.g., karna_01)
ros2 run karna_perception yolo_detection --ros-args -r __ns:=/karna_01
```
