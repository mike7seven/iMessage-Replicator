#!/usr/bin/env python3
"""
Safe iMessage Database Replicator

Safely copies the iMessage database from ~/Library/Messages/chat.db to a replica
location with integrity verification, snapshots, and read-only access to production.

Safety Features:
- Read-only connection to production database
- Integrity verification after copy
- Timestamped snapshots with auto-cleanup
- Idempotent (safe to run multiple times)
- Never writes to production database
"""

import os
import sys
import shutil
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional


class SafeMessageReplicator:
    """Safely replicate iMessage database with integrity checks."""

    def __init__(self, production_db: Optional[str] = None, replica_base: Optional[str] = None):
        """Initialize replicator paths."""
        home = Path.home()

        # Production database (READ ONLY)
        self.production_db = Path(production_db) if production_db else home / "Library" / "Messages" / "chat.db"

        # Replica locations
        self.replica_base = Path(replica_base) if replica_base else home / "iMessage-Replicas"
        self.current_replica = self.replica_base / "current" / "chat.db"
        self.snapshots_dir = self.replica_base / "snapshots"
        self.sync_state_file = self.replica_base / "sync_state.json"

        # Configuration
        self.max_snapshots = 10

    def ensure_directories(self):
        """Create necessary directories if they don't exist."""
        self.current_replica.parent.mkdir(parents=True, exist_ok=True)
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        print(f"✓ Directory structure verified at {self.replica_base}")

    def verify_production_exists(self) -> bool:
        """Check if production database exists and is accessible."""
        if not self.production_db.exists():
            print(f"✗ Production database not found at {self.production_db}", file=sys.stderr)
            print(f"  This is expected if running outside macOS or if Messages app not set up.", file=sys.stderr)
            return False

        if not os.access(self.production_db, os.R_OK):
            print(f"✗ Cannot read production database at {self.production_db}", file=sys.stderr)
            print(f"  Check file permissions.", file=sys.stderr)
            return False

        print(f"✓ Production database found at {self.production_db}")
        return True

    def get_database_stats(self, db_path: Path) -> Dict:
        """Get statistics about a database (read-only)."""
        stats = {
            "size_bytes": 0,
            "size_mb": 0,
            "message_count": 0,
            "handle_count": 0,
            "chat_count": 0,
            "attachment_count": 0,
            "error": None
        }

        try:
            # Get file size
            stats["size_bytes"] = db_path.stat().st_size
            stats["size_mb"] = round(stats["size_bytes"] / (1024 * 1024), 2)

            # Connect read-only to count records
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = conn.cursor()

            # Count messages
            cursor.execute("SELECT COUNT(*) FROM message")
            stats["message_count"] = cursor.fetchone()[0]

            # Count handles (contacts)
            cursor.execute("SELECT COUNT(*) FROM handle")
            stats["handle_count"] = cursor.fetchone()[0]

            # Count chats
            cursor.execute("SELECT COUNT(*) FROM chat")
            stats["chat_count"] = cursor.fetchone()[0]

            # Count attachments
            cursor.execute("SELECT COUNT(*) FROM attachment")
            stats["attachment_count"] = cursor.fetchone()[0]

            conn.close()

        except Exception as e:
            stats["error"] = str(e)

        return stats

    def verify_integrity(self, db_path: Path) -> bool:
        """Verify database integrity using SQLite PRAGMA integrity_check."""
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check")
            result = cursor.fetchone()[0]
            conn.close()

            if result == "ok":
                print(f"✓ Integrity check passed for {db_path.name}")
                return True
            else:
                print(f"✗ Integrity check failed for {db_path.name}: {result}", file=sys.stderr)
                return False

        except Exception as e:
            print(f"✗ Integrity check error for {db_path.name}: {e}", file=sys.stderr)
            return False

    def copy_database(self) -> bool:
        """Copy production database to current replica."""
        try:
            print(f"\nCopying database from production to replica...")
            print(f"  Source: {self.production_db}")
            print(f"  Destination: {self.current_replica}")

            # Copy the file
            shutil.copy2(self.production_db, self.current_replica)

            # Verify the copy
            if not self.verify_integrity(self.current_replica):
                print("✗ Replica integrity check failed after copy!", file=sys.stderr)
                return False

            print(f"✓ Database copied successfully")
            return True

        except Exception as e:
            print(f"✗ Failed to copy database: {e}", file=sys.stderr)
            return False

    def create_snapshot(self) -> Optional[Path]:
        """Create a timestamped snapshot of the current replica."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            snapshot_path = self.snapshots_dir / f"chat-{timestamp}.db"

            print(f"\nCreating snapshot: {snapshot_path.name}")
            shutil.copy2(self.current_replica, snapshot_path)

            # Verify snapshot
            if not self.verify_integrity(snapshot_path):
                print("✗ Snapshot integrity check failed!", file=sys.stderr)
                snapshot_path.unlink()  # Delete bad snapshot
                return None

            print(f"✓ Snapshot created successfully")
            return snapshot_path

        except Exception as e:
            print(f"✗ Failed to create snapshot: {e}", file=sys.stderr)
            return None

    def cleanup_old_snapshots(self):
        """Keep only the most recent N snapshots."""
        try:
            # Get all snapshot files
            snapshots = sorted(self.snapshots_dir.glob("chat-*.db"), key=lambda p: p.stat().st_mtime)

            # Remove oldest if we have too many
            while len(snapshots) > self.max_snapshots:
                oldest = snapshots.pop(0)
                print(f"  Removing old snapshot: {oldest.name}")
                oldest.unlink()

            if len(snapshots) <= self.max_snapshots:
                print(f"✓ Snapshot cleanup complete (keeping {len(snapshots)} most recent)")

        except Exception as e:
            print(f"✗ Snapshot cleanup error: {e}", file=sys.stderr)

    def load_sync_state(self) -> Dict:
        """Load previous sync state."""
        if self.sync_state_file.exists():
            try:
                with open(self.sync_state_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load sync state: {e}", file=sys.stderr)
        return {}

    def save_sync_state(self, state: Dict):
        """Save sync state to disk."""
        try:
            with open(self.sync_state_file, 'w') as f:
                json.dump(state, f, indent=2)
            print(f"✓ Sync state saved")
        except Exception as e:
            print(f"✗ Failed to save sync state: {e}", file=sys.stderr)

    def print_stats(self, stats: Dict):
        """Print database statistics in a nice format."""
        print("\n" + "="*60)
        print("DATABASE STATISTICS")
        print("="*60)

        if stats.get("error"):
            print(f"Error getting stats: {stats['error']}")
            return

        print(f"Database Size:    {stats['size_mb']} MB ({stats['size_bytes']:,} bytes)")
        print(f"Messages:         {stats['message_count']:,}")
        print(f"Contacts:         {stats['handle_count']:,}")
        print(f"Conversations:    {stats['chat_count']:,}")
        print(f"Attachments:      {stats['attachment_count']:,}")
        print("="*60 + "\n")

    def run(self) -> bool:
        """Run the complete replication process."""
        print("\n" + "="*60)
        print("iMessage Safe Replicator")
        print("="*60 + "\n")

        # Step 1: Setup
        self.ensure_directories()

        # Step 2: Verify production database exists
        if not self.verify_production_exists():
            return False

        # Step 3: Verify production database integrity
        print("\nVerifying production database integrity...")
        if not self.verify_integrity(self.production_db):
            print("✗ Production database failed integrity check!", file=sys.stderr)
            return False

        # Step 4: Get production stats
        production_stats = self.get_database_stats(self.production_db)
        self.print_stats(production_stats)

        # Step 5: Copy database
        if not self.copy_database():
            return False

        # Step 6: Create snapshot
        snapshot_path = self.create_snapshot()
        if not snapshot_path:
            print("Warning: Snapshot creation failed, but replica is updated.", file=sys.stderr)

        # Step 7: Cleanup old snapshots
        self.cleanup_old_snapshots()

        # Step 8: Save sync state
        sync_state = {
            "last_sync": datetime.now().isoformat(),
            "production_db": str(self.production_db),
            "current_replica": str(self.current_replica),
            "stats": production_stats,
            "last_snapshot": str(snapshot_path) if snapshot_path else None
        }
        self.save_sync_state(sync_state)

        # Step 9: Final summary
        print("\n" + "="*60)
        print("REPLICATION COMPLETE")
        print("="*60)
        print(f"Last sync:        {sync_state['last_sync']}")
        print(f"Current replica:  {self.current_replica}")
        print(f"Latest snapshot:  {snapshot_path.name if snapshot_path else 'N/A'}")
        print("="*60 + "\n")

        return True


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Safely replicate iMessage database with integrity checks"
    )
    parser.add_argument(
        "--production-db",
        help="Path to production database (default: ~/Library/Messages/chat.db)"
    )
    parser.add_argument(
        "--replica-base",
        help="Base directory for replicas (default: ~/iMessage-Replicas)"
    )
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Only show statistics, don't copy"
    )

    args = parser.parse_args()

    replicator = SafeMessageReplicator(
        production_db=args.production_db,
        replica_base=args.replica_base
    )

    if args.stats_only:
        # Just show stats
        if replicator.verify_production_exists():
            stats = replicator.get_database_stats(replicator.production_db)
            replicator.print_stats(stats)
        sys.exit(0)

    # Run full replication
    success = replicator.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
