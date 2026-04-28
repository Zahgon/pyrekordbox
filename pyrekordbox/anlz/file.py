# -*- coding: utf-8 -*-
# Author: Dylan Jones
# Date:   2023-02-01

import logging
from collections import abc
from pathlib import Path
from typing import Any, Iterator, List, Union

from construct import Int16ub, Struct

from . import structs
from .tags import TAGS, AbstractAnlzTag, StructNotInitializedError

logger = logging.getLogger(__name__)

XOR_MASK = bytearray.fromhex("CB E1 EE FA E5 EE AD EE E9 D2 E9 EB E1 E9 F3 E8 E9 F4 E1")


class BuildFileLengthError(Exception):
    def __init__(self, struct: Struct, len_data: int) -> None:
        super().__init__(
            f"`len_file` ({struct.len_file}) of '{struct.type}' does not "
            f"match the data-length ({len_data})!"
        )


class AnlzFile(abc.Mapping):  # type: ignore[type-arg]
    """Rekordbox `ANLZnnnn.xxx` binary file handler."""

    def __init__(self) -> None:
        self._path: str = ""
        self.file_header: Union[Struct, None] = None
        self.tags: List[AbstractAnlzTag] = list()

    @property
    def num_tags(self) -> int:
        pass

    @property
    def tag_types(self) -> List[str]:
        pass

    @property
    def path(self) -> str:
        pass

    @classmethod
    def parse(cls, data: bytes) -> "AnlzFile":
        """Parses the in-memory data of a Rekordbox analysis binary file.

        Parameters
        ----------
        data : bytes
            The in-memory binary contents of a Rekordbox analysis file.

        Returns
        -------
        self : AnlzFile
            The new instance with the parsed file content.
        """
        pass

    @classmethod
    def parse_file(cls, path: Union[str, Path]) -> "AnlzFile":
        """Reads and parses a Rekordbox analysis binary file.

        Parameters
        ----------
        path : str or Path
            The path of a Rekordbox analysis file which is used to read
            the file contents before parsing the binary data.

        Returns
        -------
        self : AnlzFile
            The new instance with the parsed file content.

        See Also
        --------
        AnlzFile.parse: Parses the data of a Rekordbox analysis file.
        """
        pass

    def _parse(self, data: bytes) -> None:
        pass

    def update_len(self) -> None:
        # Update struct lengths
        pass

    def build(self) -> bytes:
        pass

    def save(self, path: Union[str, Path] = "") -> None:
        pass

    def get_tag(self, key: str) -> AbstractAnlzTag:
        pass

    def getall_tags(self, key: str) -> List[AbstractAnlzTag]:
        pass

    def get(self, key: str) -> Any:  # type: ignore[override]
        pass

    def getall(self, key: str) -> List[Any]:
        pass

    def __len__(self) -> int:
        return len(self.keys())

    def __iter__(self) -> Iterator[str]:
        return iter(set(tag.type for tag in self.tags))

    def __getitem__(self, item: str) -> List[AbstractAnlzTag]:
        if item.isupper() and len(item) == 4:
            return [tag for tag in self.tags if tag.type == item]
        else:
            return [tag for tag in self.tags if tag.name == item]

    def __contains__(self, item: str) -> bool:  # type: ignore[override]
        if item.isupper() and len(item) == 4:
            for tag in self.tags:
                if item == tag.type:
                    return True
        else:
            for tag in self.tags:
                if item == tag.name:
                    return True
        return False

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.tag_types})"

    def set_path(self, path: Union[Path, str]) -> None:
        pass
