cmake_minimum_required(VERSION 3.22)
project(fixture_native CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# The checked part: plain C++ that the host sanitizer build runs under ctest.
add_library(fixture_core STATIC src/core.cpp)
target_include_directories(fixture_core PUBLIC src)

# The JNI part: loaded by the JVM test of :jni, where -Xcheck:jni watches it.
find_package(JNI)
if(JNI_FOUND)
  add_library(fixturejni SHARED src/fixture_jni.cpp)
  target_include_directories(fixturejni PRIVATE ${JNI_INCLUDE_DIRS})
  target_link_libraries(fixturejni PRIVATE fixture_core)
endif()

# One executable, three cases picked by argument. The "failcase" label marks
# the two that must fail: ctest -LE failcase passes, ctest -L failcase fails.
enable_testing()
add_executable(fixture_test test/main.cpp)
target_link_libraries(fixture_test PRIVATE fixture_core)
add_test(NAME sum COMMAND fixture_test sum)
add_test(NAME heap_overflow COMMAND fixture_test heap_overflow)
add_test(NAME shift COMMAND fixture_test shift)
set_tests_properties(heap_overflow shift PROPERTIES LABELS failcase)
