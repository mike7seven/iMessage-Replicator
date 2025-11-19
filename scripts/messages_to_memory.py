#!/usr/bin/env python3
"""
Messages to Basic Memory Sync

Exports iMessage conversations to markdown format for integration with
Life Operating System (LOS) Basic Memory.

Reads from replica database (NOT production) and exports conversations
organized by contact to the Messages/sync/ directory.
"""

import os
import sys
import sqlite3
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from collections import defaultdict


class MessagesToMemory:
    """Export iMessage conversations to markdown for Basic Memory."""

    # Apple epoch starts at 2001-01-01
    APPLE_EPOCH_OFFSET = 978307200

    def __init__(self, replica_db: Optional[str] = None, output_dir: Optional[str] = None):
        """Initialize with paths."""
        home = Path.home()

        # Use replica database (read-only)
        if replica_db:
            self.replica_db = Path(replica_db)
        else:
            self.replica_db = home / "iMessage-Replicas" / "current" / "chat.db"

        # Output directory for markdown files
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            # Default to ~/Messages/sync/
            self.output_dir = home / "Messages" / "sync"

        self.output_dir.mkdir(parents=True, exist_ok=True)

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
            unix_timestamp = timestamp_seconds + MessagesToMemory.APPLE_EPOCH_OFFSET
            return datetime.fromtimestamp(unix_timestamp)
        except (ValueError, OSError):
            return None

    @staticmethod
    def format_timestamp(dt: Optional[datetime]) -> str:
        """Format datetime for display."""
        if dt is None:
            return "Unknown"
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def sanitize_filename(name: str) -> str:
        """Sanitize a string for use in filenames."""
        # Replace problematic characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '-')
        # Remove any remaining non-printable characters
        name = ''.join(c for c in name if c.isprintable())
        # Limit length
        return name[:100].strip()

    def get_contact_info(self, conn: sqlite3.Connection) -> Dict[int, str]:
        """Get mapping of handle ROWID to contact identifier."""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ROWID, id
            FROM handle
        """)

        contacts = {}
        for rowid, identifier in cursor.fetchall():
            contacts[rowid] = identifier

        return contacts

    def get_chats(self, conn: sqlite3.Connection, contact_filter: Optional[str] = None) -> List[Dict]:
        """Get all chats, optionally filtered by contact."""
        cursor = conn.cursor()

        if contact_filter:
            # Search for specific contact
            query = """
                SELECT DISTINCT c.ROWID, c.chat_identifier, c.display_name, c.guid
                FROM chat c
                JOIN chat_handle_join chj ON c.ROWID = chj.chat_id
                JOIN handle h ON chj.handle_id = h.ROWID
                WHERE h.id LIKE ? OR c.display_name LIKE ?
                ORDER BY c.ROWID
            """
            cursor.execute(query, (f"%{contact_filter}%", f"%{contact_filter}%"))
        else:
            # Get all chats
            query = """
                SELECT ROWID, chat_identifier, display_name, guid
                FROM chat
                ORDER BY ROWID
            """
            cursor.execute(query)

        chats = []
        for row in cursor.fetchall():
            chats.append({
                "rowid": row[0],
                "chat_identifier": row[1],
                "display_name": row[2] or row[1],  # Use identifier if no display name
                "guid": row[3]
            })

        return chats

    def get_messages_for_chat(
        self,
        conn: sqlite3.Connection,
        chat_rowid: int,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> List[Dict]:
        """Get all messages for a specific chat."""
        cursor = conn.cursor()

        # Build query with optional date filters
        query = """
            SELECT
                m.ROWID,
                m.text,
                m.date,
                m.is_from_me,
                m.handle_id,
                h.id as sender_id
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            LEFT JOIN handle h ON m.handle_id = h.ROWID
            WHERE cmj.chat_id = ?
        """

        params = [chat_rowid]

        if from_date:
            # Convert to Apple timestamp
            apple_ts = (from_date.timestamp() - self.APPLE_EPOCH_OFFSET) * 1_000_000_000
            query += " AND m.date >= ?"
            params.append(apple_ts)

        if to_date:
            apple_ts = (to_date.timestamp() - self.APPLE_EPOCH_OFFSET) * 1_000_000_000
            query += " AND m.date <= ?"
            params.append(apple_ts)

        query += " ORDER BY m.date ASC"

        cursor.execute(query, params)

        messages = []
        for row in cursor.fetchall():
            rowid, text, date, is_from_me, handle_id, sender_id = row

            # Skip empty messages
            if not text or text.strip() == "":
                continue

            messages.append({
                "rowid": rowid,
                "text": text,
                "datetime": self.apple_timestamp_to_datetime(date),
                "is_from_me": bool(is_from_me),
                "sender_id": sender_id if not is_from_me else "Me"
            })

        return messages

    def export_chat_to_markdown(
        self,
        chat: Dict,
        messages: List[Dict],
        output_path: Path
    ) -> bool:
        """Export a single chat to a markdown file."""
        if not messages:
            return False

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # Header
                f.write(f"# Messages with {chat['display_name']}\n\n")

                # Metadata
                first_msg = messages[0]
                last_msg = messages[-1]

                f.write(f"**Period:** {self.format_timestamp(first_msg['datetime'])} to {self.format_timestamp(last_msg['datetime'])}\n")
                f.write(f"**Message Count:** {len(messages)}\n")
                f.write(f"**Chat ID:** {chat['chat_identifier']}\n")
                f.write("\n---\n\n")

                # Messages
                for msg in messages:
                    timestamp = self.format_timestamp(msg['datetime'])
                    sender = msg['sender_id']
                    text = msg['text']

                    # Format message
                    f.write(f"**{timestamp}** - {sender}:\n")
                    f.write(f"> {text}\n\n")

            return True

        except Exception as e:
            print(f"✗ Failed to write {output_path}: {e}", file=sys.stderr)
            return False

    def sync_messages(
        self,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        contact_filter: Optional[str] = None,
        export_all: bool = False
    ) -> Dict:
        """Sync messages to Basic Memory."""
        print("\n" + "="*60)
        print("Messages to Basic Memory Sync")
        print("="*60 + "\n")

        # Verify replica
        if not self.verify_replica():
            return {"error": "Replica database not found or not accessible"}

        # Set default date range if not specified
        if not from_date and not export_all:
            from_date = datetime.now() - timedelta(days=7)
            print(f"Using default date range: last 7 days")

        if from_date:
            print(f"From date: {self.format_timestamp(from_date)}")
        if to_date:
            print(f"To date: {self.format_timestamp(to_date)}")
        if contact_filter:
            print(f"Contact filter: {contact_filter}")

        # Connect to replica (read-only)
        try:
            conn = sqlite3.connect(f"file:{self.replica_db}?mode=ro", uri=True)
        except Exception as e:
            print(f"✗ Failed to connect to replica: {e}", file=sys.stderr)
            return {"error": str(e)}

        # Get chats
        print(f"\nFetching chats...")
        chats = self.get_chats(conn, contact_filter)
        print(f"Found {len(chats)} chat(s)")

        # Process each chat
        results = {
            "total_chats": len(chats),
            "exported_chats": 0,
            "total_messages": 0,
            "files": []
        }

        for i, chat in enumerate(chats, 1):
            print(f"\nProcessing chat {i}/{len(chats)}: {chat['display_name']}")

            # Get messages
            messages = self.get_messages_for_chat(conn, chat['rowid'], from_date, to_date)

            if not messages:
                print(f"  No messages in date range")
                continue

            print(f"  Found {len(messages)} messages")

            # Generate filename
            timestamp_str = datetime.now().strftime("%Y%m%d")
            safe_name = self.sanitize_filename(chat['display_name'])
            filename = f"{safe_name}-{timestamp_str}.md"
            output_path = self.output_dir / filename

            # Export to markdown
            if self.export_chat_to_markdown(chat, messages, output_path):
                print(f"  ✓ Exported to {output_path}")
                results["exported_chats"] += 1
                results["total_messages"] += len(messages)
                results["files"].append(str(output_path))

        conn.close()

        # Summary
        print("\n" + "="*60)
        print("EXPORT COMPLETE")
        print("="*60)
        print(f"Chats processed:  {results['total_chats']}")
        print(f"Chats exported:   {results['exported_chats']}")
        print(f"Total messages:   {results['total_messages']}")
        print(f"Output directory: {self.output_dir}")
        print("="*60 + "\n")

        return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Export iMessage conversations to markdown for Basic Memory"
    )
    parser.add_argument(
        "--replica-db",
        help="Path to replica database (default: ~/iMessage-Replicas/current/chat.db)"
    )
    parser.add_argument(
        "--output-dir",
        help="Output directory for markdown files (default: ~/Messages/sync/)"
    )
    parser.add_argument(
        "--from-date",
        help="Export messages from this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--to-date",
        help="Export messages to this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--contact",
        help="Filter by contact name or phone/email"
    )
    parser.add_argument(
        "--days",
        type=int,
        help="Export messages from last N days (default: 7)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Export all messages (no date filter)"
    )

    args = parser.parse_args()

    # Parse dates
    from_date = None
    to_date = None

    if args.from_date:
        try:
            from_date = datetime.strptime(args.from_date, "%Y-%m-%d")
        except ValueError:
            print(f"✗ Invalid from-date format. Use YYYY-MM-DD", file=sys.stderr)
            sys.exit(1)

    if args.to_date:
        try:
            to_date = datetime.strptime(args.to_date, "%Y-%m-%d")
        except ValueError:
            print(f"✗ Invalid to-date format. Use YYYY-MM-DD", file=sys.stderr)
            sys.exit(1)

    if args.days:
        from_date = datetime.now() - timedelta(days=args.days)

    # Create exporter
    exporter = MessagesToMemory(
        replica_db=args.replica_db,
        output_dir=args.output_dir
    )

    # Run sync
    results = exporter.sync_messages(
        from_date=from_date,
        to_date=to_date,
        contact_filter=args.contact,
        export_all=args.all
    )

    if "error" in results:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
