"""ROS 2 action server that receives mission KML from the GCS dashboard."""

from rclpy.action import ActionServer
from rclpy.node import Node

from karna_interfaces.action import Mission


class MissionActionServer(Node):
    """Validates KML payloads received at the global ``/mission`` action."""

    def __init__(self) -> None:
        super().__init__("mission_action_server")
        self._server = ActionServer(self, Mission, "/mission", self.execute_callback)

    def execute_callback(self, goal_handle: object) -> Mission.Result:
        request = goal_handle.request
        feedback = Mission.Feedback()
        feedback.status = "Validating KML mission"
        goal_handle.publish_feedback(feedback)

        result = Mission.Result()
        if "<kml" not in request.kml.lower():
            result.success = False
            result.message = "Mission payload is not KML."
            goal_handle.abort()
            return result

        # Mission execution/storage hooks belong here when the flight stack is connected.
        result.success = True
        result.message = "Mission accepted by /mission."
        goal_handle.succeed()
        return result


def main(args: list[str] | None = None) -> None:
    import rclpy

    rclpy.init(args=args)
    node = MissionActionServer()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
