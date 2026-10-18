import rclpy
from rclpy.node import Node
from mavros_msgs.srv import SetMode, CommandBool
import time

class MultiTakeoffNode(Node):
    def __init__(self):
        super().__init__('multi_takeoff_node')
        
        # Clients for Karna 01
        self.arm_client_1 = self.create_client(CommandBool, '/karna_01/mavros/cmd/arming')
        self.mode_client_1 = self.create_client(SetMode, '/karna_01/mavros/set_mode')
        
        # Clients for Karna 02
        self.arm_client_2 = self.create_client(CommandBool, '/karna_02/mavros/cmd/arming')
        self.mode_client_2 = self.create_client(SetMode, '/karna_02/mavros/set_mode')
        
    def takeoff_both(self):
        self.get_logger().info('Waiting for arming services...')
        self.arm_client_1.wait_for_service()
        self.arm_client_2.wait_for_service()
        
        self.get_logger().info('Arming both UAVs...')
        
        # Arm Both
        arm_req = CommandBool.Request()
        arm_req.value = True
        self.arm_client_1.call_async(arm_req)
        self.arm_client_2.call_async(arm_req)
        
        self.get_logger().info('Waiting for mode services...')
        self.mode_client_1.wait_for_service()
        self.mode_client_2.wait_for_service()
        
        # Short delay to ensure arming takes effect before switching mode
        time.sleep(1.0)
        
        self.get_logger().info('Setting takeoff mode for both UAVs...')
        # Set Takeoff Mode Both
        mode_req = SetMode.Request()
        mode_req.custom_mode = 'AUTO.TAKEOFF'
        self.mode_client_1.call_async(mode_req)
        self.mode_client_2.call_async(mode_req)
        
        self.get_logger().info('Takeoff commands sent simultaneously!')

def main(args=None):
    rclpy.init(args=args)
    node = MultiTakeoffNode()
    node.takeoff_both()
    
    # Spin a few times to allow the async service calls to go through
    for _ in range(5):
        rclpy.spin_once(node, timeout_sec=1.0)
        
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

