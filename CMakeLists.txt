cmake_minimum_required(VERSION 3.15)
project(pyrothermel LANGUAGES CXX)

# Use C++14 or upgrade to C++17 if needed
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Behave source files
file(GLOB_RECURSE BEHAVE_SOURCES CONFIGURE_DEPENDS "src/behave/*.cpp")
list(FILTER BEHAVE_SOURCES EXCLUDE REGEX "client\\.cpp$")
file(GLOB_RECURSE BEHAVE_HEADERS CONFIGURE_DEPENDS "src/behave/*.h")

# Prefer installed pybind11 (e.g. from build-system.requires), fall back to bundled copy
find_package(pybind11 CONFIG QUIET)
if(NOT pybind11_FOUND)
    add_subdirectory(pybind11)
endif()

# Add the bindings
pybind11_add_module(pyrothermel_bindings
    pyrothermel/pyrothermel_bindings.cpp
    ${BEHAVE_SOURCES}
)

target_include_directories(pyrothermel_bindings PRIVATE src/behave)

if(MSVC)
    target_compile_definitions(pyrothermel_bindings PRIVATE _USE_MATH_DEFINES)
endif()

install(TARGETS pyrothermel_bindings DESTINATION pyrothermel)

#set_target_properties(pyrothermel_bindings PROPERTIES
#    LIBRARY_OUTPUT_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/pyrothermel
#    LIBRARY_OUTPUT_DIRECTORY_DEBUG ${CMAKE_CURRENT_SOURCE_DIR}/pyrothermel
#    LIBRARY_OUTPUT_DIRECTORY_RELEASE ${CMAKE_CURRENT_SOURCE_DIR}/pyrothermel
#    LIBRARY_OUTPUT_DIRECTORY_RELWITHDEBINFO ${CMAKE_CURRENT_SOURCE_DIR}/pyrothermel
#    LIBRARY_OUTPUT_DIRECTORY_MINSIZEREL ${CMAKE_CURRENT_SOURCE_DIR}/pyrothermel
#)