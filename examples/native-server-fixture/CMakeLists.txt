cmake_minimum_required(VERSION 3.21)
project(NativeServerFixture)

find_package(Geode REQUIRED)

add_library(${PROJECT_NAME} SHARED compiled/main.cpp)
setup_geode_mod(${PROJECT_NAME})
