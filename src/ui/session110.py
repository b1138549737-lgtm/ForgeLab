"""Fixed-size local window markers. No paths, project names, clocks or process IDs are stored."""
import os
from pathlib import Path
import stat

_RUNNING = b'FLW1+'
_CLOSED = b'FLW1-'
_SLOTS = 32


def _claim(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        pass
    else:
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                getattr(info,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError('marker')
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os,'O_BINARY',0) |
                 getattr(os,'O_NOFOLLOW',0), 0o600)
    stream = os.fdopen(fd,'r+b',buffering=0)
    try:
        if os.name == 'nt':
            import msvcrt
            # Windows releases the lock when the process terminates, including a crash.
            msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,len(_RUNNING))
        else:
            import fcntl
            fcntl.flock(stream.fileno(),fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = stream.read(len(_RUNNING)+1)
        if marker not in (b'',_RUNNING,_CLOSED):
            raise ValueError('marker')
        return stream,marker
    except BaseException:
        stream.close()
        raise


def _mark(stream, value):
    stream.seek(0)
    if stream.write(value) != len(value):
        raise OSError('short write')
    os.fsync(stream.fileno())


class WindowSession:
    """Keep the marker locked until normal app exit. Never infer a cause from a dirty marker."""
    def __init__(self,root):
        self.interrupted = None
        self._stream = None
        folder = Path(root)/'window-state-v1'
        try:
            folder.mkdir(parents=True,exist_ok=True)
            if folder.is_symlink() or getattr(folder,'is_junction',lambda:False)():
                return
        except OSError:
            return
        # Prefer an unclaimed dirty slot. A clean slot at a lower index can
        # otherwise hide the unclean exit of a second, concurrent application.
        held = []
        try:
            for i in range(_SLOTS):
                path = folder/f'w{i:02}.bin'
                if held and not path.exists():
                    continue
                try:
                    held.append(_claim(path))
                except (ValueError,OSError):
                    continue
            if not held:
                return
            stream,marker = next((x for x in held if x[1] == _RUNNING),held[0])
            _mark(stream,_RUNNING)
            self._stream = stream
            self.interrupted = marker == _RUNNING
        except OSError:
            pass
        finally:
            for other,_ in held:
                if other is not self._stream:
                    other.close()

    def close(self,*,clean=True):
        stream,self._stream = self._stream,None
        if stream is None:
            return
        try:
            if clean:
                _mark(stream,_CLOSED)
        except OSError:
            self.interrupted = None
        finally:
            stream.close()
