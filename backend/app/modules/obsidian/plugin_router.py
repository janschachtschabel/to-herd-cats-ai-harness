"""The plugin's download, for anyone signed in."""

import asyncio

from fastapi import APIRouter, Response

from app.core.config import get_settings
from app.modules.auth.deps import ActorDep
from app.modules.obsidian import plugin

router = APIRouter(prefix="/obsidian/plugin", tags=["obsidian"])


@router.get("", response_class=Response, responses={200: {"content": {"application/zip": {}}}})
async def download_obsidian_plugin(actor: ActorDep) -> Response:
    """The Obsidian plugin of this release as a ZIP to unpack into `.obsidian/plugins`."""
    content = await asyncio.to_thread(plugin.archive, get_settings().static_dir)
    name = f'attachment; filename="{plugin.PLUGIN_ID}.zip"'
    headers = {"Content-Disposition": name, "Cache-Control": "no-cache"}
    return Response(content, media_type="application/zip", headers=headers)
