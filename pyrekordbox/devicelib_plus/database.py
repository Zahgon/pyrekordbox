# -*- coding: utf-8 -*-
# Author: Dylan Jones
# Date:   2025-08-13

import datetime
import logging
from pathlib import Path
from types import TracebackType
from typing import Any, Callable, Dict, Optional, Type, TypeVar, Union

from sqlalchemy import create_engine, event
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Query, Session

try:
    from sqlcipher3 import dbapi2 as sqlite3  # noqa

    _sqlcipher_available = True
except ImportError:  # pragma: no cover
    import sqlite3  # type: ignore[no-redef]

    _sqlcipher_available = False

from ..masterdb.models import DjmdContent
from ..utils import deobfuscate
from . import models

logger = logging.getLogger(__name__)

BLOB = b"PN_1dH8$oLJY)16j_RvM6qphWw`476>;C1cWmI#se(PG`j}~xAjlufj?`#0i{;=glh(SkW)y0>n?YEiD`l%t("

# Type aliases
PathLike = Union[str, Path]
T = TypeVar("T", bound=models.Base)
ParsedQuery = Union[T, Query[T], None]

# ID column names
ALBUM_ID = "album_id"
ARTIST_ID = "artist_id"
CATEGORY_ID = "category_id"
COLOR_ID = "color_id"
CONTENT_ID = "content_id"
CUE_ID = "cue_id"
GENRE_ID = "genre_id"
HISTORY_ID = "history_id"
HOT_CUE_BANK_LIST_ID = "hotCueBankList_id"
IMAGE_ID = "image_id"
KEY_ID = "key_id"
LABEL_ID = "label_id"
MENU_ITEM_ID = "menuItem_id"
MY_TAG_ID = "myTag_id"
PLAYLIST_ID = "playlist_id"
SORT_ID = "sort_id"


def _rename_id(kwargs: Dict[str, Any], name: str) -> Dict[str, Any]:
    """Renames the 'id' key to the corresponding id column name."""
    pass


def _parse_query_result(query: Query[T], id_column: str, kwargs: Dict[str, Any]) -> ParsedQuery[T]:
    pass


class SessionNotInitializedError(Exception):
    def __init__(self) -> None:
        super().__init__("Sqlite-session not intialized!")


