"""Copy this folder to plugins/modules/<your_module>/ and change what is below. docs/plugins.md explains each field."""
from tuple_kb.core import parts
from tuple_kb.core.firmware import Qmk, Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

PLUGIN = Plugin(
    id="template",                                  # the folder's name, with - for _
    kind=Kind.MODULE,
    title="a 20 mm square I2C sensor",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    needs=Needs(signals=(S.SDA, S.SCL), current_ma={"3V3": 5.0}, i2c=(0x10,)),
    parts={"module-connector": parts.PORT_CONNECTOR},
    outline=((-10, -10), (10, -10), (10, 10), (-10, 10)),
)
