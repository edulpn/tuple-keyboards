// The description of the cartridge in the other half, on its way to the half that talks to the computer, which has the keymap: that one
// asks, and the answer always says what the other half has, and brings the next bytes if they were asked for.
#include "transactions.h"
#include "../core/cartridge.h"
#include "../core/knobs.h"
#include "../core/other.h"
#include "qmk.h"

#define ASK_MS 100                          // when nothing is missing
#define ASK_AGAIN_MS 5

typedef struct {
    uint16_t length, crc;                   // length 0: no cartridge
    uint8_t bytes[RPC_S2M_BUFFER_SIZE - 4];
} answer_t;

const description_t *half_description(bool rhs) {
    return rhs == is_keyboard_left() ? other_description() : cartridge_description();
}

static void answer(uint8_t question_size, const void *question, uint8_t answer_size, void *into) {
    uint16_t from;
    answer_t says = {0};
    memcpy(&from, question, sizeof(from));
    const uint8_t *bytes = cartridge_bytes(&says.length);
    if (says.length) says.crc = bytes[6] | bytes[7] << 8;
    if (from < says.length) memcpy(says.bytes, bytes + from, MIN(sizeof(says.bytes), says.length - from));
    memcpy(into, &says, MIN(answer_size, sizeof(says)));
}

static void ask(uint16_t from, bool wants) {
    answer_t says;
    uint8_t size = wants ? sizeof(says) : offsetof(answer_t, bytes);
    if (!transaction_rpc_exec(CARTRIDGE_DESCRIPTION, sizeof(from), &from, size, &says)) return;
    other_has(says.length, says.crc);
    if (wants) other_gave(from, says.bytes, sizeof(says.bytes));
}

static void ask_now_and_then(void) {
    static uint32_t last;
    uint16_t from;
    bool wants = other_wants(&from);
    if (timer_elapsed32(last) < (wants ? ASK_AGAIN_MS : ASK_MS)) return;
    last = timer_read32();
    ask(from, wants);
}

void matrix_init_kb(void) {
    transaction_register_rpc(CARTRIDGE_DESCRIPTION, answer);
    matrix_init_user();
}

// Instead of the one below, again and again while the computer sleeps: a cartridge can be changed then too.
void suspend_power_down_kb(void) {
    cartridge_task();
    for (uint8_t i = 0; i < MAX_KNOBS; i++) knobs_take(i);          // or the volume would jump when it wakes
    suspend_power_down_user();
}

void housekeeping_task_kb(void) {
    cartridge_task();
    if (is_keyboard_master()) ask_now_and_then();
}
