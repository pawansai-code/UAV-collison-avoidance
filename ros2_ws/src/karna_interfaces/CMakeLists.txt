cmake_minimum_required(VERSION 3.8)
project(karna_interfaces)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(rosidl_default_runtime REQUIRED)

# Generate interfaces
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/GeoPoint.msg"
  "msg/Waypoint.msg"
  "msg/Boundary.msg"
  "msg/Drone.msg"
  "msg/DeliveryRoute.msg"
  "msg/DroneMissionPlan.msg"
  "msg/DroneTelemetry.msg"
  "msg/DronePose.msg"
  "msg/Detection.msg"
  "msg/DetectionArray.msg"
  "msg/Survivor.msg"
  "msg/SurvivorList.msg"
  "srv/SplitBoundary.srv"
  "srv/GenerateSurvey.srv"
  "srv/GenerateDeliveryRoutes.srv"
  "srv/PlanFleetMission.srv"
  "srv/DropPayload.srv"
  "action/CountUntil.action"
  "action/Mission.action"
  "action/ReturnToHome.action"
)

ament_export_dependencies(rosidl_default_runtime)

ament_package()
