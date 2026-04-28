# -*- coding: utf-8 -*-
# Author: Dylan Jones
# Date:   2023-02-01

import logging
from abc import ABC
from pathlib import Path
from typing import Any, Sequence, Tuple, Union

import numpy as np
import numpy.typing as npt
from construct import Struct
from construct.lib.containers import Container

from . import structs

logger = logging.getLogger(__name__)


class StructNotInitializedError(Exception):
    """Raised when a struct is not initialized."""

    def __init__(self) -> None:
        super().__init__("Struct is not initialized!")


class BuildTagLengthError(Exception):
    def __init__(self, struct: Struct, len_data: int) -> None:
        super().__init__(
            f"`len_tag` ({struct.len_tag}) of '{struct.type}' does not "
            f"match the data-length ({len_data})!"
        )


class AbstractAnlzTag(ABC):
    """Abstract base class for struct handlers of Rekordbox analysis files."""

    type: str
    name: str
    LEN_HEADER: int = 0  # Expected value of `len_header`
    LEN_TAG: int = 0  # Expected value of `len_tag`

    def __init__(self, tag_data: bytes) -> None:
        self.struct: Union[Struct, None] = None
        if tag_data is not None:
            self.parse(tag_data)

    @property
    def content(self) -> Container:
        pass

    def _check_len_header(self) -> None:
        pass

    def _check_len_tag(self) -> None:
        pass

    def check_parse(self) -> None:
        pass

    def parse(self, tag_data: bytes) -> None:
        pass

    def build(self) -> bytes:
        pass

    def get(self) -> Container:
        pass

    def set(self, *args: Any, **kwargs: Any) -> None:
        pass

    def update_len(self) -> None:
        pass

    def __repr__(self) -> str:
        if self.struct is None:
            raise StructNotInitializedError()
        len_header = self.struct.len_header
        len_tag = self.struct.len_tag
        return f"{self.__class__.__name__}(len_header={len_header}, len_tag={len_tag})"

    def pformat(self) -> str:
        pass


def _parse_wf_preview(tag: structs.AnlzTag) -> Tuple[npt.NDArray[np.int8], npt.NDArray[np.int8]]:
    pass


