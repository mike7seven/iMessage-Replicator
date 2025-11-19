#!/usr/bin/env python3
"""
iMessage Attachment Catalog Tool

Creates a JSON catalog of all attachment metadata from the iMessage database
WITHOUT copying the actual files (which can be 40GB+).

The catalog includes:
- attachment_id
- filename (original path)
- mime_type
- size_bytes
- linked message_rowid
- date sent

This allows searching and referencing attachments without duplicating storage.
"""

import os
import sys
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class AttachmentCatalog:
    """Create catalog of iMessage attachment metadata."""

    # Apple epoch starts at 2001-01-01
    APPLE_EPOCH_OFFSET = 978307200

    def __init__(self, replica_db: Optional[str] = None, catalog_path: Optional[str] = None):
        """Initialize with paths."""
        home = Path.home()

        # Use replica database (read-only)
        if replica_db:
            self.replica_db = Path(replica_db)
        else:
            self.replica_db = home / "iMessage-Replicas" / "current" / "chat.db"

        # Catalog output path
        if catalog_path:
            self.catalog_path = Path(catalog_path)
        else:
            self.catalog_path = home / "iMessage-Replicas" / "attachments_catalog.json"

    def verify_replica(self) -> bool:
        """Verify replica database exists and is accessible."""
        if not self.replica_db.exists():
            print(f"✗ Replica database not found at {self.replica_db}", file=sys.stderr)
            print(f"  Run safe_message_replicator.py first to create a replica.", file=sys.stderr)
            return False

        if not os.access(self.replica_db, os.R_OK):
            print(f"✗ Cannot read replica database at {self.replica_db}", file=sys.stderr)
            return False

        print(f"✓ Replica database found at {self.replica_db}")
        return True

    @staticmethod
    def apple_timestamp_to_datetime(apple_timestamp: Optional[float]) -> Optional[datetime]:
        """Convert Apple timestamp to Python datetime."""
        if apple_timestamp is None:
            return None

        try:
            # Apple timestamps are in nanoseconds, convert to seconds
            timestamp_seconds = apple_timestamp / 1_000_000_000
            # Add Apple epoch offset to get Unix timestamp
            unix_timestamp = timestamp_seconds + AttachmentCatalog.APPLE_EPOCH_OFFSET
            return datetime.fromtimestamp(unix_timestamp)
        except (ValueError, OSError):
            return None

    @staticmethod
    def format_timestamp(dt: Optional[datetime]) -> Optional[str]:
        """Format datetime as ISO string."""
        if dt is None:
            return None
        return dt.isoformat()

    def get_attachments(self, conn: sqlite3.Connection) -> List[Dict]:
        """Get all attachment metadata from database."""
        cursor = conn.cursor()

        # Query attachment table with linked message information
        query = """
            SELECT
                a.ROWID as attachment_id,
                a.filename,
                a.mime_type,
                a.total_bytes as size_bytes,
                a.created_date,
                a.start_date,
                maj.message_id as message_rowid,
                a.transfer_name,
                a.is_outgoing
            FROM attachment a
            LEFT JOIN message_attachment_join maj ON a.ROWID = maj.attachment_id
            ORDER BY a.ROWID
        """

        cursor.execute(query)

        attachments = []
        for row in cursor.fetchall():
            (attachment_id, filename, mime_type, size_bytes,
             created_date, start_date, message_rowid,
             transfer_name, is_outgoing) = row

            # Convert timestamps
            created_dt = self.apple_timestamp_to_datetime(created_date)
            start_dt = self.apple_timestamp_to_datetime(start_date)

            attachment = {
                "attachment_id": attachment_id,
                "filename": filename,
                "transfer_name": transfer_name,
                "mime_type": mime_type,
                "size_bytes": size_bytes if size_bytes else 0,
                "size_mb": round(size_bytes / (1024 * 1024), 2) if size_bytes else 0,
                "message_rowid": message_rowid,
                "created_date": self.format_timestamp(created_dt),
                "start_date": self.format_timestamp(start_dt),
                "is_outgoing": bool(is_outgoing)
            }

            attachments.append(attachment)

        return attachments

    def get_summary_stats(self, attachments: List[Dict]) -> Dict:
        """Calculate summary statistics for attachments."""
        total_size = sum(a.get("size_bytes", 0) for a in attachments)

        # Count by mime type
        mime_types = {}
        for a in attachments:
            mime = a.get("mime_type", "unknown")
            mime_types[mime] = mime_types.get(mime, 0) + 1

        # Get top mime types
        top_mime_types = sorted(
            mime_types.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]

        return {
            "total_attachments": len(attachments),
            "total_size_bytes": total_size,
            "total_size_gb": round(total_size / (1024**3), 2),
            "linked_to_messages": sum(1 for a in attachments if a.get("message_rowid")),
            "unlinked": sum(1 for a in attachments if not a.get("message_rowid")),
            "top_mime_types": [{"type": mime, "count": count} for mime, count in top_mime_types]
        }

    def create_catalog(self, include_stats: bool = True) -> Dict:
        """Create the attachment catalog."""
        print("\n" + "="*60)
        print("iMessage Attachment Catalog")
        print("="*60 + "\n")

        # Verify replica
        if not self.verify_replica():
            return {"error": "Replica database not found or not accessible"}

        # Connect to replica (read-only)
        try:
            conn = sqlite3.connect(f"file:{self.replica_db}?mode=ro", uri=True)
            print(f"✓ Connected to replica database")
        except Exception as e:
            print(f"✗ Failed to connect to replica: {e}", file=sys.stderr)
            return {"error": str(e)}

        # Get attachments
        print(f"\nRetrieving attachment metadata...")
        attachments = self.get_attachments(conn)
        print(f"✓ Found {len(attachments)} attachments")

        conn.close()

        # Calculate stats
        stats = self.get_summary_stats(attachments)

        # Create catalog
        catalog = {
            "generated_at": datetime.now().isoformat(),
            "source_database": str(self.replica_db),
            "summary": stats,
            "attachments": attachments
        }

        # Write to file
        try:
            # Ensure parent directory exists
            self.catalog_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.catalog_path, 'w', encoding='utf-8') as f:
                json.dump(catalog, f, indent=2)

            print(f"\n✓ Catalog written to {self.catalog_path}")

        except Exception as e:
            print(f"✗ Failed to write catalog: {e}", file=sys.stderr)
            return {"error": str(e)}

        # Print summary
        print("\n" + "="*60)
        print("CATALOG SUMMARY")
        print("="*60)
        print(f"Total attachments: {stats['total_attachments']:,}")
        print(f"Total size:        {stats['total_size_gb']} GB ({stats['total_size_bytes']:,} bytes)")
        print(f"Linked to msgs:    {stats['linked_to_messages']:,}")
        print(f"Unlinked:          {stats['unlinked']:,}")
        print(f"\nTop attachment types:")
        for i, item in enumerate(stats['top_mime_types'][:5], 1):
            print(f"  {i}. {item['type']}: {item['count']:,}")
        print("="*60 + "\n")

        return catalog


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Create JSON catalog of iMessage attachment metadata"
    )
    parser.add_argument(
        "--replica-db",
        help="Path to replica database (default: ~/iMessage-Replicas/current/chat.db)"
    )
    parser.add_argument(
        "--catalog-path",
        help="Output path for catalog JSON (default: ~/iMessage-Replicas/attachments_catalog.json)"
    )
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Only show statistics, don't create catalog file"
    )

    args = parser.parse_args()

    cataloger = AttachmentCatalog(
        replica_db=args.replica_db,
        catalog_path=args.catalog_path
    )

    if args.stats_only:
        # Just connect and show stats
        if not cataloger.verify_replica():
            sys.exit(1)

        try:
            conn = sqlite3.connect(f"file:{cataloger.replica_db}?mode=ro", uri=True)
            attachments = cataloger.get_attachments(conn)
            stats = cataloger.get_summary_stats(attachments)
            conn.close()

            print("\nAttachment Statistics:")
            print(f"Total: {stats['total_attachments']:,}")
            print(f"Size: {stats['total_size_gb']} GB")
            for item in stats['top_mime_types'][:10]:
                print(f"  {item['type']}: {item['count']}")

            sys.exit(0)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    # Create catalog
    result = cataloger.create_catalog()

    if "error" in result:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
