#include <cstring>
#include <iostream>

#include "core.hpp"

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: fixture_test <case>\n";
        return 2;
    }
    const char* name = argv[1];
    if (std::strcmp(name, "sum") == 0) {
        const int values[] = {1, 2, 3};
        return fixture::sum(values, 3) == 6 && fixture::sum_overrun(4, false) == 4 ? 0 : 1;
    }
    if (std::strcmp(name, "heap_overflow") == 0) {
        return fixture::sum_overrun(4, true) == 4 ? 0 : 1;
    }
    if (std::strcmp(name, "shift") == 0) {
        return fixture::shift_left(1, 40) == 0 ? 0 : 1;
    }
    std::cerr << "unknown case " << name << "\n";
    return 2;
}
