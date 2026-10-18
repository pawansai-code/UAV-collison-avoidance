# RudraYantramanav NIDAR Drone Software
## Package: `karna_coordination`

> **Industry-Standard Multi-UAV Coordination and Priority-Based Sequential Collision Avoidance (PSCA) Subsystem.**

---

## 1. Architectural Overview

The **RudraYantramanav NIDAR** drone software is engineered following aeronautical and robotics software engineering best practices for mission-critical multi-UAV operations. The system employs a modular, loosely-coupled ROS 2 Humble/Jazzy architecture designed around single-responsibility nodes, hardware abstraction layers, deterministic finite state machines, and pure algorithmic spatial math libraries.

```
                      +---------------------------------------+
                      |       PX4 SITL / Gazebo Simulator     |
                      |  [karna_01: Port 14541, SYS_ID: 2]    |
                      |  [karna_02: Port 14542, SYS_ID: 3]    |
                      +-------------------+-------------------+
                                          | MAVLink UDP
                                          v
                      +-------------------+-------------------+
                      |             MAVROS Bridge             |
                      |  two_uav_mavros.launch.py             |
                      |   /karna_01/mavros/*                  |
                      |   /karna_02/mavros/*                  |
                      +-------------------+-------------------+
                                          |
                   +----------------------+----------------------+
                   |                                             |
                   v                                             v
      +---------------------------+                +---------------------------+
      |      state_aggregator     |                |      mission_starter      |
      | - 10Hz Telemetry Stream   |                | - Intersecting Waypoints  |
      | - Sensor Stamp Preserved  |                | - Simultaneous Arming     |
      | - GPS & Velocity Filtering|                | - AUTO.MISSION Dispatch   |
      +-------------+-------------+                +-------------+-------------+
                    |                                            |
                    | /karna/vehicle_states (UAVState)           | mission_planner.py
                    v                                            | (Shared Generator)
      +-------------+-------------+                              |
      |     fleet_coordinator     |                              |
      | - 7-State Robust PSCA FSM | <---> [ math_utils.py ] (3D Pure Spatial Math)
      | - Verified Stopping Check | <---> [ drone_interface.py ] (HAL with State Feedback)
      | - Clearance Timeout Safe  | <---> [ fleet_params.yaml ] (Config)
      +---------------------------+
```

---

## 2. Priority-Based Sequential Collision Avoidance (PSCA)

### 2.1 Problem Statement
When multiple UAVs execute search or survey patterns on intersecting trajectories, simultaneous arrival at the intersection point creates a catastrophic risk of mid-air collision. Reactive geometric path deviations (e.g., Dubins path replanning, potential fields) can disrupt grid search coverage, degrade camera sensor overlap, and cause unpredictable vehicle behavior.

### 2.2 PSCA Temporal Deconfliction
PSCA resolves conflicts **temporally rather than laterally**:
1. Preemptively detects conflict when two UAVs will enter the spatial Conflict Zone ($CZ$) within a forward lookahead horizon ($T_{\text{horizon}} = 6.0\text{s}$) or loss of horizontal separation without sufficient vertical clearance ($> \Delta z_{\text{safe}}$).
2. Commands **both** UAVs to enter `AUTO.HOLD` at safe waiting points outside the conflict boundary.
3. Verifies that physical momentum has settled (ground speed $\le 0.4\text{ m/s}$ and hold time $\ge 2.0\text{s}$).
4. Grants right-of-way to the highest-priority vehicle (`karna_01`), dispatching it via `AUTO.MISSION` through the intersection.
5. Holds the yielding vehicle (`karna_02`) in hover until `karna_01` has physically traversed the conflict zone and safe separation ($D \ge 20.0\text{m}$) is mathematically certified.
6. If the priority vehicle fails to clear within a bounded timeout ($40.0\text{s}$), triggers defensive `SAFETY_HOLD_TIMEOUT` to protect the fleet.
7. Releases `karna_02` to resume its exact predefined route without path deviation.
8. Enforces a post-clearance `COOLDOWN` window ($8.0\text{s}$) to eliminate chattering and oscillation.

