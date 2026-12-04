# India Lookup MCP server (demo)

Runs on your laptop, but fetches live data from free public Indian APIs (no key needed):

| Tool | Source |
|---|---|
| `pincode_lookup` | api.postalpincode.in (post offices, district, state) |
| `ifsc_lookup` | ifsc.razorpay.com (bank, branch, address, UPI/NEFT/RTGS/IMPS) |

Inputs are validated before any network call (PIN: 6 digits, not starting with 0; IFSC: 4 letters, 0, 6 characters).

Add to Claude Code: `claude mcp add india-lookup -- uv run /full/path/to/server.py`
Both APIs are third-party free services. Check they respond the day before the session.
