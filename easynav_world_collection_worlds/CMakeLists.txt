cmake_minimum_required(VERSION 3.20)
project(easynav_world_collection_worlds)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)

# LS1 and RP3 are huge (about 120 MB of PGM between them): their maps are opt-in.
option(WC_HEAVY_MAPS "Also build the occupancy maps of LS1 and RP3" OFF)

set(WC_DIR ${CMAKE_CURRENT_SOURCE_DIR}/world_collection)
if(NOT EXISTS ${WC_DIR}/worlds)
  message(FATAL_ERROR
    "world_collection/ is empty. From the repository root run: vcs import < thirdparty.repos")
endif()

ament_python_install_package(${PROJECT_NAME})

# Occupancy maps, rasterized from world_collection/worlds/*/review/world.json
set(WC_MAPS ${CMAKE_CURRENT_BINARY_DIR}/maps)
set(MAP_ARGS --worlds ${WC_DIR}/worlds --out ${WC_MAPS})
if(WC_HEAVY_MAPS)
  list(APPEND MAP_ARGS --include-heavy)
endif()
execute_process(
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/scripts/make_map.py ${MAP_ARGS}
  RESULT_VARIABLE MAP_RESULT)
if(NOT MAP_RESULT EQUAL 0)
  message(FATAL_ERROR "Building the occupancy maps failed (needs python3-numpy and python3-pil)")
endif()

install(DIRECTORY launch config DESTINATION share/${PROJECT_NAME})
# Only the SDF and world.yaml of each world: review/ holds ~100 MB of renders
install(DIRECTORY ${WC_DIR}/worlds DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.sdf" PATTERN "world.yaml")
install(DIRECTORY ${WC_MAPS} DESTINATION share/${PROJECT_NAME})
install(FILES LICENSE DESTINATION share/${PROJECT_NAME})

ament_package()
