"""Local runtime API for the NetSight competition cockpit.

The runtime API is intentionally local-first. It accepts package uploads,
validates their structure, and writes run input/artifacts below
``network_demo/runtime_runs`` unless promotion is explicitly enabled.
"""

