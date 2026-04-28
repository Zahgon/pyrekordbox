# -*- coding: utf-8 -*-
# Author: Dylan Jones
# Date:   2023-02-01

import re
from pathlib import Path
from typing import List, Union

from . import structs
from .file import (
    FILES,
    DevSettingFile,
    DjmMySettingFile,
    MySetting2File,
    MySettingFile,
    SettingsFile,
)

RE_MYSETTING = re.compile(".*SETTING[0-9]?.DAT$")


def get_mysetting_paths(root: Union[str, Path], deep: bool = False) -> List[Path]:
    pass


def read_mysetting_file(path: Union[str, Path]) -> SettingsFile:
    pass
