"""Tuple58's default keymap. `fn` is held with the left thumb, for the right hand's arrows; `system` with the right one."""
from tuple_kb.core.firmware import Layer

LAYERS = (
    Layer("base", """
        Esc     1       2       3       4       5           6       7       8       9       0       `
        Tab     Q       W       E       R       T           Y       U       I       O       P       -
        LCtrl   A       S       D       F       G           H       J       K       L       ;       '
        LShift  Z       X       C       V       B           N       M       ,       .       /       RShift
                        LAlt    LGui    @fn     Space  [    ]  Enter   Bksp    @system RGui
    """),
    # On for a moment after a cartridge's ball moves. Its buttons are the two inner thumb keys, which seldom start a word or go with Ctrl:
    # whoever goes on typing gets letters. The middle one is on fn
    Layer("mouse", """
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
        ___     ___     ___     ___     ___     ___         ___     ___     ___     ___     ___     ___
                        ___     ___     ___     ___ Mouse2  Mouse1  ___ ___     ___     ___
    """),
    # Mouse buttons under the left hand, as the right one is on the trackpad. Alt and Gui once more, as the thumb that has them holds fn
    Layer("fn", """
        `       F1      F2      F3      F4      F5          F6      F7      F8      F9      F10     Esc
        Caps    F11     F12     ___     ___     ___         Home    PgDn    PgUp    End     PrtSc   =
        ___     ___     Mouse3  Mouse2  Mouse1  ___         Left    Down    Up      Right   Ins     \\
        ___     LAlt    LGui    ___     ___     ___         Prev    Play    Next    VolDown VolUp   Mute
                        ___     ___     ___     ___    ___  ___  ___    Del     ___     ___
    """),
    # What can't be undone by pressing it again is on its own: Boot at both lower corners, BtClear at the upper right one
    Layer("system", """
        xxx     Bt1     Bt2     Bt3     Bt4     Bt5         xxx     xxx     xxx     xxx     xxx     BtClear
        Unlock  xxx     Output  xxx     xxx     xxx         xxx     xxx     xxx     xxx     xxx     xxx
        ___     RgbOn   RgbNext RgbHue  RgbSat  xxx         xxx     xxx     xxx     xxx     xxx     xxx
        Boot    xxx     RgbDown RgbUp   RgbFast xxx         xxx     xxx     xxx     xxx     xxx     Boot
                        ___     ___     ___     ___    ___  ___  ___    ___     ___     ___
    """),
)
