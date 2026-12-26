"""Tuple58's default keymap. `fn` is held with the left thumb, for the right hand's arrows; `system` with the right one."""
from tuple_kb.core.firmware import Layer

LAYERS = (
    Layer("base", """
        Esc     1       2       3       4       5           6       7       8       9       0       `
        Tab     Q       W       E       R       T           Y       U       I       O       P       -
        LCtrl   A       S       D       F       G           H       J       K       L       ;       '
        LShift  Z       X       C       V       B           N       M       ,       .       /       RShift
                        LAlt    LGui    @fn     Space  [    ]  Enter   Bksp    @system RGui
    """, {"lhs": ("VolDown", "VolUp", "Mute")}),
    # On for a moment after the ball moves: the buttons are under each hand's index, middle and ring finger
    Layer("mouse", """
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
        ___     ___     Mouse3  Mouse2  Mouse1  ___         ___     Mouse1  Mouse2  Mouse3  ___     ___
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
                        ___     ___     ___     ___    ___  ___  ___    ___     ___     ___
    """, module="trackball-34"),
    # Mouse buttons under the left hand, as the right one is on the trackpad. Alt and Gui once more, as the thumb that has them holds fn
    Layer("fn", """
        `       F1      F2      F3      F4      F5          F6      F7      F8      F9      F10     Esc
        Caps    F11     F12     ___     ___     ___         Home    PgDn    PgUp    End     PrtSc   =
        ___     ___     Mouse3  Mouse2  Mouse1  ___         Left    Down    Up      Right   Ins     \\
        ___     LAlt    LGui    ___     ___     ___         Prev    Play    Next    ___     ___     ___
                        ___     ___     ___     ___    ___  ___  ___    Del     ___     ___
    """, {"lhs": ("PgUp", "PgDn", "Play")}),
    Layer("system", """
        Boot    Bt1     Bt2     Bt3     Bt4     Bt5         xxx     xxx     xxx     xxx     xxx     Boot
        Unlock  BtClear Output  xxx     xxx     xxx         xxx     xxx     xxx     xxx     xxx     xxx
        ___     RgbOn   RgbNext RgbHue  RgbSat  xxx         xxx     xxx     xxx     xxx     xxx     xxx
        ___     xxx     RgbDown RgbUp   RgbFast xxx         xxx     xxx     xxx     xxx     xxx     xxx
                        ___     ___     ___     ___    ___  ___  ___    ___     ___     ___
    """, {"lhs": ("ScreenDown", "ScreenUp", "___")}),
)
