cmake_minimum_required(VERSION 3.20)
project(easynav_world_collection)

find_package(ament_cmake REQUIRED)

install(DIRECTORY
  launch
  params
  rviz
  DESTINATION share/${PROJECT_NAME}
)

install(FILES LICENSE DESTINATION share/${PROJECT_NAME})

# `ros2 run easynav_world_collection easynav_params ...`
install(PROGRAMS scripts/easynav_params.py DESTINATION lib/${PROJECT_NAME} RENAME easynav_params)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
