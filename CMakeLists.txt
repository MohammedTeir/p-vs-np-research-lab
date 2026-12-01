cmake_minimum_required(VERSION 3.16)
project(pnp_research_lab LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(pnp_solver
    cpp/src/cnf.cpp
    cpp/src/generator.cpp
    cpp/src/solver.cpp
    cpp/src/solver_baseline.cpp
)
target_include_directories(pnp_solver PUBLIC cpp/include)

add_executable(pnp_cpp cpp/src/main.cpp)
target_link_libraries(pnp_cpp PRIVATE pnp_solver)

add_executable(pnp_benchmark cpp/src/benchmark.cpp)
target_link_libraries(pnp_benchmark PRIVATE pnp_solver)

add_executable(pnp_allocation_benchmark cpp/src/allocation_benchmark.cpp)
target_link_libraries(pnp_allocation_benchmark PRIVATE pnp_solver)

if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    add_executable(pnp_memory_benchmark cpp/src/memory_benchmark.cpp)
    target_link_libraries(pnp_memory_benchmark PRIVATE pnp_solver)
endif()

if(MSVC)
    target_compile_options(pnp_solver PRIVATE /W4 /permissive-)
    target_compile_options(pnp_cpp PRIVATE /W4 /permissive-)
    target_compile_options(pnp_benchmark PRIVATE /W4 /permissive-)
    target_compile_options(pnp_allocation_benchmark PRIVATE /W4 /permissive-)
else()
    target_compile_options(pnp_solver PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(pnp_cpp PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(pnp_benchmark PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(pnp_allocation_benchmark PRIVATE -Wall -Wextra -Wpedantic)
    if(TARGET pnp_memory_benchmark)
        target_compile_options(pnp_memory_benchmark PRIVATE -Wall -Wextra -Wpedantic)
    endif()
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(cpp_solver_tests tests/cpp_solver_tests.cpp)
    target_link_libraries(cpp_solver_tests PRIVATE pnp_solver)
    add_test(NAME cpp_solver_tests COMMAND cpp_solver_tests)
endif()
