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