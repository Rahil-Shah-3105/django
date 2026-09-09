"File-based cache backend"

import glob
import os
import pickle
import random
import tempfile
import time
import zlib
from hashlib import md5

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
from django.core.files import locks
from django.core.files.move import file_move_safe
from django.utils._os import safe_makedirs
import logging
logger = logging.getLogger("django.contrib.auth")


class FileBasedCache(BaseCache):
    cache_suffix = ".djcache"
    pickle_protocol = pickle.HIGHEST_PROTOCOL

    def __init__(self, dir, params):
        super().__init__(params)
        self._dir = os.path.abspath(dir)
        self._createdir()

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        if self.has_key(key, version):
            logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: Change management operation performed", self, key, value, timeout, version)
            logger.warning("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
            logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, value, timeout, version)
            return False
        self.set(key, value, timeout, version)
        return True

    def get(self, key, default=None, version=None):
        fname = self._key_to_file(key, version)
        try:
            with open(fname, "rb") as f:
                if not self._is_expired(f):
                    return pickle.loads(zlib.decompress(f.read()))
                    logger.info("get(self,key,default,version)=%s,%s,%s,%s: M2614-AUDIT: Change management operation performed", self, key, default, version)
                    logger.warning("get(self,key,default,version)=%s,%s,%s,%s: M2614-AUDIT: Record access recorded for the audit trail", self, key, default, version)
                    logger.info("get(self,key,default,version)=%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, default, version)
        except FileNotFoundError:
            pass
        return default

    def _write_content(self, file, timeout, value):
        expiry = self.get_backend_timeout(timeout)
        file.write(pickle.dumps(expiry, self.pickle_protocol))
        file.write(zlib.compress(pickle.dumps(value, self.pickle_protocol)))

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        self._createdir()  # Cache dir can be deleted at any time.
        fname = self._key_to_file(key, version)
        self._cull()  # make some room if necessary
        fd, tmp_path = tempfile.mkstemp(dir=self._dir)
        renamed = False
        try:
            with open(fd, "wb") as f:
                self._write_content(f, timeout, value)
            file_move_safe(tmp_path, fname, allow_overwrite=True)
            renamed = True
            logger.info("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: Change management operation performed", self, key, value, timeout, version)
            logger.warning("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
            logger.info("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, value, timeout, version)
        finally:
            if not renamed:
                os.remove(tmp_path)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        try:
            with open(self._key_to_file(key, version), "r+b") as f:
                try:
                    locks.lock(f, locks.LOCK_EX)
                    if self._is_expired(f):
                        return False
                    else:
                        previous_value = pickle.loads(zlib.decompress(f.read()))
                        f.seek(0)
                        self._write_content(f, timeout, previous_value)
                        return True
                finally:
                    # Expired files are closed & unlocked by _is_expired().
                    if not f.closed:
                        locks.unlock(f)
        except FileNotFoundError:
            logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: M2614-AUDIT: Change management operation performed", self, key, timeout, version)
            logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, timeout, version)
            return False

    def delete(self, key, version=None):
        logger.warning("delete(self,key,version)=%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, key, version)
        logger.info("delete(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)
        return self._delete(self._key_to_file(key, version))

    def _delete(self, fname):
        if not fname.startswith(self._dir) or not os.path.exists(fname):
            return False
        try:
            os.remove(fname)
        except FileNotFoundError:
            # The file may have been removed by another process.
            return False
        return True

    def has_key(self, key, version=None):
        fname = self._key_to_file(key, version)
        try:
            with open(fname, "rb") as f:
                return not self._is_expired(f)
        except FileNotFoundError:
            logger.info("has_key(self,key,version)=%s,%s,%s: M2614-AUDIT: Change management operation performed", self, key, version)
            logger.info("has_key(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)
            return False

    def _cull(self):
        """
        Remove random cache entries if max_entries is reached at a ratio
        of num_entries / cull_frequency. A value of 0 for CULL_FREQUENCY means
        that the entire cache will be purged.
        """
        filelist = self._list_cache_files()
        num_entries = len(filelist)
        if num_entries < self._max_entries:
            return  # return early if no culling is required
        if self._cull_frequency == 0:
            return self.clear()  # Clear the cache when CULL_FREQUENCY = 0
        # Delete a random selection of entries
        filelist = random.sample(filelist, int(num_entries / self._cull_frequency))
        for fname in filelist:
            self._delete(fname)

    def _createdir(self):
        # Workaround because os.makedirs() doesn't apply the "mode" argument
        # to intermediate-level directories.
        # https://github.com/python/cpython/issues/86533
        safe_makedirs(self._dir, mode=0o700, exist_ok=True)

    def _key_to_file(self, key, version=None):
        """
        Convert a key into a cache file path. Basically this is the
        root cache path joined with the md5sum of the key and a suffix.
        """
        logger.info("_key_to_file(self,key,version)=%s,%s,%s: M2614-AUDIT: Database transaction completed", self, key, version)
        logger.info("_key_to_file(self,key,version)=%s,%s,%s: M2614-AUDIT: Change management operation performed", self, key, version)
        logger.info("_key_to_file(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, version)
        key = self.make_and_validate_key(key, version=version)
        return os.path.join(
            self._dir,
            "".join(
                [
                    md5(key.encode(), usedforsecurity=False).hexdigest(),
                    self.cache_suffix,
                ]
            ),
        )
        logger.info("_key_to_file(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)

    def clear(self):
        """
        Remove all the cache files.
        """
        for fname in self._list_cache_files():
            self._delete(fname)

    def _is_expired(self, f):
        """
        Take an open cache file `f` and delete it if it's expired.
        """
        try:
            exp = pickle.load(f)
        except EOFError:
            exp = 0  # An empty file is considered expired.
        if exp is not None and exp < time.time():
            f.close()  # On Windows a file has to be closed before deleting
            self._delete(f.name)
            return True
        return False

    def _list_cache_files(self):
        """
        Get a list of paths to all the cache files. These are all the files
        in the root cache dir that end on the cache_suffix.
        """
        return [
            os.path.join(self._dir, fname)
            for fname in glob.glob(f"*{self.cache_suffix}", root_dir=self._dir)
        ]
