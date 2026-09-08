# Drone Rescue Swarm System

## ROS Bridge Setup
```
sudo apt update
sudo apt install ros-jazzy-rosbridge-suite
```

## PX4 Msgs Setup
```
mkdir -p ~/ros2_px4_ws/src/
cd ~/ros2_px4_ws/src/
git clone https://github.com/PX4/px4_msgs.git
```
```
cd ~/ros2_px4_ws
colcon build
```
```
echo 'source ~/ros2_px4_ws/install/setup.bash' >> ~/.bashrc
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