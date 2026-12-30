// Runs modules/core as a half does that has the module: bench lhs|rhs MODULE. The commands of a test, one per line on stdin:
//   run MS             lets time pass         unplug, plug     the module isn't there, and is
//   move X Y           the ball               pad ONE TWO FINGERS X Y     what the trackpad reports
//   loose              its cable is, on the half that hears nothing            mute 0|1    its chip, by a bad joint
//   days N             go by without anything looking
//   power              it fails for a moment  sleep            the keyboard goes to sleep
//   press LINE, release LINE     a key of it  turn N           its knob, by changes of the contacts
//   show LAYER CAPS    what the screen says   light 0|1        whether it is on
//   slide N PER_MILLE  a slider, from its near end            dial COUNTS     clockwise, 4096 for a turn
//   own_move X Y, own_scroll H V, own_turn N, own_button N 0|1, own_key N 0|1      what a module's own controller reports. And own_told: the
//                      layer, caps lock, whether it may be lit, whether it is turned
//   own_half 0|1       its program is in the middle of counting one step to the right, and then done with it
// And what it asks: pointer, get AT (a register of the sensor), rest (the ms until the code wants to run again), fed (how many
// lines are driven or pulled up), keys (a bit for each that is pressed), turned (clicks), slid (steps of each slider), screen.
#include <stdio.h>
#include <string.h>
#include "bay.h"
#include "bench.h"
#include "pointer.h"

static void run(int ms) {
    for (long long end = now + ms * 1000000LL; now < end; now += 1000000) bay_task(), module_goes_on();
}

static void act(const char *what) {
    int a, b, c, x, y;
    if (!strcmp(what, "run") && scanf("%d", &a)) run(a);
    else if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) ball_moves(a, b);
    else if (!strcmp(what, "pad") && scanf("%d %d %d %d %d", &a, &b, &c, &x, &y) == 5) pad_says(a, b, c, x, y);
    else if (!strcmp(what, "power")) module_loses_power();
    else if (!strcmp(what, "plug") || !strcmp(what, "unplug")) there = what[0] == 'p';
    else if (!strcmp(what, "loose")) loose = true;
    else if (!strcmp(what, "mute") && scanf("%d", &a)) mute = a;
    else if (!strcmp(what, "days") && scanf("%d", &a)) now += a * 86400000000000LL;
    else if (!strcmp(what, "sleep")) bay_sleep();
    else if (!strcmp(what, "pointer")) printf("%d %d %d %d %d\n", pointer.x, pointer.y, pointer.h, pointer.v, pointer.buttons);
    else if (!strcmp(what, "get") && scanf("%i", &a)) printf("%d\n", module_register(a));
    else if (!strcmp(what, "fed")) printf("%d\n", module_fed());
    else if (!strcmp(what, "rest")) printf("%d\n", bay_rest());
    else if (!strcmp(what, "press") && scanf("%d", &a)) module_presses(a, true);
    else if (!strcmp(what, "release") && scanf("%d", &a)) module_presses(a, false);
    else if (!strcmp(what, "turn") && scanf("%d", &a)) module_turns(a);
    else if (!strcmp(what, "keys")) printf("%d\n", bay_keys());
    else if (!strcmp(what, "turned")) printf("%d\n", bay_turned(0));
    else if (!strcmp(what, "slid")) printf("%d %d %d %d\n", bay_turned(1), bay_turned(2), bay_turned(3), bay_turned(4));
    else if (!strcmp(what, "show") && scanf("%d %d", &a, &b) == 2) bay_show(a, b);
    else if (!strcmp(what, "light") && scanf("%d", &a)) bay_light(a);
    else if (!strcmp(what, "has_screen")) printf("%d\n", bay_has_screen());
    else if (!strcmp(what, "screen")) module_says_screen();
    else if (!module_does(what)) stop(what);
}

int main(int count, char **arguments) {
    char what[16];
    if (count != 3) return 2;
    module_in(arguments[2]);
    bay_start(!strcmp(arguments[1], "rhs"));
    while (scanf("%15s", what) == 1) act(what);
    return 0;
}
