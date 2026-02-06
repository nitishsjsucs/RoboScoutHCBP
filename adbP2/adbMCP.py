"""
HTTP MCP Server for Robot Dog ADB Commands

Run with: uvicorn adbMCP:app --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import adbFunctions

app = FastAPI(title="Robot Dog MCP Server")

# Tool definitions for MCP
TOOLS = [
    {
        "name": "shake_hand",
        "description": "Make the robot dog shake hands - a friendly greeting gesture",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "crouch_down",
        "description": "Make the robot dog crouch down low to the ground",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "show_heart",
        "description": "Make the robot dog show a heart gesture - expresses love or affection",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "sit_down",
        "description": "Make the robot dog sit down",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "pounce",
        "description": "Make the robot dog pounce forward playfully",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "hand_stand",
        "description": "Make the robot dog do a hand stand",
        "inputSchema": {"type": "object", "properties": {}}
    },
]

# Map tool names to functions
TOOL_HANDLERS = {
    "shake_hand": adbFunctions.shake_hand,
    "crouch_down": adbFunctions.crouch_down,
    "show_heart": adbFunctions.show_heart,
    "sit_down": adbFunctions.sit_down,
    "pounce": adbFunctions.pounce,
    "hand_stand": adbFunctions.hand_stand,
}


@app.post("/mcp")
async def mcp_handler(request: Request):
    """Handle MCP JSON-RPC requests."""
    body = await request.json()
    
    method = body.get("method")
    req_id = body.get("id")
    params = body.get("params", {})
    
    # Initialize
    if method == "initialize":
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "robot-dog-mcp", "version": "1.0.0"}
            }
        })
    
    # List tools
    if method == "tools/list":
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": TOOLS}
        })
    
    # Call tool
    if method == "tools/call":
        tool_name = params.get("name")
        
        if tool_name not in TOOL_HANDLERS:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"}
            })
        
        try:
            TOOL_HANDLERS[tool_name]()
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Robot dog executed: {tool_name}"}]
                }
            })
        except Exception as e:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error executing {tool_name}: {e}"}],
                    "isError": True
                }
            })
    
    # Unknown method
    return JSONResponse({
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"}
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
