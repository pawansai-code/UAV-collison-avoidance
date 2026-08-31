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
cd ../
colcon build
echo 'source ~/ros2_px4_wst'
```
