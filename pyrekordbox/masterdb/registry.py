# -*- coding: utf-8 -*-
# Author: Dylan Jones
# Date:   2023-08-07

import logging
from contextlib import contextmanager
from datetime import datetime
from typing import TYPE_CHECKING, Any, Iterator, List, Tuple, Type

from sqlalchemy.orm.exc import ObjectDeletedError

if TYPE_CHECKING:
    from .database import MasterDatabase
    from .models import AgentRegistry


Instances = Any
RegistryUpdateItem = Tuple[Instances, str, str, Any]

logger = logging.getLogger(__name__)


class RekordboxAgentRegistry:
    """Rekordbox Agent Registry handler.

    The Rekordbox Agent Registry handler is responsible for tracking changes to the
    Rekordbox database. It is used to keep track of changes to the database,
    provide a history of changes and to update the global and individual
    USN (unique sequence number) values of the database entries.

    This object should *not* be instantiated directly. It is used by the
    :class:`RekordboxDatabase` class to track changes to the database.

    Parameters
    ----------
    db : RekordboxDatabase
        The Rekordbox database instance.
    """

    __update_sequence__: List[RegistryUpdateItem] = list()
    __update_history__: List[RegistryUpdateItem] = list()
    __enabled__ = True

    def __init__(self, db: "MasterDatabase") -> None:
        self.db = db

    @classmethod
    def on_update(cls, instance: Instances, key: str, value: Any) -> None:
        """Called when an instance of a database model is updated.

        Parameters
        ----------
        instance : tables.Base
            The table entry instance.
        key : str
            The name of the updated column.
        value : Any
            The new value of the updated column.
        """
        pass

    @classmethod
    def on_create(cls, instance: Instances) -> None:
        """Called when an instance of a database model is created.

        Parameters
        ----------
        instance : tables.Base
            The table entry instance.
        """
        pass

    @classmethod
    def on_delete(cls, instance: Instances) -> None:
        """Called when an instance of a database model is deleted.

        Parameters
        ----------
        instance : tables.Base
            The table entry instance.
        """
        pass

    @classmethod
    def on_move(cls, instances: Instances) -> None:
        """Called when instanced of a database model are moved.

        Parameters
        ----------
        instances : list[tables.Base]
            The table entry instance.
        """
        pass

    @classmethod
    def clear_buffer(cls) -> None:
        """Clears the update buffer and update history."""
        pass

    @classmethod
    def enable_tracking(cls) -> None:
        """Enables the tracking of database changes."""
        pass

    @classmethod
    def disable_tracking(cls) -> None:
        """Disables the tracking of database changes."""
        pass

    @classmethod
    @contextmanager
    def disabled(cls) -> Iterator[Type["RekordboxAgentRegistry"]]:
        """Context manager to temporarily disable the tracking of database changes.

        Examples
        --------
        >>> registry = RekordboxAgentRegistry(db)  # noqa
        >>> registry.__enabled__
        True

        >>> with registry.disabled():
        ...     print(registry.__enabled__)
        False
        """
        pass

    def get_registries(self) -> Any:
        """Returns all agent registries.

        Returns
        -------
        registries : list[tables.AgentRegistry]
        """
        pass

    def get_registry(self, key: str) -> Any:
        """Returns the agent registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).

        Returns
        -------
        registry : tables.AgentRegistry
        """
        pass

    def get_string(self, key: str) -> str:
        """Returns the string value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).

        Returns
        -------
        value : str
        """
        pass

    def get_text(self, key: str) -> str:
        """Returns the text value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).

        Returns
        -------
        value : str
        """
        pass

    def get_int(self, key: str) -> int:
        """Returns the integer value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).

        Returns
        -------
        value : int
        """
        pass

    def get_date(self, key: str) -> datetime:
        """Returns the date value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).

        Returns
        -------
        value : datetime.datetime
        """
        pass

    def set_string(self, key: str, value: str) -> None:
        """Sets the string value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).
        value : str
            The new value.
        """
        pass

    def set_text(self, key: str, value: str) -> None:
        """Sets the text value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).
        value : str
            The new value.
        """
        pass

    def set_int(self, key: str, value: int) -> None:
        """Sets the integer value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).
        value : int
            The new value.
        """
        pass

    def set_date(self, key: str, value: datetime) -> None:
        """Sets the date value of the registry with the given key.

        Parameters
        ----------
        key : str
            The registry identifier (`registry_id`).
        value : datetime.datetime
            The new value.
        """
        pass

    def get_local_update_count(self) -> int:
        """Returns the current global local USN (unique sequence number)."""
        pass

    def set_local_update_count(self, value: int) -> None:
        """Sets the global local USN (unique sequence number).

        Parameters
        ----------
        value : int
            The new USN value.
        """
        pass

    def increment_local_update_count(self, num: int = 1) -> int:
        """Increments the global local USN (unique sequence number) by the given number.

        Parameters
        ----------
        num : int, optional
            The number to increment the USN by. The default is 1.

        Returns
        -------
        usn: int
            The new global local USN.
        """
        pass

    def autoincrement_local_update_count(self, set_row_usn: bool = True) -> int:
        """Auto-increments the global local USN (unique sequence number).

        The number of changes in the update buffer is used to determine the
        number to increment the USN by. After the update the buffer is cleared.

        Parameters
        ----------
        set_row_usn : bool, optional
            If True the local USN of each database entry is updated with the
            corresponding value in the order the changes were made.

        Returns
        -------
        usn: int
            The new global local USN.
        """
        pass