### 2.3 FSM Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> MONITORING
    MONITORING --> SAFE_HOLD: Conflict Detected (CPA & Closing Rate)
    SAFE_HOLD --> PRIORITY_DISPATCH: Momentum Settled (Speeds <= 0.4 m/s & Time >= 2.0s)
    PRIORITY_DISPATCH --> CLEARANCE_VERIFICATION: Winner (karna_01) Dispatched to AUTO.MISSION
    CLEARANCE_VERIFICATION --> YIELD_RELEASE: Winner Cleared CZ & Separation >= 20.0m
    CLEARANCE_VERIFICATION --> SAFETY_HOLD_TIMEOUT: Clearance Timeout (Elapsed > 40s)
    SAFETY_HOLD_TIMEOUT --> MONITORING: Separation Restored (> 30.0m)
    YIELD_RELEASE --> COOLDOWN: Yielding (karna_02) Dispatched to AUTO.MISSION
    COOLDOWN --> MONITORING: Cooldown Elapsed (8.0s)
```

---

## 3. Package Structure & Subsystem Responsibilities

```
karna_coordination/
├── setup.py / setup.cfg            # Package build and install rules
├── package.xml                     # Package manifest & dependencies
├── README.md                       # Subsystem documentation
├── config/
│   └── fleet_params.yaml           # Centralized configuration parameters
├── launch/
│   ├── fleet_coordination.launch.py # Launches aggregator + coordinator with YAML parameters
│   └── two_uav_mavros.launch.py    # Self-contained dual-UAV MAVROS bridge
├── karna_coordination/
│   ├── __init__.py
│   ├── math_utils.py               # 3D spatial math, analytical ray intersection, CPA & deconfliction
│   ├── drone_interface.py          # HAL with MAVROS state subscription & mode feedback verification
│   ├── state_aggregator.py         # Telemetry intake, fix validation, ENU velocity & jump filtering
│   ├── fleet_coordinator.py        # Central 7-State PSCA FSM coordinator
│   ├── mission_planner.py          # Consolidated waypoint synthesis & MAVROS upload orchestrator
│   ├── mission_starter.py          # Fleet mission upload & automated takeoff/arm dispatcher
│   └── mission_uploader.py         # Standalone mission upload utility
└── test/
    ├── test_math_utils.py          # 3D math, ray intersection, parallel/diverging, stationary & NaNs
    ├── test_psca_fsm.py            # FSM transitions, priority orders, stopping check, clearance & timeout
    ├── test_state_aggregator.py    # GPS status, velocity fallback, outlier rejection, staleness detection
    └── test_mission_planner.py     # Waypoint synthesis for close and separate launch pads
```

---

## 4. Verification & Automated Testing

### Run 100% Green Automated Tests (37 Tests):
```bash
cd ~/ros2_ws
source install/setup.bash
colcon test --packages-select karna_coordination && colcon test-result --verbose
```

Or directly via pytest:
```bash
pytest src/karna_coordination/test -v
```

---

## 5. Execution Guide

### Step 0: Build & Source Workspace
```bash
cd ~/ros2_ws
colcon build --packages-select karna_interfaces karna_coordination
source install/setup.bash
```

### Step 1: Terminal 1 - Spawn Drone 1 (karna_01) in Gazebo
```bash
cd ~/PX4-Autopilot
PX4_SYS_AUTOSTART=4001 PX4_SIM_MODEL=gz_x500 ./build/px4_sitl_default/bin/px4 -i 1
```

### Step 2: Terminal 2 - Spawn Drone 2 (karna_02) on Separate Pad (40, 40)
```bash
cd ~/PX4-Autopilot
PX4_GZ_STANDALONE=1 PX4_SYS_AUTOSTART=4001 PX4_GZ_MODEL_POSE="40,40" PX4_SIM_MODEL=gz_x500 ./build/px4_sitl_default/bin/px4 -i 2
```

### Step 3: Terminal 3 - Start Dual-UAV MAVROS Bridge
```bash
export ROS_LOCALHOST_ONLY=1
source ~/ros2_ws/install/setup.bash
ros2 launch karna_coordination two_uav_mavros.launch.py
```

### Step 4: Terminal 4 - Launch Fleet Coordination (Aggregator + Coordinator with Parameters)
```bash
export ROS_LOCALHOST_ONLY=1
source ~/ros2_ws/install/setup.bash
ros2 launch karna_coordination fleet_coordination.launch.py
```

### Step 5: Terminal 5 - Execute Synchronized Mission Flight
```bash
export ROS_LOCALHOST_ONLY=1
source ~/ros2_ws/install/setup.bash
ros2 run karna_coordination mission_starter --ros-args -p speed_mps:=1.0
```
