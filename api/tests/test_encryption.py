"""F-03: OAuth tokens encrypted at rest + SQLite chmod 0600."""

import os
import stat

import pytest
import pytest_asyncio

from src.config import get_settings
from src.storage import Storage, NoEncryptionKeyError


@pytest_asyncio.fixture
async def storage(tmp_path, monkeypatch):
    key = "Fernet.generate_key()placeholder-will-be-replaced"  # replaced below
    from cryptography.fernet import Fernet
    monkeypatch.setattr(get_settings(), "token_encryption_key", Fernet.generate_key().decode())
    store = Storage(db_path=str(tmp_path / "test.db"))
    await store.connect()
    yield store
    await store.disconnect()


TOKEN = {
    "access_token": "PLAINTEXT_ACCESS",
    "refresh_token": "PLAINTEXT_REFRESH",
    "expires_in": 3600,
    "token_type": "Bearer",
    "expires_at": "2099-01-01T00:00:00",
}


class TestTokenEncryptionAtRest:
    @pytest.mark.asyncio
    async def test_roundtrip_decrypted(self, storage):
        await storage.save_token(dict(TOKEN))
        stored = await storage.get_token()
        assert stored["access_token"] == "PLAINTEXT_ACCESS"
        assert stored["refresh_token"] == "PLAINTEXT_REFRESH"

    @pytest.mark.asyncio
    async def test_no_plaintext_in_db_file(self, storage):
        await storage.save_token(dict(TOKEN))
        raw = open(storage.db_path, "rb").read()
        assert b"PLAINTEXT_ACCESS" not in raw
        assert b"PLAINTEXT_REFRESH" not in raw

    @pytest.mark.asyncio
    async def test_encrypted_format_fernet(self, storage):
        await storage.save_token(dict(TOKEN))
        async with storage._db.execute("SELECT access_token FROM oauth_tokens") as cur:
            row = await cur.fetchone()
        from cryptography.fernet import Fernet, InvalidToken
        f = Fernet(get_settings().token_encryption_key.encode())
        # value must decrypt back to plaintext, i.e. be a valid Fernet token
        assert f.decrypt(row[0].encode()) == b"PLAINTEXT_ACCESS"

    @pytest.mark.asyncio
    async def test_fails_closed_without_key(self, tmp_path, monkeypatch):
        monkeypatch.setattr(get_settings(), "token_encryption_key", None)
        store = Storage(db_path=str(tmp_path / "nokey.db"))
        await store.connect()
        try:
            with pytest.raises(NoEncryptionKeyError):
                await store.save_token(dict(TOKEN))
            assert await store.get_token() is None
        finally:
            await store.disconnect()


class TestDbPermissions:
    @pytest.mark.asyncio
    async def test_db_file_chmod_0600(self, tmp_path):
        store = Storage(db_path=str(tmp_path / "perm.db"))
        await store.connect()
        try:
            mode = stat.S_IMODE(os.stat(store.db_path).st_mode)
            assert mode == 0o600
        finally:
            await store.disconnect()
