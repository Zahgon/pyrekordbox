# -*- coding: utf-8 -*-
# Author: Dylan Jones
# Date:   2023-08-13

import datetime
import logging
import secrets
from pathlib import Path
from types import TracebackType
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Union
from uuid import uuid4

from sqlalchemy import MetaData, create_engine, event, or_, select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Query, Session
from sqlalchemy.sql.sqltypes import DateTime, String

from ..anlz import AnlzFile, get_anlz_paths, read_anlz_files  # type: ignore[attr-defined]
from ..config import get_config
from ..utils import deobfuscate, get_rekordbox_pid, warn_deprecated
from . import models
from .aux_files import MasterPlaylistXml
from .models import DjmdContent, DjmdPlaylist, DjmdSongPlaylist, FileType, PlaylistType
from .registry import RekordboxAgentRegistry
from .smartlist import SmartList

try:
    from sqlcipher3 import dbapi2 as sqlite3  # noqa

    _sqlcipher_available = True
except ImportError:  # pragma: no cover
    import sqlite3  # type: ignore[no-redef]

    _sqlcipher_available = False

SPECIAL_PLAYLIST_IDS = [
    "100000",  # Cloud Library Sync
    "200000",  # CUE Analysis Playlist
]

BLOB = b"PN_Pq^*N>(JYe*u^8;Yg76HuZ<mR13S?=>)b9;DpoTXV(6ItkU`}8*m6tx_I{Solh_N#dfe{v="

logger = logging.getLogger(__name__)

PathLike = Union[str, Path]
ContentLike = Union[DjmdContent, int, str]
PlaylistLike = Union[DjmdPlaylist, int, str]
T = TypeVar("T", bound=models.Base)


def _parse_query_result(query: Query[T], kwargs: Dict[str, Any]) -> Any:
    pass


class SessionNotInitializedError(Exception):
    def __init__(self) -> None:
        super().__init__("Sqlite-session not intialized!")


