import rclpy
from rclpy.node import Node
from karna_interfaces.msg import UAVState
from mavros_msgs.srv import SetMode
import math
import time

class CollisionManager(Node):
    def __init__(self):
        super().__init__('collision_manager')
        
        # State tracking
        self.uav1_state = None
        self.uav2_state = None
        
        # Configuration parameters
        self.safety_radius_meters = 15.0  # Horizontal safety distance
        self.prediction_horizon = 5.0     # Seconds into the future to predict
        self.hold_duration = 5.0          # 5-second HOLD logic
        
        self.is_holding = False
        self.hold_start_time = 0.0
        
        # Subscriber
        self.subscription = self.create_subscription(UAVState, '/karna/vehicle_states', self.state_callback, 10)
        
        # Service client to command UAV 2 (Assuming UAV 1 has fixed priority)
        self.uav2_mode_client = self.create_client(SetMode, '/karna_02/mavros/set_mode')

    def state_callback(self, msg):
        if msg.uav_id == "Karna_01":
            self.uav1_state = msg
        elif msg.uav_id == "Karna_02":
            self.uav2_state = msg
            
        if self.uav1_state and self.uav2_state:
            self.evaluate_collision()

    def evaluate_collision(self):
        # 1. Manage existing HOLD state
        if self.is_holding:
            if time.time() - self.hold_start_time >= self.hold_duration:
                # 5-seconds elapsed, re-evaluate. If clear, RESUME.
                if not self.predict_conflict():
                    self.set_uav_mode("AUTO.MISSION") # Or "AUTO", depending on PX4 config
                    self.is_holding = False
                    self.get_logger().info("Conflict clear. Resuming mission.")
            return # Don't run standard checks while already in hold resolution

        # 2. Check for upcoming conflict
        if self.predict_conflict():
            self.get_logger().warn("Conflict Predicted! Initiating HOLD on Karna_02.")
            self.set_uav_mode("AUTO.HOLD") # Send lower priority UAV to HOLD
            self.is_holding = True
            self.hold_start_time = time.time()

    def predict_conflict(self):
        """ Calculate distance in N seconds based on current velocity vectors """
        if not self.uav1_state or not self.uav2_state:
            return False

        # Convert lat/lon difference to meters (approximate)
        lat1, lon1 = self.uav1_state.latitude, self.uav1_state.longitude
        lat2, lon2 = self.uav2_state.latitude, self.uav2_state.longitude
        
        # 1 deg lat = ~111,139 meters
        dy = (lat2 - lat1) * 111139.0
        # 1 deg lon = ~111,139 * cos(lat) meters
        dx = (lon2 - lon1) * 111139.0 * math.cos(math.radians(lat1))
        
        # Check current distance first
        current_dist = math.hypot(dx, dy)
        if current_dist < self.safety_radius_meters:
            return True
            
        # Project future positions over the prediction horizon
        v1_x = self.uav1_state.velocity_x
        v1_y = self.uav1_state.velocity_y
        v2_x = self.uav2_state.velocity_x
        v2_y = self.uav2_state.velocity_y
        
        # Check distance at each second into the future
        for t in range(1, int(self.prediction_horizon) + 1):
            fut_x1 = v1_x * t
            fut_y1 = v1_y * t
            
            fut_x2 = dx + (v2_x * t)
            fut_y2 = dy + (v2_y * t)
            
            fut_dist = math.hypot(fut_x2 - fut_x1, fut_y2 - fut_y1)
            
            if fut_dist < self.safety_radius_meters:
                return True
                
        return False 

    def set_uav_mode(self, mode):
        self.uav2_mode_client.wait_for_service()
        req = SetMode.Request()
        req.custom_mode = mode
        self.uav2_mode_client.call_async(req)

def main(args=None):
    rclpy.init(args=args)
    node = CollisionManager()
    rclpy.spin(node)
    rclpy.shutdown()

if __name__ == '__main__':
    main()
