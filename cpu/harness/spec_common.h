// Shared part of the spec headers of flow/cpu/harness (included by each spec_<b>.h).
#pragma once
#include <stdint.h>
#include <string.h>
#define ALIGN64 __attribute__((aligned(64)))
struct region { void *p; size_t bytes; };
