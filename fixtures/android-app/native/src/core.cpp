#include "core.hpp"

#include <cstdlib>

namespace fixture {

int sum(const int* values, std::size_t count) {
    int total = 0;
    for (std::size_t i = 0; i < count; ++i) {
        total += values[i];
    }
    return total;
}

int sum_overrun(std::size_t count, bool overrun) {
    int* values = static_cast<int*>(std::malloc(count * sizeof(int)));
    for (std::size_t i = 0; i < count; ++i) {
        values[i] = 1;
    }
    const int total = sum(values, overrun ? count + 1 : count);
    std::free(values);
    return total;
}

int shift_left(int value, int amount) { return value << amount; }

}  // namespace fixture
