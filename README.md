# Distributed System Monitoring Dashboard

This is a distributed system monitoring dashboard built with Flask. It collects real-time system metrics (CPU, Memory, Disk I/O, Network) from multiple machines connected over a private Tailscale network, stores historical data in a SQLite database, and presents it through a web dashboard. 

The application features Role-Based Access Control (RBAC) via Google OAuth, where regular users can view real-time data and admins can view detailed historical trends.

## Prerequisites

This project uses modern Python tooling. You will need:
* **Tailscale** (connected to the class tailnet)
* **Netdata** (running on port 19999, bound to all interfaces)
* **pyenv** (for managing Python versions)
* **uv** (for fast dependency management)

## Installation & Setup

1. **Install Python 3.12 via pyenv**
   Ensure pyenv is installed, then build and set the local Python version:
   ```bash
   pyenv install 3.12
   pyenv local 3.12
