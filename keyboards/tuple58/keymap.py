"""Tuple58's default keymap. `fn` is held with the left thumb, for the right hand's arrows; `system` with the right one."""
from tuple_kb.core.firmware import Layer

LAYERS = (
    # The two inner thumb keys are mouse buttons, so no layer for them comes and goes. The left one is beside a pointer on the rhs
    Layer("base", """
        Esc     1       2       3       4       5           6       7       8       9       0       `
        Tab     Q       W       E       R       T           Y       U       I       O       P       -
        LCtrl   A       S       D       F       G           H       J       K       L       ;       '
        LShift  Z       X       C       V       B           N       M       ,       .       /       RShift
                        LAlt    LGui    @fn     Space Mouse2  Mouse1  Enter Bksp @system RAlt
    """, ("VolDown", "VolUp", "Mute")),
    # Mouse buttons under the left hand, as the right one is on the trackpad. Alt and Gui once more, as the thumb that has them holds fn
    Layer("fn", """
        `       F1      F2      F3      F4      F5          F6      F7      F8      F9      F10     Esc
        Caps    F11     F12     PrtSc   Ins     ___         Home    PgDn    PgUp    End     [       ]
        ___     ___     Mouse3  Mouse2  Mouse1  ___         Left    Down    Up      Right   =       \\
        ___     LAlt    LGui    ___     ___     ___         Prev    Play    Next    VolDown VolUp   Mute
                        ___     ___     ___     ___    ___  ___  ___    Del     @boot   ___
    """, ("WheelUp", "WheelDown", "Play")),
    # Lights and computers under the left hand, and under the right one how the pointing module behaves. That also moves slowly meanwhile
    Layer("system", """
        xxx     Bt1     Bt2     Bt3     Bt4     Bt5         xxx     xxx     xxx     xxx     xxx     xxx
        Unlock  xxx     Output  xxx     xxx     xxx         xxx     PtrLeft PtrFaster PtrRight PtrScrollFlip PtrReset
        ___     RgbOn   RgbNext RgbHue  RgbSat  xxx         xxx     PtrScrollSlower PtrSlower PtrScrollFaster xxx xxx
        ___     xxx     RgbDown RgbUp   RgbFast xxx         xxx     xxx     xxx     xxx     xxx     ___
                        ___     ___     @boot   ___    ___  ___  ___    ___     ___     ___
    """, ("ScreenDown", "ScreenUp", "___")),
    # What can't be undone by pressing it again takes both thumbs, on `fn` and `system`, and a corner
    Layer("boot", """
        xxx     xxx     xxx     xxx     xxx     xxx         xxx     xxx     xxx     xxx     xxx     BtClear
        xxx     xxx     xxx     xxx     xxx     xxx         xxx     xxx     xxx     xxx     xxx     xxx
        xxx     xxx     xxx     xxx     xxx     xxx         xxx     xxx     xxx     xxx     xxx     xxx
        Boot    xxx     xxx     xxx     xxx     xxx         xxx     xxx     xxx     xxx     xxx     Boot
                        xxx     xxx     ___     xxx    xxx  xxx  xxx    xxx     ___     xxx
    """),
)
