"""Exercise the installed extra using an independent stdio client from this checkout."""
import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def exercise(args, invalid=False):
    params = StdioServerParameters(command="pqc-review-mcp", args=args)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert len(tools) == 1 and tools[0].name == "review_pqc_evidence"
            assert tools[0].annotations.readOnlyHint
            assert not tools[0].inputSchema.get("properties")
            response = await client.call_tool(tools[0].name, {})
            assert response.isError == invalid
            assert "PRIVATE-MARKER" not in str(response)
            if not invalid:
                data = json.loads(response.content[0].text)
                assert response.structuredContent == data
                assert data["review_required"]
                assert data["unmapped"] == 1
                print(data)


if __name__ == "__main__":
    inputs = ["examples/cbom-inventory.json", "examples/evidence.json", "examples/artifacts", "--stage", "plan", "--max-days", "30", "--as-of", "2026-12-08", "--cbom", "examples/cbom.json"]
    asyncio.run(exercise(inputs))
    asyncio.run(exercise(["PRIVATE-MARKER"] + inputs[1:], invalid=True))
