#!/usr/bin/env python3

import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class CommandBridge(Node):

    def __init__(self):
        super().__init__("command_bridge")

        # Subscribe to commands coming from the frontend
        self.command_subscriber_ = self.create_subscription(String, "/web/command", self.command_callback, 10)

        self.get_logger().info("Command Bridge has been started.")

    def command_callback(self, msg: String):

        try:
            # Convert JSON string → Python dictionary
            command = json.loads(msg.data)

        except json.JSONDecodeError as error:

            self.get_logger().error(f"Invalid JSON command: {error}")

            return

        # Get command name
        command_name = command.get("command")

        if not command_name:

            self.get_logger().warn(
                "Command field is missing."
            )

            return

        # Normalize command
        command_name = command_name.upper()

        self.get_logger().info(
            f"Received command: {command_name}"
        )

        # --------------------------------
        # Handle commands
        # --------------------------------

        if command_name == "ARM":

            self.arm()

        elif command_name == "DISARM":

            self.disarm()

        elif command_name == "TAKEOFF":

            self.takeoff(command)

        elif command_name == "LAND":

            self.land()

        elif command_name == "RTL":

            self.return_to_launch()

        elif command_name == "GOTO":

            self.goto(command)

        else:

            self.get_logger().warn(
                f"Unknown command: {command_name}"
            )

    # ------------------------------------
    # Command handlers
    # ------------------------------------

    def arm(self):

        self.get_logger().info(
            "ARM command received."
        )

        # TODO:
        # Send ARM command to PX4

    def disarm(self):

        self.get_logger().info(
            "DISARM command received."
        )

        # TODO:
        # Send DISARM command to PX4

    def takeoff(self, command):

        altitude = command.get("altitude", 10.0)

        self.get_logger().info(
            f"TAKEOFF command received. "
            f"Altitude: {altitude} m"
        )

        # TODO:
        # Send TAKEOFF command to PX4

    def land(self):

        self.get_logger().info(
            "LAND command received."
        )

        # TODO:
        # Send LAND command to PX4

    def return_to_launch(self):

        self.get_logger().info(
            "RTL command received."
        )

        # TODO:
        # Send RTL command to PX4
    
    def goto(self, command):

        latitude = command.get("latitude")
        longitude = command.get("longitude")
        altitude = command.get("altitude")

        if latitude is None:
            self.get_logger().error(
                "GOTO: latitude is missing."
            )
            return

        if longitude is None:
            self.get_logger().error(
                "GOTO: longitude is missing."
            )
            return

        if altitude is None:
            self.get_logger().error(
                "GOTO: altitude is missing."
            )
            return

        self.get_logger().info(
            f"GOTO: "
            f"lat={latitude}, "
            f"lon={longitude}, "
            f"alt={altitude}"
        )

        # TODO:
        # Send navigation command to PX4


def main(args=None):

    try:

        rclpy.init(args=args)

        node = CommandBridge()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()