class PQTZAnlzTag(AbstractAnlzTag):
    """Beat grid struct handler."""

    type = "PQTZ"
    name = "beat_grid"
    LEN_HEADER = 24

    @property
    def count(self) -> int:
        pass

    @property
    def beats(self) -> npt.NDArray[np.int8]:
        pass

    @property
    def bpms(self) -> npt.NDArray[np.float64]:
        pass

    @property
    def bpms_average(self) -> float:
        pass

    @property
    def bpms_unique(self) -> Any:
        pass

    @property
    def times(self) -> npt.NDArray[np.float64]:
        pass

    def get(self) -> Tuple[npt.NDArray[np.int8], npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        pass

    def get_beats(self) -> npt.NDArray[np.int8]:
        pass

    def get_bpms(self) -> npt.NDArray[np.float64]:
        pass

    def get_times(self) -> npt.NDArray[np.float64]:
        pass

    def set(self, beats: Sequence[int], bpms: Sequence[float], times: Sequence[float]) -> None:
        pass

    def set_beats(self, beats: Sequence[int]) -> None:
        pass

    def set_bpms(self, bpms: Sequence[float]) -> None:
        pass

    def set_times(self, times: Sequence[float]) -> None:
        pass

    def check_parse(self) -> None:
        pass

    def update_len(self) -> None:
        pass


class PQT2AnlzTag(AbstractAnlzTag):
    """Extended (nxs2) beat grid struct handler."""

    type = "PQT2"
    name = "beat_grid2"
    LEN_HEADER = 56

    count = 2

    @property
    def beats(self) -> npt.NDArray[np.int8]:
        pass

    @property
    def bpms(self) -> npt.NDArray[np.float64]:
        pass

    @property
    def times(self) -> npt.NDArray[np.float64]:
        pass

    @property
    def beat_grid_count(self) -> int:
        pass

    @property
    def bpms_unique(self) -> Any:
        pass

    def check_parse(self) -> None:
        pass

    def get(self) -> Tuple[npt.NDArray[np.int8], npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        pass

    def get_beats(self) -> npt.NDArray[np.int8]:
        pass

    def get_bpms(self) -> npt.NDArray[np.float64]:
        pass

    def get_times(self) -> npt.NDArray[np.float64]:
        pass

    def get_beat_grid(self) -> npt.NDArray[np.int8]:
        pass

    def set_beats(self, beats: Sequence[int]) -> None:
        pass

    def set_bpms(self, bpms: Sequence[float]) -> None:
        pass

    def set_times(self, times: Sequence[float]) -> None:
        pass

    def build(self) -> bytes:
        pass


class PCOBAnlzTag(AbstractAnlzTag):
    """Cue list struct handler."""

    type = "PCOB"
    name = "cue_list"
    LEN_HEADER = 24


class PCO2AnlzTag(AbstractAnlzTag):
    """Extended (nxs2) cue list struct handler."""

    type = "PCO2"
    name = "cue_list2"
    LEN_HEADER = 20


class PPTHAnlzTag(AbstractAnlzTag):
    """Path struct handler."""

    type = "PPTH"
    name = "path"
    LEN_HEADER = 16

    @property
    def path(self) -> str:
        pass

    def get(self) -> str:
        pass

    def set(self, path: Union[str, Path]) -> None:
        pass

    def update_len(self) -> None:
        pass


class PVBRAnlzTag(AbstractAnlzTag):
    """VBR struct handler."""

    type = "PVBR"
    name = "vbr"
    LEN_HEADER = 16
    LEN_TAG = 1620

    def get(self) -> npt.NDArray[np.uint64]:
        pass


class PSSIAnlzTag(AbstractAnlzTag):
    """Song structure struct handler."""

    type = "PSSI"
    name = "structure"
    LEN_HEADER = 32


class PWAVAnlzTag(AbstractAnlzTag):
    """Waveform preview struct handler."""

    type = "PWAV"
    name = "wf_preview"
    LEN_HEADER = 20

    def get(self) -> Tuple[npt.NDArray[np.int8], npt.NDArray[np.int8]]:
        pass


class PWV2AnlzTag(AbstractAnlzTag):
    """Tiny waveform preview struct handler."""

    type = "PWV2"
    name = "wf_tiny_preview"
    LEN_HEADER = 20

    def get(self) -> Tuple[npt.NDArray[np.int8], npt.NDArray[np.int8]]:
        pass


class PWV3AnlzTag(AbstractAnlzTag):
    """Waveform detail struct handler."""

    type = "PWV3"
    name = "wf_detail"
    LEN_HEADER = 24

    def get(self) -> Tuple[npt.NDArray[np.int8], npt.NDArray[np.int8]]:
        pass


class PWV4AnlzTag(AbstractAnlzTag):
    """Waveform color preview struct handler."""

    type = "PWV4"
    name = "wf_color"
    LEN_HEADER = 24

    def get(self) -> Tuple[npt.NDArray[np.int64], npt.NDArray[np.int64], npt.NDArray[np.int64]]:
        pass


class PWV5AnlzTag(AbstractAnlzTag):
    """Waveform color detail struct handler."""

    type = "PWV5"
    name = "wf_color_detail"
    LEN_HEADER = 24

    def get(self) -> Tuple[npt.NDArray[np.float64], npt.NDArray[np.int64]]:
        """Parse the Waveform Color Detail Tag (PWV5).

        The format of the entries is:

          f  e  d  c  b  a  9  8  7  6  5  4  3  2  1  0
        â”‚   red  â”‚  green â”‚  blue  â”‚    height    â”‚00 00â”‚
        """
        pass


class PWV6AnlzTag(AbstractAnlzTag):
    """PWV6 struct handler."""

    type = "PWV6"
    name = type
    LEN_HEADER = 20


class PWV7AnlzTag(AbstractAnlzTag):
    """PWV7 struct handler."""

    type = "PWV7"
    name = type
    LEN_HEADER = 24


class PWVCAnlzTag(AbstractAnlzTag):
    """PWVC struct handler."""

    type = "PWVC"
    name = type
    LEN_HEADER = 14


TAGS = {
    "PQTZ": PQTZAnlzTag,
    "PQT2": PQT2AnlzTag,
    "PCOB": PCOBAnlzTag,  # seen in both DAT and EXT files
    "PCO2": PCO2AnlzTag,  # seen in EXT files
    "PPTH": PPTHAnlzTag,
    "PVBR": PVBRAnlzTag,
    "PSSI": PSSIAnlzTag,  # seen in EXT files
    "PWAV": PWAVAnlzTag,
    "PWV2": PWV2AnlzTag,
    "PWV3": PWV3AnlzTag,  # seen in EXT files
    "PWV4": PWV4AnlzTag,  # seen in EXT files
    "PWV5": PWV5AnlzTag,  # seen in EXT files
    "PWV6": PWV6AnlzTag,  # seen in 2EX files
    "PWV7": PWV7AnlzTag,  # seen in 2EX files
    "PWVC": PWVCAnlzTag,  # seen in 2EX files
}
