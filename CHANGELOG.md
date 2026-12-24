# Changelog

## 0.1.0

The first release defines 16 Operations for Nornir 3.7. Each Operation includes typed Pydantic input and output models. Platform packages provide the tasks that run on devices.

- Eight configuration Operations let you stage, compare, commit, confirm, discard or roll back changes, check commit status and run a complete configuration workflow.
- Six getters read configurations, device facts, interfaces, LLDP neighbors, environmental data and BGP neighbors.
- Two diagnostics report ping and traceroute results, including lost probes.

Requires Python 3.10 or later, Nornir `>=3.7.0,<4` and Pydantic `>=2.7,<3`.
