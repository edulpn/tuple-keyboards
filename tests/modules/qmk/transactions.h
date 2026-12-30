// Stands in for QMK's, beside quantum.h.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef void (*slave_callback_t)(uint8_t in_size, const void *in, uint8_t out_size, void *out);
enum { TUPLE_SCREENS = 20 };
void transaction_register_rpc(int8_t id, slave_callback_t callback);
bool transaction_rpc_exec(int8_t id, uint8_t in_size, const void *in, uint8_t out_size, void *out);
