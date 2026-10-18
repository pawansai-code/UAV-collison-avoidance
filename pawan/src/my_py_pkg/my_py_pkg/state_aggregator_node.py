import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix
from geometry_msgs.msg import TwistStamped
from karna_interfaces.msg import UAVState

class StateAggregator(Node):
    def __init__(self):
        super().__init__('state_aggregator')
        
        self.publisher = self.create_publisher(UAVState, '/karna/vehicle_states', 10)
        
        # Subscriptions for UAV 1
        self.sub_gps_1 = self.create_subscription(NavSatFix, '/karna_01/mavros/global_position/global', self.gps_callback_1, 10)
        self.sub_vel_1 = self.create_subscription(TwistStamped, '/karna_01/mavros/local_position/velocity_local', self.vel_callback_1, 10)
        
        # Subscriptions for UAV 2
        self.sub_gps_2 = self.create_subscription(NavSatFix, '/karna_02/mavros/global_position/global', self.gps_callback_2, 10)
        self.sub_vel_2 = self.create_subscription(TwistStamped, '/karna_02/mavros/local_position/velocity_local', self.vel_callback_2, 10)

        # Internal state cache
        self.karna_01_state = UAVState(uav_id="Karna_01")
        self.karna_02_state = UAVState(uav_id="Karna_02")
        
        # Timer to publish state at 10Hz
        self.timer = self.create_timer(0.1, self.publish_states)

    def gps_callback_1(self, msg):
        self.karna_01_state.latitude = msg.latitude
        self.karna_01_state.longitude = msg.longitude
        self.karna_01_state.altitude = msg.altitude

    def vel_callback_1(self, msg):
        self.karna_01_state.velocity_x = msg.twist.linear.x
        self.karna_01_state.velocity_y = msg.twist.linear.y

    def gps_callback_2(self, msg):
        self.karna_02_state.latitude = msg.latitude
        self.karna_02_state.longitude = msg.longitude
        self.karna_02_state.altitude = msg.altitude

    def vel_callback_2(self, msg):
        self.karna_02_state.velocity_x = msg.twist.linear.x
        self.karna_02_state.velocity_y = msg.twist.linear.y

    def publish_states(self):
        # Assign timestamps and publish both
        now = self.get_clock().now().to_msg()
        self.karna_01_state.timestamp = now
        self.karna_02_state.timestamp = now
        
        self.publisher.publish(self.karna_01_state)
        self.publisher.publish(self.karna_02_state)

def main(args=None):
    rclpy.init(args=args)
    node = StateAggregator()
    rclpy.spin(node)
    rclpy.shutdown()

if __name__ == '__main__':
    main()
