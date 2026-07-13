# Cisco Network Inventory Collector

A Python tool that connects to Cisco IOS devices via SSH to automatically collect network inventory information. The script gathers key device details and exports the results to a CSV file for documentation and asset management.

## Features

* Collects device hostname
* Retrieves model and serial number
* Captures Cisco IOS version
* Records device uptime
* Counts network interfaces
* Exports inventory to a CSV file
* Saves raw command output for reference

## Requirements

* Python 3.x
* Netmiko

Install Netmiko:

```bash
pip install netmiko
```

## Usage

```bash
python network_inventory_collector.py
```

Create a `devices.csv` file containing the management IP addresses of your Cisco devices, then run the script and enter your SSH credentials when prompted.

## Example Output

```text
Hostname: SW1
Management IP: 192.168.1.10
Model: C9300-48P
IOS Version: 17.09.04a
Serial Number: FCW1234ABCD
Status: Successful
```

The script also generates:

* `network_inventory.csv` – Inventory report
* `raw_outputs/` – Raw command outputs from each device

## Skills Demonstrated

* Python
* Netmiko
* Cisco IOS
* SSH Automation
* Network Asset Management
* Network Automation
