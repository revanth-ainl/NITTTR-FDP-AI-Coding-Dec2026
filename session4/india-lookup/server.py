# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp[cli]>=2.3,<3"]
# ///
"""India Lookup MCP server (demo). Runs locally, but fetches live data from free public Indian APIs.

Tools:
  pincode_lookup  - post offices, district and state for a 6-digit PIN code (api.postalpincode.in)
  ifsc_lookup     - bank, branch and address for an IFSC code (ifsc.razorpay.com)

Add:   claude mcp add india-lookup -- uv run /full/path/to/server.py
"""
import json
import re
import urllib.error
import urllib.request

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

mcp = MCPServer(name="india-lookup", instructions="Look up Indian PIN codes and bank IFSC codes using public APIs.")
LOOKUP = ToolAnnotations(read_only_hint=True, open_world_hint=True)  # openWorld: talks to the internet


def get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "fdp-demo-mcp/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)


@mcp.tool(annotations=LOOKUP)
def pincode_lookup(pincode: str) -> dict:
    """Find the post offices, district and state for an Indian 6-digit PIN code."""
    pincode = pincode.strip()
    if not re.fullmatch(r"[1-9]\d{5}", pincode):
        raise ToolError("A PIN code is 6 digits and does not start with 0.")
    data = get_json(f"https://api.postalpincode.in/pincode/{pincode}")[0]
    offices = data.get("PostOffice") or []
    if data.get("Status") != "Success" or not offices:
        raise ToolError(f"No post office found for PIN code {pincode}.")
    return {
        "pincode": pincode,
        "district": offices[0]["District"],
        "state": offices[0]["State"],
        "post_offices": [{"name": o["Name"], "type": o["BranchType"], "delivery": o["DeliveryStatus"]} for o in offices],
        "source": "api.postalpincode.in",
    }


@mcp.tool(annotations=LOOKUP)
def ifsc_lookup(ifsc: str) -> dict:
    """Find the bank, branch and address for an Indian IFSC code (e.g. SBIN0000001)."""
    ifsc = ifsc.strip().upper()
    if not re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", ifsc):
        raise ToolError("An IFSC code is 4 letters, a zero, then 6 letters or digits, e.g. SBIN0000001.")
    try:
        d = get_json(f"https://ifsc.razorpay.com/{ifsc}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ToolError(f"IFSC code {ifsc} not found.") from None
        raise
    return {
        "ifsc": d["IFSC"], "bank": d["BANK"], "branch": d["BRANCH"], "address": d["ADDRESS"],
        "city": d["CITY"], "district": d["DISTRICT"], "state": d["STATE"],
        "supports": [k for k in ("UPI", "NEFT", "RTGS", "IMPS") if d.get(k)],
        "source": "ifsc.razorpay.com",
    }


if __name__ == "__main__":
    mcp.run()
