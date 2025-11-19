#!/usr/bin/env python3
"""
Installation Verification Script

Verifies that the iMessage Replication System is properly installed and configured.

Checks:
- Python version
- Production database accessibility
- Replica directories
- Script permissions
- LaunchAgent installation (optional)
"""

import os
import sys
import sqlite3
from pathlib import Path
from datetime import datetime


class InstallationVerifier:
    """Verify installation and configuration."""

    def __init__(self):
        self.home = Path.home()
        self.project_dir = Path(__file__).parent.parent
        self.production_db = self.home / "Library" / "Messages" / "chat.db"
        self.replica_base = self.home / "iMessage-Replicas"
        self.messages_dir = self.home / "Messages" / "sync"
        self.launchagent_plist = self.home / "Library" / "LaunchAgents" / "com.los.imessage-sync.plist"

        self.checks_passed = 0
        self.checks_failed = 0
        self.warnings = 0

    def print_header(self):
        """Print header."""
        print("\n" + "="*70)
        print("iMessage Replication System - Installation Verification")
        print("="*70 + "\n")

    def print_section(self, title: str):
        """Print section header."""
        print(f"\n{'─'*70}")
        print(f"  {title}")
        print(f"{'─'*70}")

    def check_pass(self, message: str):
        """Print success message."""
        print(f"  ✓ {message}")
        self.checks_passed += 1

    def check_fail(self, message: str):
        """Print failure message."""
        print(f"  ✗ {message}")
        self.checks_failed += 1

    def check_warn(self, message: str):
        """Print warning message."""
        print(f"  ⚠ {message}")
        self.warnings += 1

    def check_python_version(self):
        """Check Python version."""
        self.print_section("Python Version")

        version = sys.version_info
        version_str = f"{version.major}.{version.minor}.{version.micro}"

        if version >= (3, 7):
            self.check_pass(f"Python {version_str} (meets requirement >= 3.7)")
        else:
            self.check_fail(f"Python {version_str} (requires >= 3.7)")

    def check_production_database(self):
        """Check production database."""
        self.print_section("Production Database")

        if not self.production_db.exists():
            self.check_warn(f"Production database not found at {self.production_db}")
            print(f"       This is expected if not running on macOS or Messages not configured")
            return False

        self.check_pass(f"Database exists at {self.production_db}")

        # Check readability
        if not os.access(self.production_db, os.R_OK):
            self.check_fail("Cannot read database (check Full Disk Access permissions)")
            return False

        self.check_pass("Database is readable")

        # Try to connect read-only
        try:
            conn = sqlite3.connect(f"file:{self.production_db}?mode=ro", uri=True)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM message")
            count = cursor.fetchone()[0]
            conn.close()
            self.check_pass(f"Successfully connected (found {count:,} messages)")
            return True
        except Exception as e:
            self.check_fail(f"Cannot connect: {e}")
            return False

    def check_project_structure(self):
        """Check project directory structure."""
        self.print_section("Project Structure")

        scripts = [
            "safe_message_replicator.py",
            "messages_to_memory.py",
            "catalog_attachments.py",
            "search_messages.py",
            "verify_installation.py"
        ]

        scripts_dir = self.project_dir / "scripts"

        for script in scripts:
            script_path = scripts_dir / script
            if script_path.exists():
                # Check if executable
                if os.access(script_path, os.X_OK):
                    self.check_pass(f"{script} (executable)")
                else:
                    self.check_warn(f"{script} (not executable)")
                    print(f"       Run: chmod +x {script_path}")
            else:
                self.check_fail(f"{script} (not found)")

    def check_directories(self):
        """Check required directories."""
        self.print_section("Directory Structure")

        # Check if replica base exists
        if self.replica_base.exists():
            self.check_pass(f"Replica base directory exists at {self.replica_base}")

            # Check for current replica
            current_replica = self.replica_base / "current" / "chat.db"
            if current_replica.exists():
                size_mb = current_replica.stat().st_size / (1024 * 1024)
                self.check_pass(f"Current replica exists ({size_mb:.1f} MB)")

                # Check age
                mtime = datetime.fromtimestamp(current_replica.stat().st_mtime)
                age = datetime.now() - mtime
                age_hours = age.total_seconds() / 3600

                if age_hours < 24:
                    self.check_pass(f"Replica is recent ({age_hours:.1f} hours old)")
                else:
                    self.check_warn(f"Replica is stale ({age_hours:.0f} hours old)")
                    print(f"       Run: python3 {self.project_dir}/scripts/safe_message_replicator.py")
            else:
                self.check_warn("No replica created yet")
                print(f"       Run: python3 {self.project_dir}/scripts/safe_message_replicator.py")

            # Check snapshots
            snapshots_dir = self.replica_base / "snapshots"
            if snapshots_dir.exists():
                snapshots = list(snapshots_dir.glob("chat-*.db"))
                self.check_pass(f"Snapshots directory exists ({len(snapshots)} snapshots)")
            else:
                self.check_warn("Snapshots directory not created yet")
        else:
            self.check_warn(f"Replica directory not created yet at {self.replica_base}")
            print(f"       Will be created on first run")

        # Check Messages sync directory
        if self.messages_dir.exists():
            md_files = list(self.messages_dir.glob("*.md"))
            self.check_pass(f"Messages sync directory exists ({len(md_files)} exports)")
        else:
            self.check_warn(f"Messages sync directory not created yet")
            print(f"       Will be created when you run messages_to_memory.py")

    def check_launchagent(self):
        """Check LaunchAgent installation."""
        self.print_section("LaunchAgent (Auto-Sync)")

        if self.launchagent_plist.exists():
            self.check_pass(f"LaunchAgent plist installed at {self.launchagent_plist}")

            # Check if loaded
            import subprocess
            try:
                result = subprocess.run(
                    ["launchctl", "list"],
                    capture_output=True,
                    text=True
                )
                if "com.los.imessage-sync" in result.stdout:
                    self.check_pass("LaunchAgent is loaded and running")
                else:
                    self.check_warn("LaunchAgent plist exists but not loaded")
                    print(f"       Run: launchctl load {self.launchagent_plist}")
            except Exception as e:
                self.check_warn(f"Could not verify LaunchAgent status: {e}")
        else:
            self.check_warn("LaunchAgent not installed (optional)")
            print(f"       Run: {self.project_dir}/launchagents/install_launchagent.sh")

    def check_logs(self):
        """Check log files."""
        self.print_section("Logs")

        log_file = Path("/tmp/imessage-sync.log")
        error_log = Path("/tmp/imessage-sync.error.log")

        if log_file.exists():
            size = log_file.stat().st_size
            self.check_pass(f"Standard log exists ({size} bytes)")

            # Show last few lines if small
            if size > 0 and size < 10000:
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                    if lines:
                        print(f"       Last line: {lines[-1].strip()}")
        else:
            self.check_warn("No log file yet (expected if LaunchAgent not run)")

        if error_log.exists():
            size = error_log.stat().st_size
            if size > 0:
                self.check_warn(f"Error log exists with {size} bytes")
                print(f"       Check: tail /tmp/imessage-sync.error.log")
            else:
                self.check_pass("Error log exists but empty (no errors)")
        else:
            self.check_pass("No error log (no errors occurred)")

    def print_summary(self):
        """Print summary."""
        print("\n" + "="*70)
        print("Summary")
        print("="*70)
        print(f"  ✓ Checks Passed:  {self.checks_passed}")
        if self.warnings > 0:
            print(f"  ⚠ Warnings:       {self.warnings}")
        if self.checks_failed > 0:
            print(f"  ✗ Checks Failed:  {self.checks_failed}")
        print("="*70)

        if self.checks_failed == 0:
            print("\n✓ Installation verified successfully!")
            if self.warnings > 0:
                print("  Note: Some warnings above - review and address as needed.")
            print("\nNext steps:")
            print("  1. Run first sync: python3 scripts/safe_message_replicator.py")
            print("  2. Enable auto-sync: ./launchagents/install_launchagent.sh")
            print("  3. Export messages: python3 scripts/messages_to_memory.py")
            print("  4. Search messages: python3 scripts/search_messages.py --query 'test'")
        else:
            print("\n✗ Installation has issues - please address failures above.")

        print()

    def run(self):
        """Run all verification checks."""
        self.print_header()

        self.check_python_version()
        self.check_production_database()
        self.check_project_structure()
        self.check_directories()
        self.check_launchagent()
        self.check_logs()

        self.print_summary()

        return self.checks_failed == 0


def main():
    """Main entry point."""
    verifier = InstallationVerifier()
    success = verifier.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
