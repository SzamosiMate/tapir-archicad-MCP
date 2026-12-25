import base64

import pytest
from mcp.types import CallToolResult

from tapir_archicad_mcp.results.delivery import encode
from tapir_archicad_mcp.tool_results import retain_images
from tapir_archicad_mcp.tools.custom.functions import archicad_call_tool, archicad_get_job
from tapir_archicad_mcp.tools.custom.result_tools import result_read
from tapir_archicad_mcp.tools.tool_registry import (
    TOOL_CALLABLE_REGISTRY,
    TOOL_DISCOVERY_CATALOG,
    get_command,
    register_tool_for_dispatch,
)

# 1x1 PNG
PNG_B64 = base64.b64encode(
    bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000d49444154789c6360000002000001e221bc330000000049454e44ae426082"
    )
).decode()
JPG_B64 = base64.b64encode(b"\xff\xd8\xff\xe0" + b"\x00" * 16).decode()
PREVIEW_ARGS = {"port": 19723, "params": {"elementId": {"guid": "00000000-0000-0000-0000-000000000001"}}}
pytestmark = pytest.mark.asyncio


@pytest.fixture
def snapshot_command(fake_archicad):
    register_tool_for_dispatch(
        lambda conn_header: {"snapshot": PNG_B64, "name": "Wand Ä"},
        name="test_snapshot",
        title="TestSnapshot",
        description="Test-only image command.",
        image_field="snapshot",
    )
    yield "test_snapshot"
    TOOL_CALLABLE_REGISTRY.pop("test_snapshot")
    TOOL_DISCOVERY_CATALOG.pop("test_snapshot")


async def test_image_mapping_comes_from_the_registry(snapshot_command):
    result = await archicad_call_tool(snapshot_command, {"port": 19723})

    assert isinstance(result, CallToolResult)
    assert [block.type for block in result.content] == ["text", "image"]
    assert result.content[1].data == PNG_B64
    assert result.structured_content == {"snapshot": "returned as MCP image content #1", "name": "Wand Ä"}
    assert result.content[0].text == '{"snapshot":"returned as MCP image content #1","name":"Wand Ä"}'


async def test_selected_image_from_handle_uses_native_mcp_content(snapshot_command):
    completed = await archicad_call_tool(snapshot_command, {"port": 19723}, "handle")
    assert [block.type for block in completed.content] == ["text"]
    handle = completed.structured_content["resultHandle"]
    result = await result_read(handle, ["snapshot"])
    assert [block.type for block in result.content] == ["text", "image"]
    assert result.content[-1].data == PNG_B64
    assert PNG_B64 not in result.content[0].text


@pytest.mark.parametrize(("data", "mime_type"), [(PNG_B64, "image/png"), (JPG_B64, "image/jpeg")])
async def test_png_and_jpeg_mime_types(fake_archicad, data, mime_type):
    fake_archicad.on_tapir_command("GetElementPreviewImage", {"previewImage": data})

    result = await archicad_call_tool("elements_get_element_preview_image", PREVIEW_ARGS)

    assert result.content[1].mime_type == mime_type


async def test_profile_previews_keep_errors_and_number_images(fake_archicad):
    result = {
        "previewImages": [
            {"image": {"content": PNG_B64}},
            {"error": {"code": 1, "message": "Not a profile."}},
            {"image": {"content": JPG_B64}},
        ]
    }

    converted = encode(retain_images(get_command("attributes_get_profile_attribute_preview"), result), 8192).mcp()

    assert [block.type for block in converted.content] == ["text", "image", "image"]
    assert [block.data for block in converted.content[1:]] == [PNG_B64, JPG_B64]
    assert converted.structured_content == {
        "previewImages": [
            {"image": {"content": "returned as MCP image content #1"}},
            {"error": {"code": 1, "message": "Not a profile."}},
            {"image": {"content": "returned as MCP image content #2"}},
        ]
    }


async def test_library_part_pictures_extract_both_previews_and_picture_lists(fake_archicad):
    fake_archicad.on_tapir_command(
        "GetLibraryPartPictures",
        {
            "previewPicture": PNG_B64,
            "darkPreviewPicture": PNG_B64,
            "gdlPictures": [PNG_B64, "invalid"],
            "darkGdlPictures": [PNG_B64],
        },
    )

    result = await archicad_call_tool(
        "library_get_library_part_pictures", {"port": fake_archicad.port, "params": {"name": "Door.gsm"}}
    )

    assert [block.type for block in result.content] == ["text", "image", "image", "image", "image"]
    assert all(block.data == PNG_B64 for block in result.content[1:])
    assert result.structured_content == {
        "previewPicture": "returned as MCP image content #1",
        "darkPreviewPicture": "returned as MCP image content #2",
        "gdlPictures": ["returned as MCP image content #3", "invalid"],
        "darkGdlPictures": ["returned as MCP image content #4"],
    }
    assert PNG_B64 not in result.content[0].text


async def test_converted_images_extract_flat_wrappers_and_preserve_other_results(fake_archicad):
    gif = base64.b64encode(b"GIF89a").decode()
    response = {
        "images": [
            {"image": PNG_B64, "futureField": "kept"},
            {"error": {"code": 1, "message": "Cannot convert"}},
            {"image": JPG_B64},
            {"image": gif},
            {"image": "invalid"},
        ]
    }
    fake_archicad.on_tapir_command("ConvertImages", response)
    params = {"images": [{"image": PNG_B64, "inputFormat": "PNG", "outputFormat": "JPEG"}] * 5}

    result = await archicad_call_tool("app_convert_images", {"port": fake_archicad.port, "params": params})

    assert fake_archicad.calls == [("ConvertImages", params)]
    assert [block.data for block in result.content[1:]] == [PNG_B64, JPG_B64]
    assert result.structured_content["images"] == [
        {"image": "returned as MCP image content #1", "futureField": "kept"},
        {"error": {"code": 1, "message": "Cannot convert"}},
        {"image": "returned as MCP image content #2"},
        {"image": gif},
        {"image": "invalid"},
    ]
    assert response["images"][0]["image"] == PNG_B64
    handle = (await archicad_get_job()).structured_content["jobs"][0]["jobHandle"]
    repeated = await archicad_get_job(handle)
    assert repeated.structured_content["result"] == result.structured_content
    assert [block.data for block in repeated.content[1:]] == [PNG_B64, JPG_B64]


@pytest.mark.parametrize(
    "result",
    [
        {"previewImage": "not an image"},
        {"previewImage": base64.b64encode(b"GIF89a").decode()},
    ],
)
async def test_results_without_a_png_or_jpeg_pass_through(fake_archicad, result):
    entry = get_command("elements_get_element_preview_image")

    converted = encode(retain_images(entry, result), 8192).mcp()

    assert [block.type for block in converted.content] == ["text"]
    assert converted.structured_content == result