class DeviceLibraryPlus:
    """Rekordbox Device Library Plus database handler.

    Parameters
    ----------
    path : str or Path
        The path of the `exportLibrary.db` database file.
    key : str, optional
        The database key. By default, pyrekordbox automatically uses a known key.
        This parameter is only required if the key fails.
    unlock: bool, optional
        Flag if the database needs to be decrypted. Set to False if you are opening
        an unencrypted test database.

    Attributes
    ----------
    engine : sqlalchemy.engine.Engine
        The SQLAlchemy engine instance for the Rekordbox v6 database.
    session : sqlalchemy.orm.Session
        The SQLAlchemy session instance bound to the engine.

    See Also
    --------
    pyrekordbox.device_lib_plus.models: Device Library Plus table definitions
    """

    def __init__(self, path: PathLike = None, key: str = "", unlock: bool = True):
        db_path: Path = Path(str(path))
        # make sure file exists
        if not db_path.exists():
            raise FileNotFoundError(f"File '{db_path}' does not exist!")
        # Open database
        if unlock:
            if not _sqlcipher_available:  # pragma: no cover
                raise ImportError("Could not unlock database: 'sqlcipher3' package not found")

            if not key:  # pragma: no cover
                key = deobfuscate(BLOB)
            elif not key.startswith("r8gd"):
                # Check if key looks like a valid key
                raise ValueError("The provided database key doesn't look valid!")

            # Unlock database and create engine
            logger.debug("Key: %s", key)
            url = f"sqlite+pysqlcipher://:{key}@/{db_path}?"
            engine = create_engine(url, module=sqlite3)
        else:
            engine = create_engine(f"sqlite:///{db_path}")

        self.engine = engine
        self.session: Optional[Session] = None
        self._events: Dict[str, Callable[[Any], None]] = dict()

        self.open()

    @property
    def no_autoflush(self) -> Any:
        """Creates a no-autoflush context."""
        pass

    def open(self) -> None:
        """Open the database by instantiating a new session using the SQLAchemy engine.

        A new session instance is only created if the session was closed previously.

        Examples
        --------
        >>> db = DeviceLibraryPlus()
        >>> db.close()
        >>> db.open()
        """
        pass

    def close(self) -> None:
        """Close the currently active session."""
        pass

    def __enter__(self) -> "DeviceLibraryPlus":
        return self

    def __exit__(
        self,
        type_: Optional[Type[BaseException]],
        value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        self.close()

    def register_event(self, identifier: str, fn: Callable[[Any], None]) -> None:
        """Registers a session event callback.

        Parameters
        ----------
        identifier : str
            The identifier of the event, for example 'before_flush', 'after_commit', ...
            See the SQLAlchemy documentation for a list of valid event identifiers.
        fn : callable
            The event callback method.
        """
        pass

    def unregister_event(self, identifier: str) -> None:
        """Removes an existing session event callback.

        Parameters
        ----------
        identifier : str
            The identifier of the event
        """
        pass

    def query(self, *entities: Any, **kwargs: Any) -> Any:
        """Creates a new SQL query for the given entities.

        Parameters
        ----------
        *entities : Base
            The table objects for which the query is created.
        **kwargs
            Arbitrary keyword arguments used for creating the query.

        Returns
        -------
        query : sqlalchemy.orm.query.Query
            The SQLAlchemy ``Query`` object.

        Examples
        --------
        Query the ``Content`` table

        >>> db = DeviceLibraryPlus()
        >>> query = db.query(Content)

        Query the `title` attribute of the ``Content`` table

        >>> db = DeviceLibraryPlus()
        >>> query = db.query(Content.title)
        """
        pass

    def add(self, instance: models.Base) -> None:
        """Add an element to the Rekordbox database.

        Parameters
        ----------
        instance : tables.Base
            The table entry to add.
        """
        pass

    def delete(self, instance: models.Base) -> None:
        """Delete an element from the Rekordbox database.

        Parameters
        ----------
        instance : tables.Base
            The table entry to delte.
        """
        pass

    def flush(self) -> None:
        """Flushes the buffer of the SQLAlchemy session instance."""
        pass

    def commit(self) -> None:
        """Commit the changes made to the database."""
        pass

    def rollback(self) -> None:
        """Rolls back the uncommited changes to the database."""
        pass

    # -- Table queries -----------------------------------------------------------------

    def get_album(self, **kwargs: Any) -> ParsedQuery[models.Album]:
        """Creates a filtered query for the ``Album`` table."""
        pass

    def get_artist(self, **kwargs: Any) -> ParsedQuery[models.Artist]:
        """Creates a filtered query for the ``Artist`` table."""
        pass

    def get_category(self, **kwargs: Any) -> ParsedQuery[models.Category]:
        """Creates a filtered query for the ``Category`` table."""
        pass

    def get_color(self, **kwargs: Any) -> ParsedQuery[models.Color]:
        """Creates a filtered query for the ``Color`` table."""
        pass

    def get_content(self, **kwargs: Any) -> ParsedQuery[models.Content]:
        """Creates a filtered query for the ``Content`` table."""
        pass

    def get_cue(self, **kwargs: Any) -> ParsedQuery[models.Cue]:
        """Creates a filtered query for the ``Cue`` table."""
        pass

    def get_genre(self, **kwargs: Any) -> ParsedQuery[models.Genre]:
        """Creates a filtered query for the ``Genre`` table."""
        pass

    def get_history(self, **kwargs: Any) -> ParsedQuery[models.History]:
        """Creates a filtered query for the ``History`` table."""
        pass

    def get_history_content(self, **kwargs: Any) -> Query[models.HistoryContent]:
        """Creates a filtered query for the ``HistoryContent`` table."""
        pass

    def get_hot_cue_banklist(self, **kwargs: Any) -> ParsedQuery[models.HotCueBankList]:
        """Creates a filtered query for the ``HotCueBankList`` table."""
        pass

    def get_hot_cue_banklist_cue(self, **kwargs: Any) -> Query[models.HotCueBankListCue]:
        """Creates a filtered query for the ``HotCueBankListCue`` table."""
        pass

    def get_image(self, **kwargs: Any) -> ParsedQuery[models.Image]:
        """Creates a filtered query for the ``Image`` table."""
        pass

    def get_key(self, **kwargs: Any) -> ParsedQuery[models.Key]:
        """Creates a filtered query for the ``Key`` table."""
        pass

    def get_label(self, **kwargs: Any) -> ParsedQuery[models.Label]:
        """Creates a filtered query for the ``Label`` table."""
        pass

    def get_menu_item(self, **kwargs: Any) -> ParsedQuery[models.MenuItem]:
        """Creates a filtered query for the ``MenuItem`` table."""
        pass

    def get_my_tag(self, **kwargs: Any) -> ParsedQuery[models.MyTag]:
        """Creates a filtered query for the ``MyTag`` table."""
        pass

    def get_my_tag_content(self, **kwargs: Any) -> Query[models.MyTagContent]:
        """Creates a filtered query for the ``MyTagContent`` table."""
        pass

    def get_playlist(self, **kwargs: Any) -> ParsedQuery[models.Playlist]:
        """Creates a filtered query for the ``Playlist`` table."""
        pass

    def get_playlist_content(self, **kwargs: Any) -> Query[models.PlaylistContent]:
        """Creates a filtered query for the ``PlaylistContent`` table."""
        pass

    def get_property(self, **kwargs: Any) -> Query[models.Property]:
        """Creates a filtered query for the ``Property`` table."""
        pass

    def get_recommended_like(self) -> Query[models.RecommendedLike]:
        """Creates a query for the ``RecommendedLike`` table."""
        pass

    def get_sort(self, **kwargs: Any) -> ParsedQuery[models.Sort]:
        """Creates a filtered query for the ``Sort`` table."""
        pass

    # -- Database updates --------------------------------------------------------------

    def add_album(
        self,
        name: str,
        artist_id: Optional[int] = None,
        image_id: Optional[int] = None,
        is_compilation: bool = False,
        search_string: Optional[str] = None,
    ) -> models.Album:
        """Create a new album entry in the database.

        Parameters
        ----------
        name : str
            The name of the album.
        artist_id : int, optional
            The ID of the artist associated with the album. If None, no artist is set.
        image_id : int, optional
            The ID of the album image. If None, no image is set.
        is_compilation : bool, optional
            Flag indicating if the album is a compilation. Defaults to False.
        search_string : str, optional
            A search string for the album. Defaults to None.

        Returns
        -------
        models.Album
            The newly created album object.
        """
        pass

    def add_artist(
        self,
        name: str,
        search_string: Optional[str] = None,
    ) -> models.Artist:
        """Create a new artist entry in the database.

        Parameters
        ----------
        name : str
            The name of the artist.
        search_string : str, optional
            A search string for the artist. Defaults to None.

        Returns
        -------
        models.Artist
            The newly created artist object.
        """
        pass

    def add_category(
        self,
        menu_item_id: int,
        seq: int,
        is_visible: bool = True,
    ) -> models.Category:
        """Create a new category entry in the database.

        Parameters
        ----------
        menu_item_id : int
            The ID of the menu item associated with the category.
        seq : int
            The sequence number of the category.
        is_visible : bool, optional
            Flag indicating if the category is visible. Defaults to True.

        Returns
        -------
        models.Category
            The newly created category object.
        """
        pass

    def add_color(self, name: str) -> models.Color:
        """Create a new color entry in the database.

        Parameters
        ----------
        name : str
            The name of the color.

        Returns
        -------
        models.Color
            The newly created color object.
        """
        pass

    def add_content(
        self,
        path: PathLike,
        file_type: int,
        bitrate: int = 0,
        bit_depth: int = 0,
        sampling_rate: int = 0,
        analysis_path: PathLike = None,
        **kwargs: Any,
    ) -> models.Content:
        """Create a new content entry in the database.

        Parameters
        ----------
        path : PathLike
            The path to the content file.
        file_type : int
            The type of the content file.
        bitrate : int, optional
            The bitrate of the content file. Defaults to 0.
        bit_depth : int, optional
            The bit depth of the content file. Defaults to 0.
        sampling_rate : int, optional
            The sampling rate of the content file. Defaults to 0.
        analysis_path : PathLike, optional
            The path to the analysis data file on the device. Defaults to None.
        **kwargs : Any
            Arbitrary keyword arguments used to set additional attributes of the content.

        Returns
        -------
        models.Content
            The newly created content object.
        """
        pass

    def add_content_from_db(self, path: PathLike, djmd_content: DjmdContent) -> models.Content:
        """Create a new content entry in the database from a DjmdContent object.

        Parameters
        ----------
        path : PathLike
            The path to the content file.
        djmd_content : DjmdContent
            The DjmdContent object containing the content data.

        Returns
        -------
        models.Content
            The newly created content object.
        """
        pass

    # TODO: Add cue

    def add_genre(self, name: str) -> models.Genre:
        """Create a new genre entry in the database.

        Parameters
        ----------
        name : str
            The name of the genre.

        Returns
        -------
        models.Genre
            The newly created genre object.
        """
        pass

    # TODO: Add hotCueBankList
    # TODO: Add hotCueBankListCue

    def add_image(self, path: Path) -> models.Image:
        """Create a new image entry in the database.

        Parameters
        ----------
        path : Path
            The path to the image file.

        Returns
        -------
        models.Image
            The newly created image object.
        """
        pass

    def add_key(self, name: str) -> models.Key:
        """Create a new key entry in the database.

        Parameters
        ----------
        name : str
            The name of the key.

        Returns
        -------
        models.Key
            The newly created key object.
        """
        pass

    def add_label(self, name: str) -> models.Label:
        """Create a new label entry in the database.

        Parameters
        ----------
        name : str
            The name of the label.

        Returns
        -------
        models.Label
            The newly created label object.
        """
        pass

    def add_menu_item(self, kind: int, name: str) -> models.MenuItem:
        """Create a new menu item entry in the database.

        Parameters
        ----------
        kind : int
            The kind of the menu item.
        name : str
            The name of the menu item.

        Returns
        -------
        models.MenuItem
            The newly created menu item object.
        """
        pass

    def add_my_tag(
        self,
        name: str,
        seq: int = None,
        attribute: int = 0,
        parent_id: int = 0,
    ) -> models.MyTag:
        """Create a new MyTag entry in the database.

        Parameters
        ----------
        name : str
            The name of the MyTag.
        seq : int, optional
            The sequence number of the MyTag. If None, the new myTag entry will be added to the
            end of the parent myTag. Defaults to None.
        attribute : int, optional
            The attribute of the MyTag. Defaults to 0.
        parent_id : int, optional
            The ID of the parent MyTag. Defaults to 0, which means the MyTag is a top-level tag.

        Returns
        -------
        models.MyTag
            The newly created MyTag object.
        """
        pass

    def add_my_tag_content(self, my_tag_id: int, content_id: int) -> models.MyTagContent:
        """Create a new MyTagContent entry in the database.

        Parameters
        ----------
        my_tag_id : int
            The ID of the MyTag associated with the content.
        content_id : int
            The ID of the content associated with the MyTag.

        Returns
        -------
        models.MyTagContent
            The newly created MyTagContent object.
        """
        pass

    def _add_playlist(
        self,
        name: str,
        attribute: int,
        seq: int = None,
        parent_id: int = 0,
        image_id: int = None,
    ) -> models.Playlist:
        """Create a new playlist entry in the database.

        Parameters
        ----------
        name : str
            The name of the playlist.
        attribute : int
            The attribute of the playlist.
        seq : int, optional
            The sequence number of the playlist. If None, the new playlist entry will be added to
            the end of the parent playlist. Defaults to None.
        parent_id : int, optional
            The ID of the parent playlist. Defaults to 0, which means the playlist is a top-level
             playlist.
        image_id : int, optional
            The ID of the playlist image. Defaults to None, which means no image is set.

        Returns
        -------
        models.Playlist
            The newly created playlist object.
        """
        pass

    def add_playlist(
        self,
        name: str,
        seq: int = None,
        parent_id: int = 0,
        image_id: int = None,
    ) -> models.Playlist:
        """Create a new playlist entry in the database.

        Parameters
        ----------
        name : str
            The name of the playlist.
        seq : int, optional
            The sequence number of the playlist. If None, the new playlist entry will be added to
            the end of the parent playlist. Defaults to None.
        parent_id : int, optional
            The ID of the parent playlist. Defaults to 0, which means the playlist is a top-level
            playlist.
        image_id : int, optional
            The ID of the playlist image. Defaults to None, which means no image is set.

        Returns
        -------
        models.Playlist
            The newly created playlist object.
        """
        pass

    def add_playlist_folder(
        self,
        name: str,
        seq: int = None,
        parent_id: int = 0,
    ) -> models.Playlist:
        """Create a new playlist folder entry in the database.

        Parameters
        ----------
        name : str
            The name of the playlist.
        seq : int, optional
            The sequence number of the playlist. If None, the new playlist entry will be added to
            the end of the parent playlist. Defaults to None.
        parent_id : int, optional
            The ID of the parent playlist. Defaults to 0, which means the playlist is a top-level
            playlist.

        Returns
        -------
        models.Playlist
            The newly created playlist object.
        """
        pass

    def add_playlist_content(
        self, playlist_id: int, content_id: int, seq: int = None
    ) -> models.PlaylistContent:
        """Create a new playlist content entry in the database.

        Parameters
        ----------
        playlist_id : int
            The ID of the playlist associated with the content.
        content_id : int
            The ID of the content associated with the playlist.
        seq : int, optional
            The sequence number of the content in the playlist.
            If None, it will be set to the next available sequence number.

        Returns
        -------
        models.PlaylistContent
            The newly created playlist content object.
        """
        pass

    def add_property(
        self,
        my_tag_master_dbid: int,
        device_name: str = "",
        db_version: int = 1000,
        background_color_type: int = 0,
    ) -> models.Property:
        """Create a new property entry in the database.

        Parameters
        ----------
        my_tag_master_dbid : int
            The MyTag master database ID.
        device_name : str, optional
            The device name of the property. Defaults to an empty string.
        db_version : int, optional
            The database version. Defaults to 1000.
        background_color_type : int, optional
            The background color type. Defaults to 0.

        Returns
        -------
        models.Property
            The newly created property object.
        """
        pass

    def update_content_count(self) -> None:
        """Update the content count in the property table."""
        pass

    def add_recommended_like(
        self, content_id_1: int, content_id_2: int, rating: int
    ) -> models.RecommendedLike:
        """Create a new recommended like entry in the database.

        Parameters
        ----------
        content_id_1 : int
            The ID of the first content.
        content_id_2 : int
            The ID of the second content.
        rating : int
            The rating of the recommendation.

        Returns
        -------
        models.RecommendedLike
            The newly created recommended like object.
        """
        pass

    def add_sort(
        self,
        menu_item_id: int,
        seq: int,
        is_visible: bool = True,
        is_selected_as_column: bool = False,
    ) -> models.Sort:
        """Create a new sort entry in the database.

        Parameters
        ----------
        menu_item_id : int
            The ID of the menu item associated with the sort.
        seq : int
            The sequence number of the sort.
        is_visible : bool, optional
            Flag indicating if the sort is visible. Defaults to True.
        is_selected_as_column : bool, optional
            The selected as sub-column flag of the sort entry. Defaults to False.

        Returns
        -------
        models.Sort
            The newly created sort object.
        """
        pass

    # ----------------------------------------------------------------------------------

    def to_dict(self, verbose: bool = False) -> Dict[str, Any]:
        """Convert the database to a dictionary.

        Parameters
        ----------
        verbose: bool, optional
            If True, print the name of the table that is currently converted.

        Returns
        -------
        dict
            A dictionary containing the database tables as keys and the table data as
            a list of dicts.
        """
        pass

    def to_json(
        self, file: PathLike, indent: int = 4, sort_keys: bool = True, verbose: bool = False
    ) -> None:
        """Convert the database to a JSON file."""
        pass
