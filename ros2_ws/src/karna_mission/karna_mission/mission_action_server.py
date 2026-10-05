"""ROS 2 action server for multi-stage autonomous missions."""

import time
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.node import Node

from karna_interfaces.action import Mission


class MissionActionServer(Node):
    """Executes multi-stage missions with DroneMissionPlan payloads."""

    def __init__(self) -> None:
        super().__init__("mission_action_server")
        self._server = ActionServer(
            self,
            Mission,
            "/mission",
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
        )
        self.get_logger().info("Mission Action Server started at /mission.")

    def goal_callback(self, goal_request):
        self.get_logger().info(
            f"Received goal request for mission '{goal_request.mission_id}' "
            f"with {len(goal_request.drone_plans)} drone plans."
        )
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        self.get_logger().info("Received mission cancellation request.")
        return CancelResponse.ACCEPT

    def execute_callback(self, goal_handle) -> Mission.Result:
        request = goal_handle.request
        self.get_logger().info(f"Executing mission: {request.mission_id}")

        feedback = Mission.Feedback()
        feedback.mission_id = request.mission_id
        feedback.overall_status = "Stage 1 - Survey"
        feedback.completion_percentage = 10.0
        feedback.current_stage = 1

        # Stage 1 metrics
        feedback.stage1_type = "Survey"
        feedback.stage1_started_time = time.strftime("%I:%M %p")
        feedback.stage1_elapsed_time = "00:00:15"
        feedback.stage1_estimated_time_left = "00:20:00"
        feedback.stage1_waypoints_completed = 2
        total_wps = sum(len(plan.waypoints) for plan in request.drone_plans)
        feedback.stage1_total_waypoints = max(1, total_wps)
        feedback.stage1_total_distance_km = 4.2
        feedback.stage1_progress_percentage = 20.0

        # Stage 2 placeholder
        feedback.stage2_type = "Delivery"
        feedback.stage2_started_time = "--"
        feedback.stage2_elapsed_time = "00:00:00"
        feedback.stage2_estimated_time_left = "--"
        feedback.stage2_survivors_found = 0
        feedback.stage2_packages_required = 0
        feedback.stage2_packages_delivered = 0
        feedback.stage2_packages_pending = 0
        feedback.stage2_progress_percentage = 0.0

        goal_handle.publish_feedback(feedback)

        # Result
        result = Mission.Result()
        result.success = True
        result.message = f"Mission '{request.mission_id}' accepted and initialized for {len(request.drone_plans)} drones."
        result.total_elapsed_time = 0.0
        result.total_survivors_rescued = 0

        goal_handle.succeed()
        return result


def main(args: list[str] | None = None) -> None:
    import rclpy

    rclpy.init(args=args)
    node = MissionActionServer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
