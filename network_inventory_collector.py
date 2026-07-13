"""
Cisco Network Inventory Collector

Connects to Cisco IOS devices using SSH and collects:

- Hostname
- Management IP
- Device model
- Serial number
- IOS version
- Uptime
- Interface count

Results are saved to network_inventory.csv.
"""

import csv
import re
from datetime import datetime
from getpass import getpass
from pathlib import Path

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException
from netmiko.exceptions import NetmikoTimeoutException


DEVICE_FILE = "devices.csv"
OUTPUT_FILE = "network_inventory.csv"
RAW_OUTPUT_DIRECTORY = Path("raw_outputs")


def load_devices(filename):
    """Load device IP addresses from a CSV file."""

    devices = []

    try:
        with open(filename, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            if "ip_address" not in reader.fieldnames:
                raise ValueError(
                    "The devices.csv file must contain an ip_address column."
                )

            for row in reader:
                ip_address = row["ip_address"].strip()

                if ip_address:
                    devices.append(ip_address)

    except FileNotFoundError:
        print(f"Error: {filename} was not found.")
        return []

    except ValueError as error:
        print(f"Error: {error}")
        return []

    return devices


def find_pattern(pattern, text, default="Unknown"):
    """Search command output using a regular expression."""

    match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)

    if match:
        return match.group(1).strip()

    return default


def parse_show_version(output):
    """Extract inventory information from show version output."""

    hostname = find_pattern(
        r"^(\S+)\s+uptime is",
        output,
    )

    ios_version = find_pattern(
        r"Cisco IOS(?: XE)? Software.*?Version\s+([^,\s]+)",
        output,
    )

    model = find_pattern(
        r"^[Cc]isco\s+(\S+).+processor",
        output,
    )

    if model == "Unknown":
        model = find_pattern(
            r"^[Mm]odel [Nn]umber\s*:\s*(\S+)",
            output,
        )

    serial_number = find_pattern(
        r"Processor board ID\s+(\S+)",
        output,
    )

    uptime = find_pattern(
        r"^\S+\s+uptime is\s+(.+)",
        output,
    )

    return {
        "hostname": hostname,
        "model": model,
        "serial_number": serial_number,
        "ios_version": ios_version,
        "uptime": uptime,
    }


def count_interfaces(output):
    """Count interfaces from show ip interface brief output."""

    interface_count = 0

    for line in output.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.lower().startswith("interface"):
            continue

        interface_count += 1

    return interface_count


def save_raw_output(ip_address, show_version, show_interfaces):
    """Save the raw command output for troubleshooting and documentation."""

    RAW_OUTPUT_DIRECTORY.mkdir(exist_ok=True)

    safe_ip = ip_address.replace(".", "_")

    output_file = RAW_OUTPUT_DIRECTORY / f"{safe_ip}_inventory.txt"

    with open(output_file, "w", encoding="utf-8") as file:
        file.write("SHOW VERSION\n")
        file.write("=" * 60 + "\n")
        file.write(show_version)

        file.write("\n\nSHOW IP INTERFACE BRIEF\n")
        file.write("=" * 60 + "\n")
        file.write(show_interfaces)


def collect_inventory(ip_address, username, password):
    """Connect to one device and collect inventory information."""

    device = {
        "device_type": "cisco_ios",
        "host": ip_address,
        "username": username,
        "password": password,
        "secret": password,
    }

    connection = None

    try:
        print(f"\nConnecting to {ip_address}...")

        connection = ConnectHandler(**device)

        show_version = connection.send_command("show version")
        show_interfaces = connection.send_command(
            "show ip interface brief"
        )

        inventory = parse_show_version(show_version)

        inventory["management_ip"] = ip_address
        inventory["interface_count"] = count_interfaces(show_interfaces)
        inventory["collection_status"] = "Successful"
        inventory["collection_time"] = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        save_raw_output(
            ip_address,
            show_version,
            show_interfaces,
        )

        print(
            f"Collected inventory from "
            f"{inventory['hostname']} ({ip_address})"
        )

        return inventory

    except NetmikoAuthenticationException:
        print(f"Authentication failed for {ip_address}")

        return failed_inventory(
            ip_address,
            "Authentication failed",
        )

    except NetmikoTimeoutException:
        print(f"Connection timed out for {ip_address}")

        return failed_inventory(
            ip_address,
            "Connection timed out",
        )

    except Exception as error:
        print(f"Error collecting inventory from {ip_address}: {error}")

        return failed_inventory(
            ip_address,
            str(error),
        )

    finally:
        if connection:
            connection.disconnect()


def failed_inventory(ip_address, status):
    """Create an inventory record for a failed connection."""

    return {
        "hostname": "Unknown",
        "management_ip": ip_address,
        "model": "Unknown",
        "serial_number": "Unknown",
        "ios_version": "Unknown",
        "uptime": "Unknown",
        "interface_count": 0,
        "collection_status": status,
        "collection_time": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }


def save_inventory(inventory_records, filename):
    """Save all inventory records to a CSV file."""

    fieldnames = [
        "hostname",
        "management_ip",
        "model",
        "serial_number",
        "ios_version",
        "uptime",
        "interface_count",
        "collection_status",
        "collection_time",
    ]

    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(inventory_records)

    print(f"\nInventory report saved to {filename}")


def main():
    """Run the network inventory collector."""

    print("=" * 55)
    print("        CISCO NETWORK INVENTORY COLLECTOR")
    print("=" * 55)

    devices = load_devices(DEVICE_FILE)

    if not devices:
        print("\nNo devices were found.")
        return

    username = input("\nSSH Username: ").strip()
    password = getpass("SSH Password: ")

    inventory_records = []

    for ip_address in devices:
        record = collect_inventory(
            ip_address,
            username,
            password,
        )

        inventory_records.append(record)

    save_inventory(
        inventory_records,
        OUTPUT_FILE,
    )

    print("\nInventory collection complete.")


if __name__ == "__main__":
    main()