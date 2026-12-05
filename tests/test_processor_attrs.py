"""Our processors must not overwrite FrameProcessor's own attributes.

Dec 6 03:58: ScriptFilter kept the last streamed character in `self._prev`, which is the
FrameProcessor's link to the processor before it. The first frame pushed upstream after a
reply then crashed (`'str' object has no attribute 'queue_frame'`), hundreds of errors a
second, and the bot went quiet. Unit tests passed: they never pushed anything upstream.
"""

import re
from pathlib import Path

from pipecat.processors.frame_processor import FrameProcessor

SRC = Path(__file__).resolve().parents[1] / "src" / "bumblebee"
RESERVED = {name for name in vars(FrameProcessor()) if name.startswith("_")}


def test_reserved_names_found():  # the guard below is only as good as this list
    assert {"_prev", "_next"} <= RESERVED


def test_no_processor_overwrites_frame_processor_attributes():
    clashes = []
    for path in [*SRC.glob("pipeline/*.py"), *SRC.glob("transports/*.py")]:
        for name in re.findall(r"self\.(_\w+)\s*(?::[^=\n]+)?=(?!=)", path.read_text()):
            if name in RESERVED:
                clashes.append(f"{path.name}: self.{name}")
    assert not clashes, clashes
