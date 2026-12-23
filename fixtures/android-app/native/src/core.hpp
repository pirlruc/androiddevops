#pragma once
#include <cstddef>

namespace fixture {
int sum(const int* values, std::size_t count);
// Reads one element past the end when overrun is true.
int sum_overrun(std::size_t count, bool overrun);
// Shifts by amount, which is undefined behaviour from 32 on.
int shift_left(int value, int amount);
}  // namespace fixture
