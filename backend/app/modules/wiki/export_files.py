"""A stored file written into an export's archive."""

import asyncio
import zipfile

from app.core.storage import Storage, StoredFileMissing


async def copy_stored(storage: Storage, key: str, name: str, zipped: zipfile.ZipFile) -> bool:
    """False when the file is gone from the storage: nothing to export."""
    try:
        chunks = await storage.open(key)
    except StoredFileMissing:
        return False
    target = await asyncio.to_thread(zipped.open, name, "w")
    try:
        async for chunk in chunks:
            await asyncio.to_thread(target.write, chunk)
    finally:
        await asyncio.to_thread(target.close)
    return True