class MasterDatabase:
    """Rekordbox v6 master.db database handler.

    Parameters
    ----------
    path : str or Path, optional
        The path of the Rekordbox v6 database file. By default, pyrekordbox
        automatically finds the Rekordbox v6 master.db database file.
        This parameter is only required for opening other databases or if the
        configuration fails.
    db_dir: str, optional
        The path of the Rekordbox v6 database directory. By default, pyrekordbox
        automatically finds the Rekordbox v6 database directory. Usually this is also
        the root directory of the analysis files. This parameter is only required for
        finding the analysis root directory if you are opening a database, that is
        stored somewhere else.
    key : str, optional
        The database key. By default, pyrekordbox automatically reads the database
        key from the Rekordbox v6 configuration file. This parameter is only required
        if the key extraction fails.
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
    pyrekordbox.db6.models: Rekordbox v6 database table definitions
    create_rekordbox_engine: Creates the SQLAlchemy engine for the Rekordbox v6 database

    Examples
    --------
    Pyrekordbox automatically finds the Rekordbox v6 master.db database file and
    opens it when initializing the object:

    >>> db = MasterDatabase()

    Use the included getters for querying the database:

    >>> db.get_content()[0]
    <DjmdContent(40110712   Title=NOISE)>
    """

    def __init__(
        self, path: PathLike = None, db_dir: PathLike = "", key: str = "", unlock: bool = True
    ):
        # get config of latest supported version
        rb_config = get_config("rekordbox7")
        if not rb_config:
            rb_config = get_config("rekordbox6")

        pid = get_rekordbox_pid()
        if pid:
            logger.warning("Rekordbox is running!")

        if not path:
            # Get path from the RB config
            path = rb_config.get("db_path", "")
            if not path:
                pdir = get_config("pioneer", "install_dir")
                raise FileNotFoundError(f"No Rekordbox v6/v7 directory found in '{pdir}'")
        db_path: Path = Path(path)
        # make sure file exists
        if not db_path.exists():
            raise FileNotFoundError(f"File '{db_path}' does not exist!")
        # Open database
        if unlock:
            if not _sqlcipher_available:  # pragma: no cover
                raise ImportError("Could not unlock database: 'sqlcipher3' package not found")

            if not key:  # pragma: no cover
                key = deobfuscate(BLOB)
            elif not key.startswith("402fd"):
                # Check if key looks like a valid key
                raise ValueError("The provided database key doesn't look valid!")

            # Unlock database and create engine
            logger.debug("Key: %s", key)
            url = f"sqlite+pysqlcipher://:{key}@/{db_path}?"
            engine = create_engine(url, module=sqlite3)
        else:
            engine = create_engine(f"sqlite:///{db_path}")

        if not db_dir:
            db_dir = db_path.parent
        db_directory: Path = Path(db_dir)
        if not db_directory.exists():
            raise FileNotFoundError(f"Database directory '{db_directory}' does not exist!")

        self.engine = engine
        self.session: Optional[Session] = None

        self.registry = RekordboxAgentRegistry(self)
        self._events: Dict[str, Callable[[Any], None]] = dict()
        self.playlist_xml: Optional[MasterPlaylistXml]
        try:
            self.playlist_xml = MasterPlaylistXml(db_dir=db_directory)
        except FileNotFoundError:
            logger.warning(f"No masterPlaylists6.xml found in {db_directory}")
            self.playlist_xml = None

        self._db_dir = db_directory
        self._share_dir: Path = db_directory / "share"

        self.open()

    @property
    def no_autoflush(self) -> Any:
        """Creates a no-autoflush context."""
        pass

    @property
    def db_directory(self) -> Path:
        pass

    @property
    def share_directory(self) -> Path:
        pass

    def open(self) -> None:
        """Open the database by instantiating a new session using the SQLAchemy engine.

        A new session instance is only created if the session was closed previously.

        Examples
        --------
        >>> db = MasterDatabase()
        >>> db.close()
        >>> db.open()
        """
        pass

    def close(self) -> None:
        """Close the currently active session."""
        pass

    def __enter__(self) -> "MasterDatabase":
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
        Query the ``DjmdContent`` table

        >>> db = MasterDatabase()
        >>> query = db.query(DjmdContent)

        Query the `Title` attribute of the ``DjmdContent`` table

        >>> db = MasterDatabase()
        >>> query = db.query(DjmdContent.Title)
        """
        pass

    def add(self, instance: models.Base) -> None:
        """Add an element to the Rekordbox database.

        Parameters
        ----------
        instance : models.Base
            The table entry to add.
        """
        pass

    def delete(self, instance: models.Base) -> None:
        """Delete an element from the Rekordbox database.

        Parameters
        ----------
        instance : models.Base
            The table entry to delte.
        """
        pass

    def get_local_usn(self) -> int:
        """Returns the local sequence number (update count) of Rekordbox.

        Any changes made to the `Djmd...` models increments the local update count of
        Rekordbox. The ``usn`` entry of the changed row is set to the corresponding
        update count.

        Returns
        -------
        usn : int
            The value of the local update count.
        """
        pass

    def set_local_usn(self, usn: int) -> None:
        """Sets the local sequence number (update count) of Rekordbox.

        Parameters
        ----------
        usn : int or str
            The new update sequence number.
        """
        pass

    def increment_local_usn(self, num: int = 1) -> int:
        """Increments the local update sequence number (update count) of Rekordbox.

        Parameters
        ----------
        num : int, optional
            The number of times to increment the update counter. By default, the counter
            is incremented by 1.

        Returns
        -------
        usn : int
            The value of the incremented local update count.

        Examples
        --------
        >>> db = MasterDatabase()
        >>> db.get_local_usn()
        70500

        >>> db.increment_local_usn()
        70501

        >>> db.get_local_usn()
        70501
        """
        pass

    def autoincrement_usn(self, set_row_usn: bool = True) -> int:
        """Auto-increments the local USN for all uncommited changes.

        Parameters
        ----------
        set_row_usn : bool, optional
            If True, set the ``rb_local_usn`` value of updated or added rows according
            to the uncommited update sequence.

        Returns
        -------
        new_usn : int
            The new local update sequence number after applying all updates.

        Examples
        --------
        >>> db = MasterDatabase()
        >>> db.get_local_usn()
        70500

        >>> content = db.get_content().first()
        >>> playlist = db.get_playlist().first()
        >>> content.Title = "New Title"
        >>> playlist.Name = "New Name"
        >>> db.autoincrement_usn(set_row_usn=True)
        >>> db.get_local_usn()
        70502
        """
        pass

    def flush(self) -> None:
        """Flushes the buffer of the SQLAlchemy session instance."""
        pass

    def commit(self, autoinc: bool = True) -> None:
        """Commit the changes made to the database.

        Parameters
        ----------
        autoinc : bool, optional
            If True, auto-increment the local and row USN's before commiting the
            changes made to the database.

        See Also
        --------
        autoincrement_usn : Auto-increments the local Rekordbox USN's.
        """
        pass

    def rollback(self) -> None:
        """Rolls back the uncommited changes to the database."""
        pass

    # -- Table queries -----------------------------------------------------------------

    def get_active_censor(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdActiveCensor`` table."""
        pass

    def get_album(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdAlbum`` table."""
        pass

    def get_artist(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdArtist`` table."""
        pass

    def get_category(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdCategory`` table."""
        pass

    def get_color(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdColor`` table."""
        pass

    def get_content(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdContent`` table."""
        pass

    # noinspection PyUnresolvedReferences
    def search_content(self, text: str) -> List[DjmdContent]:
        """Searches the contents of the ``DjmdContent`` table.

        The search is case-insensitive and includes the following collumns of the
        ``DjmdContent`` table:

        - `Album`
        - `Artist`
        - `Commnt`
        - `Composer`
        - `Genre`
        - `Key`
        - `OrgArtist`
        - `Remixer`

        Parameters
        ----------
        text : str
            The search text.

        Returns
        -------
        results : list[DjmdContent]
            The resulting content elements.
        """
        pass

    def get_cue(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdCue`` table."""
        pass

    def get_device(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdDevice`` table."""
        pass

    def get_genre(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdGenre`` table."""
        pass

    def get_history(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdHistory`` table."""
        pass

    def get_history_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongHistory`` table."""
        pass

    def get_hot_cue_banklist(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdHotCueBanklist`` table."""
        pass

    def get_hot_cue_banklist_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongHotCueBanklist`` table."""
        pass

    def get_key(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdKey`` table."""
        pass

    def get_label(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdLabel`` table."""
        pass

    def get_menu_items(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdMenuItems`` table."""
        pass

    def get_mixer_param(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdMixerParam`` table."""
        pass

    def get_my_tag(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdMyTag`` table."""
        pass

    def get_my_tag_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongMyTag`` table."""
        pass

    def get_playlist(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdPlaylist`` table."""
        pass

    def get_playlist_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongPlaylist`` table."""
        pass

    def get_playlist_contents(self, playlist: PlaylistLike, *entities: models.Base) -> Any:
        """Return the contents of a regular or smart playlist.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist instance. Can either be a :class:`DjmdPlaylist`
            object or a playlist ID.
        *entities : Base
            The table objects for which the query is created. If no entities
            are given, the query will return the :class:`DjmdContent` objects.

        Returns
        -------
        query : sqlalchemy.orm.query.Query
            The SQLAlchemy ``Query`` object. The query contains the content instances
            or the selected columns if ``entities`` are given.

        Examples
        --------
        Return the content instances in the playlist

        >>> db = MasterDatabase()
        >>> pl = db.get_playlist(Name="My Playlist").one()
        >>> db.get_playlist_contents(pl).all()
        [<DjmdContent(12345678   Title=Title1)>, <DjmdContent(23456789   Title=Title2)>]

        Return only the content IDs

        >>> db.get_playlist_contents(pl, DjmdContent.ID).all()
        [('12345678',), ('23456789',)]
        """
        pass

    def get_property(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdProperty`` table."""
        pass

    def get_related_tracks(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdRelatedTracks`` table."""
        pass

    def get_related_tracks_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongRelatedTracks`` table."""
        pass

    def get_sampler(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSampler`` table."""
        pass

    def get_sampler_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongSampler`` table."""
        pass

    def get_tag_list_songs(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSongTagList`` table."""
        pass

    def get_sort(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``DjmdSort`` table."""
        pass

    def get_agent_registry(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``AgentRegistry`` table."""
        pass

    def get_cloud_agent_registry(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``CloudAgentRegistry`` table."""
        pass

    def get_content_active_censor(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``ContentActiveCensor`` table."""
        pass

    def get_content_cue(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``ContentCue`` table."""
        pass

    def get_content_file(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``ContentFile`` table."""
        pass

    def get_hot_cue_banklist_cue(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``HotCueBanklistCue`` table."""
        pass

    def get_image_file(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``ImageFile`` table."""
        pass

    def get_setting_file(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``SettingFile`` table."""
        pass

    def get_uuid_map(self, **kwargs: Any) -> Any:
        """Creates a filtered query for the ``UuidIDMap`` table."""
        pass

    # -- Database updates --------------------------------------------------------------

    def generate_unused_id(
        self, table: Type[models.Base], is_28_bit: bool = True, id_field_name: str = "ID"
    ) -> int:
        """Generates an unused ID for the given table."""
        pass

    def add_to_playlist(
        self, playlist: PlaylistLike, content: ContentLike, track_no: int = None
    ) -> models.DjmdSongPlaylist:
        """Adds a track to a playlist.

        Creates a new :class:`DjmdSongPlaylist` object corresponding to the given
        content and adds it to the playlist.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist to add the track to. Can either be a :class:`DjmdPlaylist`
            object or a playlist ID.
        content : DjmdContent or int or str
            The content to add to the playlist. Can either be a :class:`DjmdContent`
            object or a content ID.
        track_no : int, optional
            The track number to add the content to. If not specified, the track
            will be added to the end of the playlist.

        Returns
        -------
        song: DjmdSongPlaylist
            The song playlist object that was created from the content.

        Raises
        ------
        ValueError : If the playlist is a folder or smart playlist.
        ValueError : If the track number is less than 1 or to large.

        Examples
        --------
        Add a track to the end of a playlist:

        >>> db = MasterDatabase()
        >>> cid = 12345  # Content ID
        >>> pid = 56789  # Playlist ID
        >>> db.add_to_playlist(pid, cid)
        <DjmdSongPlaylist(c803dfde-2236-4659-b3d7-e57221663375)>

        Add a track to the beginning of a playlist:

        >>> new_song = db.add_to_playlist(pid, cid, track_no=1)
        >>> new_song.TrackNo
        1
        """
        pass

    def remove_from_playlist(
        self,
        playlist: PlaylistLike,
        song: Union[models.DjmdSongPlaylist, int, str],
    ) -> None:
        """Removes a track from a playlist.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist to remove the track from. Can either be a :class:`DjmdPlaylist`
            object or a playlist ID.
        song : DjmdSongPlaylist or int or str
            The song to remove from the playlist. Can either be a
            :class:`DjmdSongPlaylist` object or a song ID.

        Examples
        --------
        Remove a track from a playlist:

        >>> db = MasterDatabase()
        >>> pid = 56789
        >>> pl = db.get_playlist(ID=pid)
        >>> song = pl.Songs[0]
        >>> db.remove_from_playlist(pl, song)
        """
        pass

    def move_song_in_playlist(
        self,
        playlist: PlaylistLike,
        song: Union[models.DjmdSongPlaylist, int, str],
        new_track_no: int,
    ) -> None:
        """Sets a new track number of a song.

        Also updates the track numbers of the other songs in the playlist.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist the track is in. Can either be a :class:`DjmdPlaylist`
            object or a playlist ID.
        song : DjmdSongPlaylist or int or str
            The song to move inside the playlist. Can either be a
            :class:`DjmdSongPlaylist` object or a song ID.
        new_track_no : int
            The new track number of the song. Must be greater than 0 and less than
            the number of songs in the playlist.

        Examples
        --------
        Take a playlist containing a few tracks:

        >>> db = MasterDatabase()
        >>> pid = 56789
        >>> pl = db.get_playlist(ID=pid)
        >>> songs = sorted(pl.Songs, key=lambda x: x.TrackNo)
        >>> [s.Content.Title for s in songs]  # noqa
        ['Demo Track 1', 'Demo Track 2', 'HORN', 'NOISE']

        Move a track forward in a playlist:

        >>> song = songs[2]
        >>> db.move_song_in_playlist(pl, song, new_track_no=1)
        >>> [s.Content.Title for s in sorted(pl.Songs, key=lambda x: x.TrackNo)]  # noqa
        ['HORN', 'Demo Track 1', 'Demo Track 2', 'NOISE']

        Move a track backward in a playlist:

        >>> song = songs[1]
        >>> db.move_song_in_playlist(pl, song, new_track_no=4)
        >>> [s.Content.Title for s in sorted(pl.Songs, key=lambda x: x.TrackNo)]  # noqa
        ['Demo Track 1', 'HORN', 'NOISE', 'Demo Track 2']
        """
        pass

    def _create_playlist(
        self,
        name: str,
        seq: Optional[int],
        image_path: Optional[str],
        parent: Optional[PlaylistLike],
        smart_list: Optional[SmartList] = None,
        attribute: int = None,
    ) -> DjmdPlaylist:
        """Creates a new playlist object."""
        pass

    def create_playlist(
        self, name: str, parent: PlaylistLike = None, seq: int = None, image_path: str = None
    ) -> DjmdPlaylist:
        """Creates a new playlist in the database.

        Parameters
        ----------
        name : str
            The name of the new playlist.
        parent : DjmdPlaylist or int or str, optional
            The parent playlist of the new playlist. If not given, the playlist will be
            added to the root playlist. Can either be a :class:`DjmdPlaylist` object or
            a playlist ID.
        seq : int, optional
            The sequence number of the new playlist. If not given, the playlist will be
            added at the end of the parent playlist.
        image_path : str, optional
            The path to the image file of the new playlist.

        Returns
        -------
        playlist : DjmdPlaylist
            The newly created playlist.

        Raises
        ------
        ValueError : If the parent playlist is not a folder.
        ValueError : If the sequence number is less than 1 or to large.

        Examples
        --------
        Create a new playlist in the root playlist:

        >>> db = MasterDatabase()
        >>> pl = db.create_playlist("My Playlist")
        >>> pl.ParentID
        'root'

        Create a new playlist in a folder:

        >>> folder = db.get_playlist(Name="My Folder").one()
        >>> pl = db.create_playlist("My Playlist", parent=folder)
        >>> pl.ParentID
        '123456'
        """
        pass

    def create_playlist_folder(
        self, name: str, parent: PlaylistLike = None, seq: int = None, image_path: str = None
    ) -> DjmdPlaylist:
        """Creates a new playlist folder in the database.

        Parameters
        ----------
        name : str
            The name of the new playlist folder.
        parent : DjmdPlaylist or int or str, optional
            The parent playlist of the new folder. If not given, the playlist will be
            added to the root playlist. Can either be a :class:`DjmdPlaylist` object or
            a playlist ID.
        seq : int, optional
            The sequence number of the new folder. If not given, the playlist will be
            added at the end of the parent playlist.
        image_path : str, optional
            The path to the image file of the new playlist.

        Returns
        -------
        playlist_folder : DjmdPlaylist
            The newly created playlist folder.

        Examples
        --------
        Create a new playlist folder in the root playlist:

        >>> db = MasterDatabase()
        >>> folder1 = db.create_playlist_folder("My Playlist Folder")
        >>> folder1.ParentID
        'root'

        Create a new playlist folder in the other folder:

        >>> folder2 = db.create_playlist("My Playlist Folder2", parent=folder1)
        >>> folder2.ParentID
        '123456'
        """
        pass

    def create_smart_playlist(
        self,
        name: str,
        smart_list: SmartList,
        parent: PlaylistLike = None,
        seq: int = None,
        image_path: str = None,
    ) -> DjmdPlaylist:
        """Creates a new smart playlist in the database.

        Parameters
        ----------
        name : str
            The name of the new smart playlist.
        smart_list : SmartList
            The smart list conditions to use for the new playlist.
        parent : DjmdPlaylist or int or str, optional
            The parent playlist of the new playlist. If not given, the playlist will be
            added to the root playlist. Can either be a :class:`DjmdPlaylist` object or
            a playlist ID.
        seq : int, optional
            The sequence number of the new playlist. If not given, the playlist will be
            added at the end of the parent playlist.
        image_path : str, optional
            The path to the image file of the new playlist.

        Returns
        -------
        playlist : DjmdPlaylist
            The newly created playlist.

        Examples
        --------
        Create a new smart list which we will use for the new smart playlist:

        >>> smart = SmartList(logical_operator=1)  # ALL conditions must be met
        >>> smart.add_condition("genre", operator=1, value_left="House")  # is House

        Create a new smart playlist in the root playlist:
        >>> db = MasterDatabase()
        >>> pl = db.create_smart_playlist("My Smart Playlist", smart)
        >>> pl.ID
        '123456789'

        >>> pl.SmartList[:72]
        '<NODE Id="123456789" LogicalOperator="1" AutomaticUpdate="1"><CONDITION '
        """
        pass

    def delete_playlist(self, playlist: PlaylistLike) -> None:
        """Deletes a playlist or playlist folder from the database.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist or playlist folder to delete. Can either be a
            :class:`DjmdPlaylist` object or a playlist ID.

        Examples
        --------
        Delete a playlist:

        >>> db = MasterDatabase()
        >>> pl = db.get_playlist(Name="My Playlist").one()
        >>> db.delete_playlist(pl)

        Delete a playlist folder:

        >>> folder = db.get_playlist(Name="My Folder").one()
        >>> db.delete_playlist(folder)
        """
        pass

    def move_playlist(
        self, playlist: PlaylistLike, parent: PlaylistLike = None, seq: int = None
    ) -> None:
        """Moves a playlist (folder) in the current parent folder or to a new one.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist or playlist folder to move. Can either be a
            :class:`DjmdPlaylist` object or a playlist ID.
        parent : DjmdPlaylist or int or str, optional
            The new parent playlist of the playlist. If not given, the playlist will
            be moved to `seq` in the current parent playlist. Can either be a
            :class:`DjmdPlaylist` object or a playlist ID.
        seq : int, optional
            The new sequence number of the playlist. If the `parent` argument is given,
            the playlist will be moved to `seq` in the new parent playlist or to
            the end of the new parent folder if `seq=None`. If the `parent` argument is
            not given, the playlist will be moved to `seq` in the current parent.

        Examples
        --------
        Take the following playlist tree:

        >>> db = MasterDatabase()
        >>> playlists = db.get_playlist().order_by(models.DjmdPlaylist.Seq)
        >>> [pl.Name for pl in playlists]  # noqa
        ['Folder 1', 'Folder 2', 'Playlist 1', 'Playlist 2', 'Playlist 3']

        The playlists and folders above are all in the `root` plalyist folder.
        Move a playlist in the current parent folder:

        >>> pl = db.get_playlist(Name="Playlist 2").one()  # noqa
        >>> db.move_playlist(pl, seq=2)
        >>> playlists = db.get_playlist().order_by(models.DjmdPlaylist.Seq)
        >>> [pl.Name for pl in playlists]  # noqa
        ['Folder 1', 'Playlist 2', 'Folder 2', 'Playlist 1', 'Playlist 3']

        Move a playlist to a new parent folder:

        >>> pl = db.get_playlist(Name="Playlist 1").one()  # noqa
        >>> parent = db.get_playlist(Name="Folder 1").one()  # noqa
        >>> db.move_playlist(pl, parent=parent)
        >>> db.get_playlist(ParentID=parent.ID).all()
        ['Playlist 1']
        """
        pass

    def rename_playlist(self, playlist: PlaylistLike, name: str) -> None:
        """Renames a playlist or playlist folder.

        Parameters
        ----------
        playlist : DjmdPlaylist or int or str
            The playlist or playlist folder to move. Can either be a
            :class:`DjmdPlaylist` object or a playlist ID.
        name : str
            The new name of the playlist or playlist folder.

        Examples
        --------
        Take the following playlist tree:

        >>> db = MasterDatabase()
        >>> playlists = db.get_playlist().order_by(models.DjmdPlaylist.Seq)
        >>> [pl.Name for pl in playlists]  # noqa
        ['Playlist 1', 'Playlist 2']

        Rename a playlist:

        >>> pl = db.get_playlist(Name="Playlist 1").one()  # noqa
        >>> db.rename_playlist(pl, name="Playlist new")
        >>> playlists = db.get_playlist().order_by(models.DjmdPlaylist.Seq)
        >>> [pl.Name for pl in playlists]  # noqa
        ['Playlist new', 'Playlist 2']
        """
        pass

    def add_album(
        self,
        name: str,
        artist: Union[models.DjmdArtist, int, str] = None,
        image_path: PathLike = None,
        compilation: bool = None,
        search_str: str = None,
    ) -> models.DjmdAlbum:
        """Adds a new album to the database.

        Parameters
        ----------
        name : str
            The name of the album. Must be a unique name (case-sensitive).
            If an album with the same name already exists in the database,
            use the `ID` of the existing album instead.
        artist : str or int or DjmdArtist, optional
            The artist of the album. Can either be a :class:`DjmdArtist` object
            or an artist ID.
        image_path : str, optional
            The path to the album cover image.
        compilation : bool, optional
            Whether the album is a compilation album. If not given, the
            default value of `False` is used.
        search_str : str, optional
            The search string of the album.

        Returns
        -------
        album : DjmdAlbum
            The newly created album.

        Raises
        ------
        ValueError : If an album with the same name already exists in the database.

        Examples
        --------
        Add a new album to the database:

        >>> db = MasterDatabase()
        >>> db.add_album(name="Album 1")
        <DjmdAlbum(148754249  Name=Album 1)>

        Add a new album to the database with an album artist:

        >>> artist = db.get_artist(Name="Artist 1").one()  # noqa
        >>> db.add_album(name="Album 2", artist=artist)
        <DjmdAlbum(148754249  Name=Album 2)>

        For setting the album of a track, the usual procedure is to first
        check if an entry with the same album name already exists in the database,
        and if not, add a new album:

        >>> name = "Album name"
        >>> content = db.get_content().one()
        >>> album = db.get_album(Name=name).one_or_none()
        >>> if album is None:
        ...     album = db.add_album(name=name)
        >>> content.AlbumID = album.ID
        """
        pass

    def add_artist(self, name: str, search_str: str = None) -> models.DjmdArtist:
        """Adds a new artist to the database.

        Parameters
        ----------
        name : str
            The name of the artist. Must be a unique name (case-sensitive).
            If an artist with the same name already exists in the database,
            use the `ID` of the existing artist instead.
        search_str : str, optional
            The search string of the artist.

        Returns
        -------
        artist : DjmdArtist
            The newly created artist.

        Raises
        ------
        ValueError : If an artist with the same name already exists in the database.

        Examples
        --------
        Add a new artist to the database:

        >>> db = MasterDatabase()
        >>> db.add_artist(name="Artist 1")
        <DjmdArtist(123456789, Name='Artist 1')>

        Add a new artist to the database with a custom search string:

        >>> db.add_artist(name="Artist 2", search_str="artist 2")
        <DjmdArtist(123456789, Name='Artist 2')>

        For setting the artist of a track, the usual procedure is to first
        check if an entry with the same artist name already exists in the database,
        and if not, add a new artist:

        >>> name = "Artist name"
        >>> content = db.get_content().one()
        >>> artist = db.get_artist(Name=name).one_or_none()
        >>> if artist is None:
        ...     artist = db.add_artist(name=name)
        >>> content.ArtistID = artist.ID
        """
        pass

    def add_genre(self, name: str) -> models.DjmdGenre:
        """Adds a new genre to the database.

        Parameters
        ----------
        name : str
            The name of the genre. Must be a unique name (case-sensitive).
            If a genre with the same name already exists in the database,
            use the `ID` of the existing genre instead.

        Returns
        -------
        genre : DjmdGenre
            The newly created genre.

        Raises
        ------
        ValueError : If a genre with the same name already exists in the database.

        Examples
        --------
        Add a new genre to the database:

        >>> db = MasterDatabase()
        >>> db.add_genre(name="Genre 1")
        <DjmdGenre(123456789 Name=Genre 1)>

        For setting the genre of a track, the usual procedure is to first
        check if an entry with the same genre name already exists in the database,
        and if not, add a new genre:

        >>> name = "Genre name"
        >>> content = db.get_content().one()
        >>> genre = db.get_genre(Name=name).one_or_none()
        >>> if genre is None:
        ...     genre = db.add_genre(name=name)
        >>> content.GenreID = genre.ID
        """
        pass

    def add_label(self, name: str) -> models.DjmdLabel:
        """Adds a new label to the database.

        Parameters
        ----------
        name : str
            The name of the label. Must be a unique name (case-sensitive).
            If a label with the same name already exists in the database,
            use the `ID` of the existing label instead.

        Returns
        -------
        label : DjmdLabel
            The newly created label.

        Raises
        ------
        ValueError : If a label with the same name already exists in the database.

        Examples
        --------
        Add a new label to the database:

        >>> db = MasterDatabase()
        >>> db.add_label(name="Label 1")
        <DjmdLabel(123456789 Name=Label 1)>

        For setting the label of a track, the usual procedure is to first
        check if an entry with the same label name already exists in the database,
        and if not, add a new label:

        >>> name = "Label name"
        >>> content = db.get_content().one()
        >>> label = db.get_label(Name=name).one_or_none()
        >>> if label is None:
        ...     label = db.add_label(name=name)
        >>> content.LabelID = label.ID
        """
        pass

    def add_content(self, path: PathLike, **kwargs: Any) -> DjmdContent:
        """Adds a new track to the database.

        Parameters
        ----------
        path : str
            Absolute path to the music file to be added.

        **kwargs:
            Keyword arguments passed to DjmdContent on creation. These arguments
            should be a valid DjmdContent field.

        Returns
        -------
        content : DjmdContent
            The newly created track.

        Raises
        ------
        ValueError : If a track with the same path already exists in the database.
        ValueError : If the file type is invalid.

        Examples
        --------
        Add a new track to the database:

        >>> db = MasterDatabase()
        >>> db.add_content("/Users/foo/Downloads/banger.mp3", Title="Banger")
        <DjmdContent(123456789 Title=Banger)>
        """
        pass

    # ----------------------------------------------------------------------------------

    def get_mysetting_paths(self) -> List[Path]:
        """Returns the file paths of the local Rekordbox MySetting files.

        Returns
        -------
        paths : list[str]
            the file paths of the local MySetting files.
        """
        pass

    def get_anlz_dir(self, content: ContentLike) -> Path:
        """Returns the directory path containing the ANLZ analysis files of a track.

        Parameters
        ----------
        content : DjmdContent or int or str
            The content corresponding to a track in the Rekordbox v6 database.
            If an integer is passed the database is queried for the ``DjmdContent``
            entry.

        Returns
        -------
        anlz_dir : Path
            The path of the directory containing the analysis files for the content.
        """
        pass

    def get_anlz_paths(self, content: ContentLike) -> Dict[str, Optional[Path]]:
        """Returns all existing ANLZ analysis file paths of a track.

        Parameters
        ----------
        content : DjmdContent or int or str
            The content corresponding to a track in the Rekordbox v6 database.
            If an integer is passed the database is queried for the ``DjmdContent``
            entry.

        Returns
        -------
        anlz_paths : dict[str, Path]
            The analysis file paths for the content as dictionary. The keys of the
            dictionary are the file types ("DAT", "EXT" or "EX2").
        """
        pass

    def read_anlz_files(self, content: ContentLike) -> Dict[Path, AnlzFile]:
        """Reads all existing ANLZ analysis files of a track.

        Parameters
        ----------
        content : DjmdContent or int or str
            The content corresponding to a track in the Rekordbox v6 database.
            If an integer is passed the database is queried for the ``DjmdContent``
            entry.

        Returns
        -------
        anlz_files : dict[str, AnlzFile]
            The analysis files for the content as dictionary. The keys of the
            dictionary are the file paths.
        """
        pass

    def get_anlz_path(self, content: ContentLike, type_: str) -> Optional[PathLike]:
        """Returns the file path of an ANLZ analysis file of a track.

        Parameters
        ----------
        content : DjmdContent or int or str
            The content corresponding to a track in the Rekordbox v6 database.
            If an integer is passed the database is queried for the ``DjmdContent``
            entry.
        type_ : str, optional
            The type of the analysis file to return. Must be one of "DAT", "EXT" or
            "EX2". "DAT" by default.

        Returns
        -------
        anlz_path : Path or None
            The file path of the analysis file for the content. If the file does not
            exist, None is returned.
        """
        pass

    def read_anlz_file(self, content: ContentLike, type_: str) -> Optional[AnlzFile]:
        """Reads an ANLZ analysis file of a track.

        Parameters
        ----------
        content : DjmdContent or int or str
            The content corresponding to a track in the Rekordbox v6 database.
            If an integer is passed the database is queried for the ``DjmdContent``
            entry.
        type_ : str, optional
            The type of the analysis file to return. Must be one of "DAT", "EXT" or
            "EX2". "DAT" by default.

        Returns
        -------
        anlz_file : AnlzFile or None
            The analysis file for the content. If the file does not exist, None is
            returned.
        """
        pass

    def update_content_path(
        self,
        content: ContentLike,
        path: PathLike,
        save: bool = True,
        check_path: bool = True,
        commit: bool = True,
    ) -> None:
        """Update the file path of a track in the Rekordbox v6 database.

        This changes the `FolderPath` entry in the ``DjmdContent`` table and the
        path tag (PPTH) of the corresponding ANLZ analysis files.

        Parameters
        ----------
        content : DjmdContent or int or str
            The ``DjmdContent`` element to change. If an integer is passed the database
            is queried for the content.
        path : str or Path
            The new file path of the database entry.
        save : bool, optional
            If True, the changes made are written to disc.
        check_path : bool, optional
            If True, raise an assertion error if the given file path does not exist.
        commit : bool, optional
            If True, the changes are committed to the database. True by default.

        Examples
        --------
        If, for example, the file `NOISE.wav` was moved up a few directories
        (from `.../Sampler/OSC_SAMPLER/PRESET ONESHOT/` to `.../Sampler/`) the file
        could no longer be opened in Rekordbox, since the database still contains the
        old file path:

        >>> db = MasterDatabase()
        >>> cont = db.get_content()[0]
        >>> cont.FolderPath
        C:/Music/PioneerDJ/Sampler/OSC_SAMPLER/PRESET ONESHOT/NOISE.wav

        Updating the path changes the database entry

        >>> new_path = "C:/Music/PioneerDJ/Sampler/PRESET ONESHOT/NOISE.wav"
        >>> db.update_content_path(cont, path)
        >>> cont.FolderPath
        C:/Music/PioneerDJ/Sampler/PRESET ONESHOT/NOISE.wav

        and updates the file path in the corresponding ANLZ analysis files:

        >>> files = self.read_anlz_files(cont.ID)
        >>> file = list(files.values())[0]
        >>> file.get("path")
        C:/Music/PioneerDJ/Sampler/PRESET ONESHOT/NOISE.wav

        """
        pass

    def update_content_filename(
        self,
        content: ContentLike,
        name: str,
        save: bool = True,
        check_path: bool = True,
        commit: bool = True,
    ) -> None:
        """Update the file name of a track in the Rekordbox v6 database.

        This changes the `FolderPath` entry in the ``DjmdContent`` table and the
        path tag (PPTH) of the corresponding ANLZ analysis files.

        Parameters
        ----------
        content : DjmdContent or int or str
            The ``DjmdContent`` element to change. If an integer is passed the database
            is queried for the content.
        name : str
            The new file name of the database entry.
        save : bool, optional
            If True, the changes made are written to disc.
        check_path : bool, optional
            If True, raise an assertion error if the new file path does not exist.
        commit : bool, optional
            If True, the changes are committed to the database. True by default.

        See Also
        --------
        update_content_path: Update the file path of a track in the Rekordbox database.

        Examples
        --------
        Updating the file name changes the database entry

        >>> db = MasterDatabase()
        >>> cont = db.get_content()[0]
        >>> cont.FolderPath
        C:/Music/PioneerDJ/Sampler/OSC_SAMPLER/PRESET ONESHOT/NOISE.wav

        >>> new_name = "noise"
        >>> db.update_content_filename(cont, new_name)
        >>> cont.FolderPath
        C:/Music/PioneerDJ/Sampler/OSC_SAMPLER/PRESET ONESHOT/noise.wav

        and updates the file path in the corresponding ANLZ analysis files:

        >>> files = self.read_anlz_files(cont.ID)
        >>> file = list(files.values())[0]
        >>> cont.FolderPath == file.get("path")
        True
        """
        pass

    def to_dict(self, verbose: bool = False) -> Dict[str, Any]:
        """Convert the database to a dictionary.

        Parameters
        ----------
        verbose: bool, optional
            If True, print the name of the table that is currently converted.

        Returns
        -------
        dict
            A dictionary containing the database models as keys and the table data as
            a list of dicts.
        """
        pass

    def to_json(
        self, file: PathLike, indent: int = 4, sort_keys: bool = True, verbose: bool = False
    ) -> None:
        """Convert the database to a JSON file."""
        pass

    def copy_unlocked(self, output_file: PathLike) -> None:
        pass


class Rekordbox6Database(MasterDatabase):
    def __init__(
        self, path: PathLike = None, db_dir: PathLike = "", key: str = "", unlock: bool = True
    ):
        warn_deprecated(
            "pyrekordbox.db6.Rekordbox6Database",
            "pyrekordbox.masterdb.MasterDatabase",
            hint="The Rekordbox6Database class was renamed to MasterDatabase!",
            remove_in="0.6.0",
        )
        super().__init__(path, db_dir, key, unlock)
